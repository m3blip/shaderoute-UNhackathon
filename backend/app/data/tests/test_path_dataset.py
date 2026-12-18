"""Analytical geometry and evidence tests for the offline P3 dataset."""
import csv
import tempfile
import unittest
from pathlib import Path

from shapely.geometry import LineString, Point, box

from backend.app.data import road_shade, path_metrics


class ShadeTests(unittest.TestCase):
    def test_height_over_tangent_is_length_and_shadow_points_away_from_sun(self):
        footprint = box(-1, -1, 1, 1)
        shadow = road_shade.cast_shadow(footprint, 10, 45, 180)
        self.assertAlmostEqual(road_shade.shadow_length(10, 45), 10)
        self.assertAlmostEqual(shadow.area, 24)
        self.assertTrue(shadow.covers(Point(0, 9)))
        self.assertFalse(shadow.covers(Point(0, -9)))

    def test_overlapping_shadows_and_building_interiors_are_counted_once(self):
        line = LineString([(0, 0), (10, 0)])
        scene = road_shade.ShadeScene([box(0, -2, 6, 2)] * 2, [], box(-100, -100, 100, 100), 45, 180)
        result = scene.measure(line, width_m=2)
        self.assertAlmostEqual(result['corridor_area_m2'], 20)
        self.assertAlmostEqual(result['shade_area_m2'], 12)
        self.assertAlmostEqual(result['shaded_area_percent'], 60)

    def test_covered_passages_are_full_cover_but_bridge_and_layer_alone_are_not(self):
        line = LineString([(0, 0), (10, 0)])
        scene = road_shade.ShadeScene([], [], box(-100, -100, 100, 100), 45, 180)
        for tags in [{'tunnel': 'yes'}, {'tunnel': 'building_passage'}, {'covered': 'yes'}, {'indoor': 'yes'}]:
            with self.subTest(tags=tags):
                self.assertEqual(scene.measure(line, width_m=2, tags=tags)['shaded_area_percent'], 100)
        for tags in [{'bridge': 'yes'}, {'layer': '-1'}, {'tunnel': 'no'}]:
            with self.subTest(tags=tags):
                self.assertEqual(scene.measure(line, width_m=2, tags=tags)['shaded_area_percent'], 0)

    def test_crossing_tunnel_does_not_cover_surface_path(self):
        tunnel = LineString([(5, -10), (5, 10)])
        scene = road_shade.ShadeScene([], [tunnel], box(-100, -100, 100, 100), 45, 180)
        self.assertEqual(scene.measure(LineString([(0, 0), (10, 0)]), width_m=2)['covered_area_m2'], 0)
        self.assertEqual(scene.measure(tunnel, width_m=2)['shaded_area_percent'], 100)

    def test_night_low_sun_and_unknown_sun_are_distinguished(self):
        line = LineString([(0, 0), (10, 0)])
        for altitude in [-10, 0]:
            scene = road_shade.ShadeScene([], [], box(-100, -100, 100, 100), altitude, 180)
            self.assertEqual(scene.measure(line)['regime'], 'night')
            self.assertEqual(scene.measure(line)['shaded_area_percent'], 100)
        for altitude in [1, None]:
            scene = road_shade.ShadeScene([], [], box(-100, -100, 100, 100), altitude, None)
            self.assertIsNone(scene.measure(line)['shaded_area_percent'])
            self.assertEqual(scene.measure(line, tags={'covered': 'yes'})['shaded_area_percent'], 100)
        for height, angle in [(0, 45), (10, 0), (10, float('nan'))]:
            with self.assertRaises(ValueError):
                road_shade.shadow_length(height, angle)

    def test_partial_coverage_is_unknown_with_observed_area(self):
        scene = road_shade.ShadeScene([box(-5, -5, 20, 5)], [], box(-5, -5, 5, 5), 45, 180)
        result = scene.measure(LineString([(0, 0), (10, 0)]), width_m=2)
        self.assertIsNone(result['shade_area_m2'])
        self.assertIsNone(result['shaded_area_percent'])
        self.assertAlmostEqual(result['coverage_fraction'], 0.5)
        self.assertAlmostEqual(result['observed_shade_area_m2'], 10)

    def test_building_interior_stays_covered_without_solar_snapshot(self):
        line = LineString([(0, 0), (10, 0)])
        scene = road_shade.ShadeScene([], [], box(-100, -100, 100, 100), None, None,
                                      footprints=[box(-1, -2, 11, 2)])
        result = scene.measure(line, width_m=2)
        self.assertEqual(result['shaded_area_percent'], 100)
        self.assertEqual(result['building_interior_area_m2'], 20)
        self.assertEqual(result['mapped_covered_area_m2'], 0)


class MetricTests(unittest.TestCase):
    def test_sampling_weights_preserve_length_and_backtracking(self):
        samples = path_metrics.sample_line(LineString([(0, 0), (25, 0)]))
        self.assertEqual([weight for _, weight in samples], [5, 10, 7.5, 2.5])
        self.assertEqual(sum(w for _, w in path_metrics.sample_line(LineString([(0, 0), (25, 0), (0, 0)]))), 50)
        with self.assertRaises(ValueError):
            path_metrics.sample_line(LineString([(0, 0), (0, 0)]))

    def test_unique_counts_and_partial_coverage(self):
        line = LineString([(0, 0), (10, 0), (0, 0)])
        layer = {'extent': box(-100, -100, 100, 100), 'features': [(Point(5, 15), {'id': 'one'}), (Point(5, 15), {'id': 'one'})]}
        self.assertEqual(path_metrics.count_near(line, layer, 15, 'id')['value'], 1)
        self.assertIsNone(path_metrics.count_near(line, None, 15, 'id')['value'])
        layer['extent'] = box(-100, -100, 5, 100)
        result = path_metrics.count_near(line, layer, 15, 'id')
        self.assertIsNone(result['value'])
        self.assertEqual(result['observed_count'], 1)

    def test_conditions_match_date_and_timezone_and_preserve_independent_fields(self):
        rows = [{'hour': '13:00', 'temp_f': '90', 'humidity_pct': 'bad', 'us_aqi': '70'}]
        value = path_metrics.conditions_at(rows, '2026-07-15T17:30:00+00:00')
        self.assertEqual(value['average_temperature_f'], 90)
        self.assertEqual(value['average_aqi'], 70)
        self.assertIsNone(value['humidity_percent'])
        self.assertIsNone(path_metrics.conditions_at(rows, '2026-09-21T13:00:00')['average_aqi'])
        for when in ['13:00', '2026-11-01T01:30:00', '2026-03-08T02:30:00']:
            with self.assertRaises(ValueError):
                path_metrics.local_time(when)

    def test_weighted_proxy_keeps_missing_support_separate(self):
        samples = [(Point(0, 0), 5), (Point(100, 0), 15)]
        layer = {'extent': box(-1000, -1000, 1000, 1000), 'features': [(LineString([(-1, 0), (1, 0)]), {'highway': 'primary'})]}
        result = path_metrics.traffic_proxy(samples, layer)
        self.assertAlmostEqual(result['value'], 0.9)
        self.assertAlmostEqual(result['coverage_fraction'], 0.25)


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name)
        self.csv('water_points_midtown_34th_to_64th.csv', ['osm_id', 'name', 'shop_type', 'lat', 'lng'],
                 [['123', 'Shop', 'deli', '40.755', '-73.98']])
        self.csv('buildings_midtown_34th_to_64th.csv', ['address', 'num_floors', 'bldg_area_sqft', 'lat', 'lng'],
                 [['Building', '2', '200', '40.755', '-73.98'], ['Missing height', '', '100', '40.756', '-73.98']])
        self.csv('sun_positions.csv', ['hour', 'azimuth_deg', 'elevation_deg'], [['13:00', '180', '45']])
        self.csv('conditions.csv', ['hour', 'temp_f', 'humidity_pct', 'us_aqi'], [['13:00', '90', '60', '70']])

    def csv(self, name, headers, rows):
        with (self.source / name).open('w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)

    def test_real_csv_water_is_purchased_water_and_missing_layers_stay_unknown(self):
        from backend.app.data.build_path_dataset import build_dataset
        paths = [{'path_id': 'walk', 'points_lat_lng': [[40.755, -73.98], [40.7552, -73.98]],
                  'geometry_provenance': 'test fixture'}]
        result, layers = build_dataset(self.source, paths, '2026-07-15T13:30:00', pace_mps=1.3)
        row = result['paths'][0]
        self.assertEqual(row['water_purchase_points'], 1)
        self.assertIsNone(row['number_of_waterbodies'])
        self.assertIsNone(row['drinking_water_points'])
        self.assertIsNone(row['number_of_cooling_centers'])
        self.assertIsNone(row['bus_stop_shade'])
        self.assertEqual(row['average_temperature_f'], 90)
        self.assertEqual(len(layers['water_purchase_points']['features']), 1)
        self.assertEqual(layers['building_shadows']['shaderoute']['skipped_buildings'], 1)
        self.assertGreater(row['shaded_area_percent'], 0)
        self.assertGreater(row['duration_min'], 0)
        self.assertEqual(result, build_dataset(self.source, paths, '2026-07-15T13:30:00', pace_mps=1.3)[0])
        future = build_dataset(self.source, paths, '2026-09-21T13:30:00', pace_mps=1.3)[0]['paths'][0]
        self.assertIsNone(future['average_aqi'])
        self.assertIsNone(future['shaded_area_percent'])

    def test_duplicate_ids_and_invalid_geometry_fail_without_writing(self):
        from backend.app.data.build_path_dataset import build_dataset
        path = {'path_id': 'walk', 'points_lat_lng': [[40.755, -73.98], [40.7552, -73.98]], 'geometry_provenance': 'fixture'}
        with self.assertRaises(ValueError):
            build_dataset(self.source, [path, path], '2026-07-15T13:00:00')
        for points in [[[-73.98, 40.755], [-73.98, 40.756]], [[40.755, -73.98]] * 2]:
            with self.assertRaises(ValueError):
                build_dataset(self.source, [{**path, 'points_lat_lng': points}], '2026-07-15T13:00:00')

    def test_conflicting_duplicate_water_ids_are_unavailable(self):
        from backend.app.data.path_sources import load_sources
        self.csv('water_points_midtown_34th_to_64th.csv', ['osm_id', 'name', 'shop_type', 'lat', 'lng'],
                 [['123', 'A', 'deli', '40.755', '-73.98'], ['123', 'B', 'deli', '40.756', '-73.98']])
        sources, warnings = load_sources(self.source)
        self.assertNotIn('water_shops', sources)
        self.assertTrue(any('duplicate' in warning for warning in warnings))

    def test_no_usable_buildings_cannot_prove_zero_shade(self):
        from backend.app.data.build_path_dataset import build_dataset
        self.csv('buildings_midtown_34th_to_64th.csv', ['num_floors', 'bldg_area_sqft', 'lat', 'lng'],
                 [['', '100', '40.755', '-73.98']])
        path = {'path_id': 'walk', 'points_lat_lng': [[40.755, -73.98], [40.7552, -73.98]], 'geometry_provenance': 'fixture'}
        row = build_dataset(self.source, [path], '2026-07-15T13:00:00')[0]['paths'][0]
        self.assertIsNone(row['shaded_area_percent'])
        self.assertEqual(row['quality']['shaded_area_percent']['coverage_fraction'], 0)

    def test_broken_raw_manifest_does_not_hide_valid_csv_water(self):
        from backend.app.data.path_sources import load_sources
        (self.source / 'raw').mkdir()
        (self.source / 'raw/sources.json').write_text('{broken')
        sources, warnings = load_sources(self.source)
        self.assertEqual(len(sources['water_shops']['features']), 1)
        self.assertNotIn('traffic_roads', sources)
        self.assertTrue(any('manifest' in w for w in warnings))

    def test_midtown_conditions_do_not_expand_to_an_outside_route(self):
        from backend.app.data.build_path_dataset import build_dataset
        path = {'path_id': 'outside', 'points_lat_lng': [[40.70, -73.98], [40.701, -73.98]], 'geometry_provenance': 'fixture'}
        row = build_dataset(self.source, [path], '2026-07-15T13:00:00')[0]['paths'][0]
        self.assertIsNone(row['average_temperature_f'])
        self.assertEqual(row['quality']['average_temperature_f']['coverage_fraction'], 0)


if __name__ == '__main__':
    unittest.main()
