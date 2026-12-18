import copy
import csv
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from pyproj import Transformer
from shapely.geometry import LineString, Point, mapping
from shapely.ops import transform

from backend.app.data import pull_raw, enrich_segments

TO_M = Transformer.from_crs(4326, 32618, always_xy=True).transform
TO_LL = Transformer.from_crs(32618, 4326, always_xy=True).transform
X, Y = TO_M(-73.98, 40.755)


def feature(y, properties, road=False):
    g = LineString([(X - 30, Y + y), (X + 30, Y + y)]) if road else Point(X, Y + y)
    return {'type': 'Feature', 'geometry': mapping(transform(TO_LL, g)), 'properties': properties}


def route():
    return {'od_pairs': [{'id': 'midtown', 'paths': [{'id': 'p1', 'label': 'test', 'segments': [{
        'id': 's1', 'points': [[lat, lon] for lon, lat in transform(TO_LL, LineString([(X-30,Y),(X+30,Y)])).coords],
        'building_height': 'tall', 'shade_side_deg': 90, 'street_bearing_deg': 90, 'trees': 7,
        'traffic_level': 'high', 'water_fountain': True, 'cooling_center': True,
        'bus_stop_shelter': True, 'shelter_has_shade': True,
    }]}]}]}


class EnrichmentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.raw = Path(self.temp.name)

    def layer(self, name, features, complete=True):
        doc = {'type': 'FeatureCollection', 'features': features, 'shaderoute': {
            'complete': complete, 'coverage_bbox': [-73.997,40.743,-73.963,40.770],
            'source': 'fixture', 'retrieved_at': '2026-09-19', 'sha256': 'fixture'}}
        (self.raw/f'{name}.geojson').write_text(json.dumps(doc))

    def run_enrich(self, data=None, when='2026-07-15T13:00:00', conditions=None):
        return enrich_segments.enrich(data or route(), self.raw, conditions or [], datetime.fromisoformat(when))

    def first(self, data):
        return data['od_pairs'][0]['paths'][0]['segments'][0]

    def test_road_classes_drive_proxy_without_inventing_aqi(self):
        self.layer('traffic_roads', [feature(10, {'highway':'secondary','osm_id':'1'}, True), feature(40, {'highway':'primary'}, True)])
        output, report, air = self.run_enrich()
        self.assertEqual(self.first(output)['traffic_level'], 'medium')
        self.assertEqual(air[0]['pollution_index'], 0.5)
        self.assertIsNone(air[0]['street_aqi'])
        self.assertEqual(air[0]['pollution_method'], 'osm_road_class_proxy')

    def test_missing_or_incomplete_sources_preserve_existing_values(self):
        self.layer('traffic_roads', [], complete=False)
        original=route()
        output, report, air=self.run_enrich(original)
        for key, value in self.first(original).items():
            self.assertEqual(self.first(output)[key], value)
        self.assertTrue(report['warnings'])
        self.assertEqual(air[0]['pollution_method'], 'existing_traffic_label_fallback')

    def test_no_road_match_does_not_imply_low_traffic_for_approximate_demo_geometry(self):
        self.layer('traffic_roads', [])
        output,_,air=self.run_enrich()
        self.assertEqual(self.first(output)['traffic_level'],'high')
        self.assertEqual(air[0]['pollution_method'],'existing_traffic_label_fallback')

    def test_cli_cannot_overwrite_original_condition_csv(self):
        routes=self.raw/'routes.json';routes.write_text(json.dumps(route()))
        conditions=self.raw/'conditions.csv';conditions.write_text('hour,us_aqi,pm2_5\n13:00,91,21.1\n')
        original=conditions.read_bytes()
        with patch.object(enrich_segments,'SOURCE_DIR',self.raw):
            with self.assertRaises(ValueError):
                enrich_segments.write_outputs(routes,self.raw/'raw',self.raw,self.raw/'result.json',
                                              self.raw/'report.json',conditions,datetime(2026,7,15,13))
        self.assertEqual(conditions.read_bytes(),original)

    def test_mocked_shelters_do_not_establish_presence_or_absence(self):
        for shelter in ('true','false'):
            self.layer('bus_stops', [feature(10, {'has_shelter':shelter, 'shelter_source':'mocked'})])
            self.assertTrue(self.first(self.run_enrich()[0])['bus_stop_shelter'])
        self.layer('bus_stops', [feature(10, {'has_shelter':'false','shelter_source':'osm'})])
        self.assertFalse(self.first(self.run_enrich()[0])['bus_stop_shelter'])

    def test_shops_are_not_fountains_and_cooling_is_an_estimate(self):
        self.layer('water_shops', [feature(20, {'osm_id':'shop','shop_type':'deli'})])
        self.layer('cooling_candidates', [feature(60, {'osm_id':'library','is_cooling_center_mocked':'true'})])
        data=route();self.first(data)['water_fountain']=False;self.first(data)['cooling_center']=False
        output, report, _=self.run_enrich(data)
        seg=self.first(output)
        self.assertFalse(seg['water_fountain'])
        self.assertTrue(seg['water_purchase'])
        self.assertFalse(seg['cooling_center'])
        self.assertTrue(seg['cooling_opportunity'])
        self.assertTrue(seg['cooling_opportunity_estimated'])

    def test_grid_aqi_is_separate_and_only_matches_snapshot_date(self):
        conditions=[{'hour':'13:00','us_aqi':'91','pm2_5':'21.1'}]
        _,_,air=self.run_enrich(conditions=conditions)
        self.assertEqual(air[0]['background_us_aqi'],91)
        self.assertIsNone(air[0]['street_aqi'])
        _,_,air=self.run_enrich(when='2026-09-19T13:00:00',conditions=conditions)
        self.assertIsNone(air[0]['background_us_aqi'])

    def test_expired_sheds_and_distance_thresholds(self):
        self.layer('sheds', [feature(10, {'permit_status':'Permit Issued','issued_date':'2026-01-01','expired_date':'2026-07-01'})])
        self.assertFalse(self.first(self.run_enrich()[0])['sidewalk_shed'])
        self.layer('fountains', [feature(51, {'amenity':'drinking_water'})])
        self.assertFalse(self.first(self.run_enrich()[0])['water_fountain'])
        self.layer('fountains', [feature(49, {'amenity':'drinking_water'})])
        self.assertTrue(self.first(self.run_enrich()[0])['water_fountain'])

    def test_outside_pair_and_teammate_attributes_preserved_and_repeatable(self):
        data=route();outside=copy.deepcopy(data['od_pairs'][0]);outside['id']='union'
        outside['paths'][0]['segments'][0]['points']=[[40.735,-73.99],[40.731,-73.997]]
        data['od_pairs'].append(outside)
        self.layer('traffic_roads', [])
        output,_,_=self.run_enrich(data)
        self.assertEqual(output['od_pairs'][1],data['od_pairs'][1])
        for key in ('points','building_height','shade_side_deg','street_bearing_deg','trees'):
            self.assertEqual(self.first(output)[key], self.first(data)[key])
        self.assertEqual(output,self.run_enrich(output)[0])

    def test_malformed_snapshot_cannot_turn_absence_into_false(self):
        self.layer('fountains',[{'type':'Feature','geometry':None,'properties':{}}])
        self.assertTrue(self.first(self.run_enrich()[0])['water_fountain'])

    def test_overpass_timeout_is_not_a_complete_snapshot(self):
        with self.assertRaises(ValueError):
            pull_raw.overpass_features({'remark':'runtime error: timeout','elements':[]}, 'traffic_roads')

    def test_csv_import_preserves_original_properties_and_rejects_bad_coordinates(self):
        source=self.raw/'shops.csv'
        source.write_text('osm_id,lat,lng,shop_type\n1,40.755,-73.98,deli\n')
        features=pull_raw.csv_features(source)
        self.assertEqual(features[0]['properties']['lat'],'40.755')
        self.assertEqual(features[0]['geometry']['coordinates'],[-73.98,40.755])
        source.write_text('osm_id,lat,lng,shop_type\n1,NaN,-73.98,deli\n')
        with self.assertRaises(ValueError):
            pull_raw.csv_features(source)


if __name__=='__main__': unittest.main()
