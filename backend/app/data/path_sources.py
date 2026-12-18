"""Validated local evidence for P3. Original files are never rewritten."""
from __future__ import annotations

import csv
import hashlib
import json

from shapely.geometry import Point, box
from shapely.ops import transform
from shapely.strtree import STRtree

from backend.app.data.enrich_segments import PROJECT, load_layers
from backend.app.data.path_metrics import number
from backend.app.data.pull_raw import CSV_BBOX, digest

CSV_LAYERS = {
    'trees': ('trees_midtown_34th_to_64th.csv', 'gbif_id', {'health', 'vitality'}),
    'water_shops': ('water_points_midtown_34th_to_64th.csv', 'osm_id', {'name', 'shop_type'}),
    'cooling_candidates': ('cooling_centers_midtown_34th_to_64th.csv', 'osm_id', {'is_cooling_center_mocked'}),
    'bus_stops': ('bus_stops_midtown_34th_to_64th.csv', 'osm_id', {'has_shelter', 'shelter_source'}),
}


def read_csv(path, required):
    with path.open(newline='') as handle:
        reader = csv.DictReader(handle)
        if not required.issubset(reader.fieldnames or []):
            raise ValueError('Missing required columns in ' + path.name)
        rows = list(reader)
    if any(None in r or any(v is None for v in r.values()) for r in rows):
        raise ValueError('Malformed CSV row in ' + path.name)
    return rows


def point_from_row(row):
    lat, lng = number(row.get('lat'), -90, 90), number(row.get('lng'), -180, 180)
    if lat is None or lng is None:
        raise ValueError('Invalid source coordinate')
    return Point(lng, lat)


def source_meta(path, method, date='2026-09-19'):
    return {'source': path.name, 'source_sha256': digest(path), 'source_date': date,
            'method': method, 'coverage_bbox': list(CSV_BBOX)}


def load_sources(source_dir):
    warnings = []
    try:
        layers = load_layers(source_dir / 'raw', warnings)
    except (OSError, ValueError, TypeError, AttributeError) as error:
        layers = {}
        warnings.append(f'raw: unavailable (invalid manifest or snapshot: {error}); CSV sources remain independent')
    warnings = [w.replace('; original values retained where needed', '; unavailable metrics remain null') for w in warnings]
    # These columns are authoritative in the supplied CSVs, even if an older
    # normalized snapshot exists. Fountains and roads still use raw provenance.
    for key, (filename, identity, columns) in CSV_LAYERS.items():
        layers.pop(key, None)
        path = source_dir / filename
        try:
            rows = read_csv(path, {'lat', 'lng', identity} | columns)
            seen, features = {}, []
            for row in rows:
                source_id = row[identity]
                if not source_id:
                    raise ValueError('Missing source identity')
                if source_id in seen:
                    if row != seen[source_id]:
                        raise ValueError('Conflicting duplicate source identity: ' + source_id)
                    continue
                point = point_from_row(row)
                if not box(*CSV_BBOX).covers(point):
                    raise ValueError('Point outside documented CSV coverage')
                seen[source_id] = row
                features.append((transform(PROJECT, point), row))
            layers[key] = {'extent': transform(PROJECT, box(*CSV_BBOX)), 'features': features,
                           'metadata': source_meta(path, 'original_csv'), 'source': filename, 'sha256': digest(path)}
        except (OSError, ValueError, KeyError) as error:
            warnings.append(f'{key}: unavailable ({error})')
    for layer in layers.values():
        layer['tree'] = STRtree([g for g, _ in layer['features']]) if layer['features'] else None
    return layers, warnings


def load_buildings(source_dir):
    path = source_dir / 'buildings_midtown_34th_to_64th.csv'
    rows = read_csv(path, {'num_floors', 'bldg_area_sqft', 'lat', 'lng'})
    buildings, skipped = [], 0
    for index, row in enumerate(rows, start=2):
        floors, floor_area = number(row['num_floors']), number(row['bldg_area_sqft'])
        if floors is None or floors <= 0 or floor_area is None or floor_area <= 0:
            skipped += 1
            continue
        point = transform(PROJECT, point_from_row(row))
        side = (floor_area / floors) ** 0.5 * 0.3048
        footprint = box(point.x - side / 2, point.y - side / 2, point.x + side / 2, point.y + side / 2)
        buildings.append((footprint, {'building_row_id': f'row/{index}',
                                    'building_height_m': floors * 12 * 0.3048,
                                    'footprint_side_m': side}))
    return buildings, {**source_meta(path, 'floors_times_12ft_and_square_floor_area_per_floor'),
                       'input_rows': len(rows), 'skipped_buildings': skipped}


def geometry_hash(points):
    return hashlib.sha256(json.dumps(points, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
