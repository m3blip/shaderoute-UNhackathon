"""Reuse local CSVs and pull only missing non-shade datasets, offline."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import requests
from shapely.geometry import LineString, Point, Polygon, box, mapping

ROOT = Path(__file__).resolve().parents[3]
SOURCE_DIR = ROOT / 'backend/app/data/sources'
CORE_BBOX = (-73.995, 40.744, -73.965, 40.769)
REMOTE_BBOX = (-73.997, 40.743, -73.963, 40.770)
CSV_BBOX = (-74.02, 40.747, -73.95, 40.769)
LOCAL_SOURCES = {
    'water_shops': 'water_points_midtown_34th_to_64th.csv',
    'cooling_candidates': 'cooling_centers_midtown_34th_to_64th.csv',
    'bus_stops': 'bus_stops_midtown_34th_to_64th.csv',
}
OVERPASS_URL = 'https://overpass-api.de/api/interpreter'
AREA = '(40.743,-73.997,40.770,-73.963)'
QUERIES = {
    'traffic': '[out:json][timeout:45];way[highway~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link)$"]' + AREA + ';out geom;',
    'refuges': '[out:json][timeout:45];(nwr[amenity=drinking_water]' + AREA + ';nwr[railway=station][station=subway]' + AREA + ';node[railway=subway_entrance]' + AREA + ';);out center;',
    'parks': '[out:json][timeout:45];way[leisure=park]' + AREA + ';out geom;',
}
GROUPS = {'traffic': ['traffic_roads'], 'refuges': ['fountains','stations','entrances'], 'parks':['parks']}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as file:
            name = file.name
            file.write(text)
        os.replace(name, path)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def write_json(path, data):
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + '\n')


def coordinates(lon, lat):
    lon, lat = float(lon), float(lat)
    if not (math.isfinite(lon) and math.isfinite(lat) and -180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError('Invalid longitude/latitude')
    return [lon, lat]


def csv_features(path):
    with Path(path).open(newline='') as file:
        reader = csv.DictReader(file)
        if not {'lat','lng'}.issubset(reader.fieldnames or []):
            raise ValueError('CSV must contain lat and lng columns')
        features = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError('Malformed CSV row')
            point = coordinates(row['lng'], row['lat'])
            if not box(*CSV_BBOX).covers(Point(point)):
                raise ValueError('CSV coordinate outside its documented coverage')
            features.append({'type':'Feature','geometry':{'type':'Point','coordinates':point},'properties':row})
        return features


def overpass_features(document, kind):
    if document.get('remark') or not isinstance(document.get('elements'), list):
        raise ValueError('Incomplete Overpass response: ' + str(document.get('remark')))
    features, seen = [], set()
    for element in document['elements']:
        tags = element.get('tags', {})
        eligible = {
            'traffic_roads': 'highway' in tags,
            'fountains': tags.get('amenity') == 'drinking_water',
            'stations': tags.get('railway') == 'station' and tags.get('station') == 'subway',
            'entrances': tags.get('railway') == 'subway_entrance',
            'parks': tags.get('leisure') == 'park',
        }[kind]
        if not eligible:
            continue
        identity = f"{element['type']}/{element['id']}"
        if identity in seen:
            raise ValueError('Duplicate OSM feature: ' + identity)
        seen.add(identity)
        props = {**tags, 'osm_id':identity}
        if kind in {'traffic_roads','parks'}:
            points = [coordinates(p['lon'],p['lat']) for p in element['geometry']]
            if kind == 'parks' and points[0] != points[-1]:
                raise ValueError('Park way is not a closed polygon')
            geometry = Polygon(points) if kind == 'parks' else LineString(points)
        else:
            location = element.get('center', element)
            geometry = Point(coordinates(location['lon'],location['lat']))
            props['location_kind'] = 'center' if 'center' in element else 'node'
        if geometry.is_empty or not geometry.is_valid:
            raise ValueError('Invalid OSM geometry: ' + identity)
        geometry = geometry.intersection(box(*REMOTE_BBOX))
        if geometry.is_empty:
            continue
        features.append({'type':'Feature','geometry':mapping(geometry),'properties':props})
    return features


def save_snapshot(raw, key, features, metadata):
    entry = {**metadata, 'complete':True, 'row_count':len(features), 'status':'ok'}
    write_json(raw / f'{key}.geojson', {'type':'FeatureCollection','features':features,'shaderoute':entry})
    return {**entry,'sha256':digest(raw / f'{key}.geojson')}


def log_attempt(raw, key, entry):
    manifest_path = raw / 'sources.json'
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    manifest[key] = entry
    write_json(manifest_path, manifest)
    path = raw / 'sources.md'
    previous = path.read_text() if path.exists() else '# Source imports and pulls\n'
    lines = [f'\n## {key}\n'] + [f'- {name}: {value}' for name,value in entry.items()]
    write_text(path, previous + '\n'.join(lines) + '\n')
    print(f"{key}: {entry['status']}, rows={entry.get('row_count','unknown')}", flush=True)


def run(source_dir, raw, fetch_missing=False, downloads=None):
    raw.mkdir(parents=True, exist_ok=True)
    failures = 0
    now = datetime.now(timezone.utc).isoformat()
    for key, name in LOCAL_SOURCES.items():
        path = source_dir / name
        entry = {'source':str(path),'source_url':OVERPASS_URL,'original_retrieval_date':'2026-09-19',
                 'imported_at':now,'coverage_bbox':CSV_BBOX,
                 'query_provenance':'Original Overpass query not supplied; see source README.'}
        try:
            entry['source_sha256'] = digest(path)
            entry = save_snapshot(raw,key,csv_features(path),entry)
        except (OSError,ValueError,KeyError) as error:
            entry.update(status='failed',complete=False,error=str(error)); failures += 1
        log_attempt(raw,key,entry)
    downloads = downloads or raw / 'downloads'
    for group, keys in GROUPS.items():
        path = downloads / f'{group}.json'
        entry = {'source':str(path),'source_url':OVERPASS_URL,'query':QUERIES[group],
                 'coverage_bbox':REMOTE_BBOX,'imported_at':now}
        try:
            if fetch_missing:
                response = requests.post(OVERPASS_URL,data={'data':QUERIES[group]},
                                         headers={'User-Agent':'ShadeRoute/1.0 (offline NYC walking demo)'},timeout=60)
                response.raise_for_status()
                document = response.json()
                # Validate all partitions before replacing any successful download.
                for key in keys:
                    overpass_features(document,key)
                write_json(path,document)
            document = json.loads(path.read_text())
            entry.update(source_sha256=digest(path), osm_base_timestamp=document.get('osm3s',{}).get('timestamp_osm_base'),
                         retrieved_at=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat())
            partitions = {key:overpass_features(document,key) for key in keys}
            for key in keys:
                log_attempt(raw,key,save_snapshot(raw,key,partitions[key],entry))
        except (OSError,ValueError,KeyError,TypeError,requests.RequestException) as error:
            failures += 1
            for key in keys:
                log_attempt(raw,key,{**entry,'status':'failed','complete':False,'error':str(error)})
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir',type=Path,default=SOURCE_DIR)
    parser.add_argument('--raw-dir',type=Path,default=SOURCE_DIR/'raw')
    parser.add_argument('--downloads',type=Path)
    parser.add_argument('--fetch-missing',action='store_true',help='Refresh only OSM roads, fountains, parks, and subway locations')
    args = parser.parse_args()
    return int(bool(run(args.source_dir,args.raw_dir,args.fetch_missing,args.downloads)))


if __name__ == '__main__':
    raise SystemExit(main())
