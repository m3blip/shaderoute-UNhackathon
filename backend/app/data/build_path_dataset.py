"""Build P3 path rows, purchased-water points and estimated road-shade layers."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import GeometryCollection, LineString, box, mapping
from shapely.ops import transform

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from backend.app.data.enrich_segments import PROJECT
from backend.app.data.path_metrics import conditions_at, count_near, local_time, number, sample_line, traffic_proxy
from backend.app.data.path_sources import geometry_hash, load_buildings, load_sources, read_csv
from backend.app.data.pull_raw import CORE_BBOX, CSV_BBOX, SOURCE_DIR, digest, write_json, write_text
from backend.app.data.road_shade import CORRIDOR_WIDTH_M, ShadeScene, cast_shadow, covered_reason, shadow_length

TO_LL = Transformer.from_crs(32618, 4326, always_xy=True).transform


def feature(geometry, properties):
    return {'type': 'Feature', 'geometry': mapping(transform(TO_LL, geometry)), 'properties': properties}


def collection(features, metadata):
    return {'type': 'FeatureCollection', 'shaderoute': metadata, 'features': features}


def scene_for(source_dir, sources, when, warnings):
    elevation = azimuth = None
    solar_meta = {'source': 'sun_positions.csv', 'source_date': '2026-07-15', 'method': 'local_hour_bin'}
    try:
        rows = read_csv(source_dir / 'sun_positions.csv', {'hour', 'azimuth_deg', 'elevation_deg'})
        matches = [r for r in rows if r['hour'] == when.strftime('%H:00')] if when.date().isoformat() == '2026-07-15' else []
        if len(matches) == 1:
            elevation = number(matches[0]['elevation_deg'], -90, 90)
            azimuth = number(matches[0]['azimuth_deg'], 0, 359.999999999)
            if elevation is None or azimuth is None:
                elevation = azimuth = None
        solar_meta['source_sha256'] = digest(source_dir / 'sun_positions.csv')
    except (OSError, ValueError) as error:
        warnings.append('sun: unavailable (' + str(error) + ')')
    if elevation is None:
        warnings.append('No supported solar snapshot for this date/hour; unroofed shade remains unknown.')
    try:
        buildings, building_meta = load_buildings(source_dir)
        extent = transform(PROJECT, box(*CSV_BBOX)) if buildings else GeometryCollection()
        if not buildings:
            warnings.append('buildings: no usable height/footprint records; building shade remains unknown.')
    except (OSError, ValueError) as error:
        buildings, extent = [], GeometryCollection()
        building_meta = {'source': 'buildings_midtown_34th_to_64th.csv', 'missing_reason': str(error), 'skipped_buildings': 0}
        warnings.append('buildings: unavailable (' + str(error) + ')')
    polygons, features = [], []
    for footprint, props in buildings:
        length = None
        polygon = footprint
        if elevation is not None and elevation > 2:
            length = shadow_length(props['building_height_m'], elevation)
            polygon = cast_shadow(footprint, props['building_height_m'], elevation, azimuth)
        polygons.append(polygon)
        features.append(feature(polygon, {**props, 'shadow_length_m': length,
                                         'estimated': True, 'includes_estimated_building_interior': True}))
    roads = sources.get('traffic_roads', {}).get('features', [])
    covered = [g for g, p in roads if covered_reason(p)]
    scene = ShadeScene(polygons, covered, extent, elevation, azimuth, footprints=[g for g, _ in buildings])
    metadata = {
        **building_meta, 'departure_time': when.isoformat(), 'solar': solar_meta,
        'covered_road_source': sources.get('traffic_roads', {}).get('metadata'),
        'covered_road_sha256': sources.get('traffic_roads', {}).get('sha256'),
        'sun_elevation_deg': elevation, 'sun_azimuth_deg': azimuth,
        'corridor_width_m': CORRIDOR_WIDTH_M, 'estimated': True,
        'footprint_method': 'axis_aligned_square_at_PLUTO_point',
        'shadow_method': 'height_over_tan_elevation_swept_away_from_sun',
        'limitations': ['Estimated footprints and heights, not LiDAR or surveyed geometry.',
                       'Missing building dimensions are skipped; canopy shade is not modeled.',
                       'Coverage describes the documented input bbox, not complete physical shadow evidence.',
                       'Buildings outside the supplied inventory can cast unmodeled shadows.',
                       'Building interior overlap is estimated cover, not proof of a walkable indoor passage.'],
    }
    return scene, collection(features, metadata)


def metric_quality(layer, result, unit, method, estimated=False):
    return {**{k: v for k, v in result.items() if k != 'value'}, 'unit': unit, 'method': method,
            'estimated': estimated, 'source': layer.get('metadata') if layer else None}


def build_dataset(source_dir, paths, departure_time, pace_mps=None):
    source_dir = Path(source_dir)
    when = local_time(departure_time)
    if pace_mps is not None and (number(pace_mps) is None or pace_mps <= 0):
        raise ValueError('Pace must be positive and finite')
    if not paths:
        raise ValueError('At least one path is required')
    prepared, ids = [], set()
    for path in paths:
        pid = path.get('path_id')
        if not isinstance(pid, str) or not pid.strip() or pid in ids:
            raise ValueError('Path IDs must be nonempty and unique')
        ids.add(pid)
        points = path.get('points_lat_lng')
        if not isinstance(points, list) or len(points) < 2:
            raise ValueError(f'{pid}: at least two [lat,lng] coordinates required')
        if any(not isinstance(p, (list, tuple)) or len(p) != 2 or number(p[0], 40, 42) is None
               or number(p[1], -75, -72) is None for p in points):
            raise ValueError(f'{pid}: finite NYC-area coordinates in [lat,lng] order required')
        line = transform(PROJECT, LineString([(float(lng), float(lat)) for lat, lng in points]))
        if not line.is_valid or line.length <= 0:
            raise ValueError(f'{pid}: nonzero valid route geometry required')
        for key in ('duration_min', 'distance_m'):
            if key in path and (number(path[key]) is None or float(path[key]) <= 0):
                raise ValueError(f'{pid}: {key} must be positive and finite')
        if not path.get('geometry_provenance'):
            raise ValueError(f'{pid}: geometry_provenance is required')
        prepared.append((path, line))
    sources, warnings = load_sources(source_dir)
    scene, shadows = scene_for(source_dir, sources, when, warnings)
    try:
        conditions = read_csv(source_dir / 'conditions.csv', {'hour', 'temp_f', 'humidity_pct', 'us_aqi'})
        condition_hash = digest(source_dir / 'conditions.csv')
    except (OSError, ValueError) as error:
        warnings.append('conditions: unavailable (' + str(error) + ')')
        conditions, condition_hash = [], None
    rows = []
    specifications = [
        ('number_of_trees', 'trees', 15, 'gbif_id', lambda p: p.get('vitality', '').lower() == 'alive', False),
        ('water_purchase_points', 'water_shops', 50, 'osm_id', lambda p: True, True),
        ('drinking_water_points', 'fountains', 50, 'osm_id', lambda p: p.get('access') not in {'no', 'private', 'customers'} and p.get('drinking_water') != 'no', True),
        ('estimated_cooling_opportunities', 'cooling_candidates', 75, 'osm_id', lambda p: p.get('is_cooling_center_mocked', '').lower() == 'true', True),
        ('bus_stop_shade', 'bus_stops', 30, 'osm_id', lambda p: p.get('shelter_source') == 'osm' and p.get('has_shelter', '').lower() == 'true', True),
    ]
    for path, line in prepared:
        samples = sample_line(line)
        row = {'path_id': path['path_id'], 'geometry_sha256': geometry_hash(path['points_lat_lng']),
               'geometry_provenance': path['geometry_provenance'], 'points_lat_lng': path['points_lat_lng'],
               'distance_m': float(path['distance_m']) if 'distance_m' in path else line.length,
               'geometry_distance_m': line.length,
               'duration_min': float(path['duration_min']) if 'duration_min' in path else line.length / pace_mps / 60 if pace_mps else None,
               'quality': {}}
        quality = row['quality']
        quality['distance_m'] = {'unit': 'm', 'method': 'router' if 'distance_m' in path else 'projected_polyline_length'}
        quality['duration_min'] = {'unit': 'min', 'estimated': 'duration_min' not in path,
                                   'method': 'router' if 'duration_min' in path else 'distance_over_explicit_pace' if pace_mps else 'unavailable',
                                   'pace_mps': pace_mps, 'missing_reason': None if row['duration_min'] is not None else 'router_duration_and_pace_unavailable'}
        for key, source, radius, identity, predicate, estimated in specifications:
            layer = sources.get(source)
            result = count_near(line, layer, radius, identity, predicate)
            row[key] = result['value']
            quality[key] = metric_quality(layer, result, 'count', f'unique_entities_within_{radius}m', estimated)
        stops = sources.get('bus_stops')
        quality['bus_stop_shade']['unknown_shelter_count'] = count_near(line, stops, 30, 'osm_id',
            lambda p: p.get('shelter_source') != 'osm' or p.get('has_shelter', '').lower() not in {'true', 'false'})['observed_count']
        quality['bus_stop_shade']['note'] = 'Count of mapped positive shelters; roof shade assumed and unknown shelters excluded.'
        for key, reason in [('number_of_cooling_centers', 'verified_inventory_unavailable'),
                            ('number_of_waterbodies', 'water_csv_contains_shops_not_surface_water')]:
            row[key] = None
            quality[key] = {'unit': 'count', 'coverage_fraction': 0, 'missing_reason': reason}
        row.update(conditions_at(conditions, when))
        # The source lacks encoded grid bounds. Conservatively restrict its
        # supported spatial scope to the declared Midtown study area.
        condition_extent = transform(PROJECT, box(*CORE_BBOX))
        condition_coverage = sum(w for point, w in samples if condition_extent.covers(point)) / line.length
        for key, unit in [('average_temperature_f', 'degF'), ('humidity_percent', 'percent'), ('average_aqi', 'US AQI')]:
            if condition_coverage == 0:
                row[key] = None
            quality[key] = {'unit': unit, 'source': 'conditions.csv', 'source_sha256': condition_hash,
                            'source_date': '2026-07-15', 'hour_bin': when.strftime('%H:00'),
                            'support_bbox': list(CORE_BBOX),
                            'method': 'city_scale_snapshot_same_value_at_all_samples',
                            'coverage_fraction': condition_coverage if row[key] is not None else 0,
                            'missing_reason': None if row[key] is not None else 'unsupported_location_date_hour_or_value'}
        proxy = traffic_proxy(samples, sources.get('traffic_roads'))
        row['pollution_proxy_index'] = proxy['value']
        quality['pollution_proxy_index'] = metric_quality(sources.get('traffic_roads'), proxy, 'relative_index_0_to_1', 'distance_weighted_road_class_proxy', True)
        shade = scene.measure(line)
        row.update({k: shade[k] for k in ('shaded_area_percent', 'shade_area_m2', 'corridor_area_m2', 'covered_area_m2')})
        quality['shaded_area_percent'] = {**shade, 'unit': 'percent', 'sources': shadows['shaderoute']}
        rows.append(row)
    road_features = []
    clip = transform(PROJECT, box(*CORE_BBOX))
    roads = sources.get('traffic_roads', {})
    for geometry, props in roads.get('features', []):
        line = geometry.intersection(clip)
        if line.length <= 0:
            continue
        road_features.append(feature(line, {'road_id': props['osm_id'], 'name': props.get('name'),
            'highway': props.get('highway'), 'foot': props.get('foot'), 'access': props.get('access'),
            'covered_reason': covered_reason(props), 'departure_time': when.isoformat(), **scene.measure(line, tags=props)}))
    water = sources.get('water_shops', {})
    water_features = [feature(g, {'source_id': p['osm_id'], 'name': p['name'], 'shop_type': p['shop_type'],
        'water_kind': 'purchase', 'availability': 'unverified'}) for g, p in water.get('features', [])]
    layers = {'building_shadows': shadows,
              'road_shade': collection(road_features, {'departure_time': when.isoformat(), 'coverage_bbox': list(CORE_BBOX),
                  'road_source': roads.get('metadata'), 'shade_source': shadows['shaderoute'],
                  'status': 'ok' if roads else 'unavailable', 'routing_suitability': 'Not a walking network; preserve access restrictions.'}),
              'water_purchase_points': collection(water_features, {'source': water.get('metadata'),
                  'status': 'ok' if water else 'unavailable', 'water_kind': 'purchase'})}
    report = {'schema_version': 1, 'departure_time': when.isoformat(), 'sample_spacing_m': 10,
              'paths': rows, 'warnings': warnings, 'road_rows': len(road_features)}
    return report, layers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, default=SOURCE_DIR)
    parser.add_argument('--input', type=Path, help='Candidate JSON with paths; omit to use existing OSRM coordinate fixtures')
    parser.add_argument('--departure-time', required=True)
    parser.add_argument('--pace-mps', type=float, help='Explicit duration estimate when router duration is missing')
    parser.add_argument('--output-dir', type=Path, help='Defaults to sources/enriched/path_dataset')
    args = parser.parse_args()
    output = args.output_dir or args.source_dir / 'enriched/path_dataset'
    if args.input:
        paths = json.loads(args.input.read_text())['paths']
    else:
        paths = [{'path_id': r['path_id'], 'points_lat_lng': json.loads(r['path_coordinates_list']),
                  'geometry_provenance': 'Existing OSRM pedestrian alternative; sources/README.md'}
                 for r in read_csv(args.source_dir / 'paths_coordinates.csv', {'path_id', 'path_coordinates_list'})]
    result, layers = build_dataset(args.source_dir, paths, args.departure_time, args.pace_mps)
    # Output names are dedicated derived files; never overwrite original inputs.
    targets = [output / 'path_dataset.json', output / 'path_dataset.md'] + [output / (name + '.geojson') for name in layers]
    inputs = {p.resolve() for p in args.source_dir.glob('*.csv')}
    if args.input:
        inputs.add(args.input.resolve())
    if any(p.resolve() in inputs or p.is_symlink() for p in targets):
        raise ValueError('Output would overwrite or alias an input')
    write_json(output / 'path_dataset.json', result)
    for name, layer in layers.items():
        write_json(output / (name + '.geojson'), layer)
    lines = ['# P3 path dataset', '', f'Departure: {result["departure_time"]}', '',
             'Shade uses estimated building geometry and heights. Water points are shops with unverified availability.', '',
             '| Path | Distance m | Shade % | Water shops | Trees | Background AQI |',
             '| --- | ---: | ---: | ---: | ---: | ---: |']
    def display(value):
        return 'unknown' if value is None else f'{value:.2f}' if isinstance(value, float) else str(value)
    for row in result['paths']:
        lines.append('| ' + ' | '.join(display(row[k]) for k in ['path_id', 'distance_m', 'shaded_area_percent', 'water_purchase_points', 'number_of_trees', 'average_aqi']) + ' |')
    lines += ['', '## Evidence limits', '', 'Verified cooling centers and waterbody counts are unknown. Shops are not fountains or waterbodies.', '',
              'See JSON quality fields for per-metric coverage, hashes and assumptions.', '']
    lines.extend('- ' + warning for warning in result['warnings'])
    write_text(output / 'path_dataset.md', '\n'.join(lines) + '\n')
    print(json.dumps({'output_dir': str(output), 'paths': len(result['paths']), 'road_rows': result['road_rows'],
                      'building_rows': len(layers['building_shadows']['features']), 'water_rows': len(layers['water_purchase_points']['features'])}))


if __name__ == '__main__':
    main()
