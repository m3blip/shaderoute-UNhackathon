# P3 offline path dataset

The builder produces path metrics, estimated road-shade areas, building shadow polygons and water-shop points from existing local sources. It does not change the running route API. Exact schemas and limitations are in the [data dictionary](../backend/app/data/sources/DATA_DICTIONARY.md#derived-p3-path-and-road-shade-datasets).

Use the existing offline environment:

```bash
backend/app/data/.venv/bin/python backend/app/data/build_path_dataset.py \
  --departure-time 2026-07-15T13:00:00 --pace-mps 1.3
backend/app/data/.venv/bin/python -m unittest discover -s backend/app/data/tests -v
```

Outputs are under `backend/app/data/sources/enriched/path_dataset/`:

- `path_dataset.json`: five example metric rows, geometry hashes and per-metric quality.
- `path_dataset.md`: comparison and missing-evidence notes.
- `water_purchase_points.geojson`: 173 CSV-derived shops.
- `building_shadows.geojson`: estimated footprints swept away from the sun.
- `road_shade.geojson`: 1,602 clipped road ways and corridor-shade estimates in the initial snapshot.

These outputs are ignored by Git. On a fresh checkout, restore the raw road/fountain snapshots using [the enrichment workflow](dataset-enrichment.md). Missing snapshots yield explicit unavailable metrics; source CSVs remain independent. No new dependency is needed beyond `backend/app/data/requirements-precompute.txt`. Never install its geo dependencies into the backend runtime environment.

To evaluate P2 candidates, pass `--input candidates.json`. Its shape is:

```json
{
  "paths": [{
    "path_id": "candidate_1",
    "points_lat_lng": [[40.7536, -73.9832], [40.7536, -73.9820]],
    "geometry_provenance": "ORS resolved walking geometry",
    "distance_m": 101.0,
    "duration_min": 1.3
  }]
}
```

Coordinates above illustrate the schema, not a validated walking route. Supply the full resolved geometry and actual router totals. When router duration is omitted, an explicit `--pace-mps` enables a labeled estimate. `--output-dir` can keep separate date/hour exports; otherwise a new run replaces the dedicated derived output files.

The shade formula first computes shadow length: `height_m / tan(radians(elevation_deg))`. Estimated square footprints and heights come from building floor counts and floor area. The shadow polygon includes the estimated building interior and extends away from the sun. Unioning its intersection with a 12 ft road/path corridor produces square metres and percent without double counting.

Mapped tunnel, building-passage, covered and indoor ways are treated as covered. A surface crossing does not inherit a tunnel's cover. Arbitrary paths require exact shared line portions to inherit mapped cover, so differently snapped geometry can miss it; P2 should eventually provide segment-level source references and elevation context. Estimated footprint overlap does not validate indoor walkability. The road layer preserves source access tags and is not a walking-routing network.

Solar and conditions CSVs support only July 15, 2026, hourly bins. Other dates leave unroofed shade and weather/AQI unknown. Night means no direct sun; low positive solar elevations up to 2 degrees remain unknown unless fully covered. Canopy, cloud effects and LiDAR shadows are outside this heuristic.

Water input is the existing shops CSV as requested. Shops stay separate from fountains and waterbodies. Verified cooling centers and waterbody counts remain null. Counts, traffic proxy, shade and background AQI must retain their `quality` records when handed to the second LLM.

Runtime integration remains Pratham's P2/P3/P4 work: the offline implementation uses pyproj and cannot be imported directly into the lightweight Lambda environment. P6 can replace the estimated shade layer behind the same metric fields.
