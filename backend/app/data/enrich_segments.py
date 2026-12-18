"""Enrich existing route segments without changing source CSVs or shade inputs."""
from __future__ import annotations

import argparse
import copy
import csv
import io
import json
import math
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from pyproj import Transformer
from shapely.errors import GEOSException
from shapely.geometry import LineString, box, mapping, shape
from shapely.ops import transform

if __package__ in (None, ''):
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from backend.app.data.pull_raw import CORE_BBOX, ROOT, SOURCE_DIR, coordinates, digest, write_json, write_text

PROJECT = Transformer.from_crs(4326,32618,always_xy=True).transform
LEVELS = {'high':0.9,'medium':0.5,'low':0.15}
LAYERS = ['traffic_roads','truck_routes','water_shops','fountains','cooling_candidates','parks','bus_stops','sheds','stations','entrances']
CONDITIONS_DATE = '2026-07-15'  # Supplied sources/README.md, not today's observations.


def truth(value):
    if value is True or value == 'true': return True
    if value is False or value == 'false': return False
    return None


def presence(rows, predicate):
    if rows is None: return None
    values = [predicate(row) for row in rows]
    return True if True in values else None if None in values else False


def road_level(properties):
    if 'routetype' in properties:
        return {'through':'high','local':'medium','limited local':'medium'}.get(properties['routetype'].strip().lower())
    road = properties.get('highway','').removesuffix('_link')
    if road in {'motorway','trunk','primary'}: return 'high'
    if road in {'secondary','tertiary'}: return 'medium'
    if road in {'residential','living_street','service','unclassified'}: return 'low'
    return None


def load_layers(raw, warnings):
    loaded = {}
    manifest_file = raw/'sources.json'
    manifest = json.loads(manifest_file.read_text()) if manifest_file.exists() else {}
    for name in LAYERS:
        path = raw/f'{name}.geojson'
        try:
            if name in manifest and manifest[name].get('status') != 'ok':
                raise ValueError('latest source attempt failed')
            doc = json.loads(path.read_text())
            meta = doc['shaderoute']
            if doc['type']!='FeatureCollection' or meta.get('complete') is not True:
                raise ValueError('incomplete snapshot')
            expected = manifest.get(name,{}).get('sha256')
            if expected and expected != digest(path): raise ValueError('snapshot hash mismatch')
            bounds = meta['coverage_bbox']
            if len(bounds)!=4 or not (-180<=bounds[0]<bounds[2]<=180 and -90<=bounds[1]<bounds[3]<=90):
                raise ValueError('invalid snapshot extent')
            extent = box(*bounds)
            features = []
            for feature in doc['features']:
                if not isinstance(feature.get('geometry'),dict) or not isinstance(feature.get('properties'),dict):
                    raise ValueError('invalid feature object')
                g=shape(feature['geometry'])
                if g.is_empty or not g.is_valid or not extent.covers(g): raise ValueError('invalid feature geometry or coverage')
                features.append((transform(PROJECT,g), feature['properties']))
            loaded[name] = {'extent':transform(PROJECT,extent),'features':features,'source':str(path),'sha256':digest(path),'metadata':meta}
        except (OSError,KeyError,TypeError,ValueError,GEOSException) as error:
            warnings.append(f'{name}: unavailable ({error}); original values retained where needed')
    return loaded


def shed_present(p, when):
    try:
        issued = datetime.fromisoformat(p['issued_date']).date()
        expires = datetime.fromisoformat(p['expired_date']).date()
    except (KeyError,TypeError,ValueError): return None
    if not issued <= when.date() < expires: return False
    return True if p.get('permit_status')=='Permit Issued' else None


def background(conditions, when):
    if when.tzinfo: when=when.astimezone(ZoneInfo('America/New_York')).replace(tzinfo=None)
    if when.date().isoformat()!=CONDITIONS_DATE: return None, None
    hour=when.strftime('%H:00')
    matches=[r for r in conditions if r.get('hour')==hour]
    if len(matches)!=1: return None, None
    try:
        aqi, pm = float(matches[0]['us_aqi']),float(matches[0]['pm2_5'])
        if not (math.isfinite(aqi) and 0<=aqi<=500 and math.isfinite(pm) and pm>=0): return None,None
        return aqi, pm
    except (KeyError,ValueError,TypeError): return None,None


def enrich(data, raw, conditions, when):
    if when.tzinfo: when=when.astimezone(ZoneInfo('America/New_York')).replace(tzinfo=None)
    output=copy.deepcopy(data)
    report={'departure_time':when.isoformat(),'warnings':[],'changes':[],'segments':[],'sources':{}}
    layers=load_layers(Path(raw),report['warnings'])
    for name,layer in layers.items():
        report['sources'][name]={k:layer[k] for k in ('source','sha256','metadata')}
    aqi,pm=background(conditions,when)
    if aqi is None: report['warnings'].append('No matching background AQI snapshot; no current or street-level AQI inferred.')
    air=[]
    for pair in output['od_pairs']:
        for path in pair['paths']:
            for segment in path['segments']:
                old=copy.deepcopy(segment)
                points=[coordinates(lon,lat) for lat,lon in segment['points']]
                if any(-75<=lat<=-72 and 40<=lon<=42 for lat,lon in segment['points']):
                    raise ValueError('Route coordinates appear reversed; expected [lat,lng]')
                geometry=LineString(points)
                if geometry.is_empty or not geometry.is_valid or geometry.length==0: raise ValueError('Invalid route line')
                line=transform(PROJECT,geometry)
                identity={'od_pair_id':pair['id'],'path_id':path['id'],'segment_id':segment['id']}
                notes={}
                method='existing_traffic_label_fallback'

                def near(name, distance):
                    layer=layers.get(name)
                    if not layer or not layer['extent'].covers(line.buffer(distance)): return None
                    return [p for g,p in layer['features'] if g.distance(line)<=distance]

                def assign(field, value, names, rows=None, note=''):
                    notes[field]={'status':'derived' if value is not None else 'preserved','sources':names,
                                  'matched_ids':[str(p.get('osm_id',p.get('source_row_id','unknown'))) for p in (rows or [])], 'note':note}
                    if value is not None: segment[field]=value

                if box(*CORE_BBOX).covers(geometry):
                    traffic=near('truck_routes',15)
                    traffic_name='truck_routes'
                    if traffic is None:
                        traffic=near('traffic_roads',15);traffic_name='traffic_roads'
                    value=None
                    if traffic is not None:
                        classes=[road_level(p) for p in traffic]
                        if None not in classes and (classes or traffic_name=='truck_routes'):
                            value=max(classes,key=LEVELS.get) if classes else 'low'
                            method='truck_route_proxy' if traffic_name=='truck_routes' else 'osm_road_class_proxy'
                    assign('traffic_level',value,[traffic_name],traffic,'Relative pollution estimate; road designation is not traffic volume or measured AQI.')

                    fountains=near('fountains',50)
                    usable=lambda p: p.get('access') not in {'private','no','customers'} and p.get('drinking_water')!='no'
                    assign('water_fountain',presence(fountains,usable),['fountains'],fountains,'Mapped drinking-water location; operating status and hours unverified.')
                    shops=near('water_shops',50)
                    assign('water_purchase',None if shops is None else bool(shops),['water_shops'],shops,'A shop may sell water; this is not a free drinking fountain.')

                    buses=near('bus_stops',30)
                    sheltered=presence(buses,lambda p:truth(p.get('has_shelter')) if p.get('shelter_source')=='osm' else None)
                    assign('bus_stop_shelter',sheltered,['bus_stops'],buses,'Mocked shelter rows cannot establish presence or absence.')
                    assign('shelter_has_shade',sheltered,['bus_stops'],buses,'Shade is a roof assumption, not an observation.')

                    candidates=near('cooling_candidates',75);parks=near('parks',75)
                    # OSM park-way coverage is incomplete for relation-only parks;
                    # candidate CSV is not an official cooling-center inventory.
                    cool=True if candidates or parks else None
                    assign('cooling_opportunity',cool,['cooling_candidates','parks'],(candidates or [])+(parks or []),'Estimated cooling opportunity, not a designated or verified open cooling center.')
                    if cool: segment['cooling_opportunity_estimated']=True
                    sheds=near('sheds',20)
                    assign('sidewalk_shed',presence(sheds,lambda p:shed_present(p,when)),['sheds'],sheds,'Permit-based estimate; snapshots cannot reconstruct historical physical presence.')

                    stations=layers.get('stations')
                    if stations and stations['features']:
                        g,p=min(stations['features'],key=lambda item:item[0].distance(line))
                        distance=g.distance(line)
                        if stations['extent'].covers(line.buffer(max(distance,1))):
                            assign('nearest_station',{'name':p.get('name','Unnamed subway station'),
                                   'structure':{'underground':'Subway','overground':'At Grade','elevated':'Elevated'}.get(p.get('location')),
                                   'distance_m':round(distance,1)},['stations'],[p],'OSM station point or center; distance is straight-line, not entrance walking distance.')
                    # Additive source annotations stay on the static route record.
                    segment['data_provenance']=notes

                for field,value in segment.items():
                    if field!='data_provenance' and old.get(field)!=value:
                        report['changes'].append({**identity,'field':field,'before':old.get(field),'after':value})
                report['segments'].append({**identity,'in_midtown':box(*CORE_BBOX).covers(geometry),'fields':notes})
                air.append({**identity,'departure_time':when.isoformat(),'street_aqi':None,
                            'background_us_aqi':aqi,'background_pm2_5':pm,'background_scope':'city-scale grid snapshot',
                            'background_source_date':CONDITIONS_DATE if aqi is not None else None,
                            'traffic_level':segment['traffic_level'],'pollution_index':LEVELS[segment['traffic_level']],
                            'pollution_method':method,'estimated':True,'geometry':mapping(geometry)})
    return output,report,air


def write_outputs(routes_path, raw, source_dir, output, report_path, air_path, when):
    geo_path=SOURCE_DIR/'layers/segment_pollution.geojson'
    paths=[output.resolve(),report_path.resolve(),report_path.with_suffix('.md').resolve(),air_path.resolve(),geo_path.resolve()]
    protected={p.resolve() for p in source_dir.glob('*.csv') if p.name!='segment_air_quality.csv'}
    protected.update(p.resolve() for p in raw.rglob('*') if p.is_file())
    if len(set(paths))!=len(paths) or report_path.suffix!='.json': raise ValueError('Output files must be distinct; report must be .json')
    for p in paths:
        if p in protected or (p==routes_path.resolve() and p!=output.resolve()): raise ValueError('Output would overwrite an input')
    conditions_path=source_dir/'conditions.csv'
    conditions=[]
    if conditions_path.exists():
        with conditions_path.open() as handle:
            conditions=list(csv.DictReader(handle))
    result,report,air=enrich(json.loads(routes_path.read_text()),raw,conditions,when)
    report['input_routes_sha256']=digest(routes_path)
    report['conditions_source']={'path':str(conditions_path),'sha256':digest(conditions_path) if conditions_path.exists() else None,
                                 'date_basis':'sources/README.md specifies 2026-07-15; not current conditions'}
    columns=[k for k in air[0] if k!='geometry'] if air else []
    text=io.StringIO();writer=csv.DictWriter(text,fieldnames=columns,lineterminator="\n");writer.writeheader()
    writer.writerows({k:v for k,v in row.items() if k!='geometry'} for row in air)
    geo={'type':'FeatureCollection','features':[{'type':'Feature','geometry':row['geometry'],'properties':{k:v for k,v in row.items() if k!='geometry'}} for row in air]}
    lines=['# Enrichment report','',f'Departure: {when.isoformat()}','', 'Pollution is an estimated relative index, not street AQI.','', '## Gaps','']
    lines.extend('- '+warning for warning in report['warnings'])
    lines+=['','## Changes','','| Journey/path/segment | Field | Before | After |','|---|---|---|---|']
    for c in report['changes']:
        identity='/'.join(c[k] for k in ('od_pair_id','path_id','segment_id'))
        before=json.dumps(c['before'],ensure_ascii=False).replace('|','\\|')
        after=json.dumps(c['after'],ensure_ascii=False).replace('|','\\|')
        lines.append(f"| {identity} | {c['field']} | {before} | {after} |")
    write_json(report_path,report);write_text(report_path.with_suffix('.md'),'\n'.join(lines)+'\n')
    write_text(air_path,text.getvalue());write_json(geo_path,geo)
    write_json(output,result)
    print(f'{len(air)} segment records; {len(report["changes"])} changes; {len(report["warnings"])} source gaps. Report: {report_path}')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routes',type=Path,default=ROOT/'backend/app/data/routes.json')
    parser.add_argument('--raw-dir',type=Path,default=SOURCE_DIR/'raw')
    parser.add_argument('--source-dir',type=Path,default=SOURCE_DIR)
    parser.add_argument('--output',type=Path,default=SOURCE_DIR/'enriched/routes.json')
    parser.add_argument('--report',type=Path,default=SOURCE_DIR/'reports/enrichment.json')
    parser.add_argument('--air-output',type=Path,default=SOURCE_DIR/'segment_air_quality.csv')
    parser.add_argument('--departure-time',type=datetime.fromisoformat,default=datetime(2026,7,15,13))
    args=parser.parse_args()
    write_outputs(args.routes,args.raw_dir,args.source_dir,args.output,args.report,args.air_output,args.departure_time)


if __name__=='__main__': main()
