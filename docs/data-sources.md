# Data sources

ShadeRoute's data lives in `backend/app/data/sources/`. Ten CSVs are
tracked in git; everything else (OSM layers, derived path datasets, LiDAR
point clouds) is either gitignored and regenerable, or tracked only as
metadata. See [DATA_DICTIONARY.md](../backend/app/data/sources/DATA_DICTIONARY.md)
for exact schemas and units, and [README.md](../backend/app/data/sources/README.md)
for source methodology.

## Core CSVs (tracked)

| File | What it is | Provenance |
|---|---|---|
| `buildings_midtown_34th_to_64th.csv` | 6,868 PLUTO building/lot records | Real — NYC DCP via ArcGIS |
| `trees_midtown_34th_to_64th.csv` | 9,147 street tree records | Real — GBIF mirror of the 2015 NYC Street Tree Census |
| `water_points_midtown_34th_to_64th.csv` | 173 shops that sell water | Real — OpenStreetMap |
| `cooling_centers_midtown_34th_to_64th.csv` | 21 candidate facilities | Real locations, **mocked** cooling-center designation |
| `bus_stops_midtown_34th_to_64th.csv` | 360 bus stops | Real locations; shelter status real for 306, **mocked** for 54 |
| `conditions.csv` | 24-hour weather + AQI snapshot | Real — Open-Meteo, city-scale grid |
| `sun_positions.csv` | 24-hour sun azimuth/elevation | Real — computed locally via `astral`, not pulled |
| `paths_coordinates.csv` | 5 walking-route geometries, Penn Station ↔ Grand Central | Real — OSRM pedestrian routing |
| `paths_metrics.csv` | 5 rows of derived exposure metrics | Derived heuristic over the CSVs above |
| `segment_air_quality.csv` | Background AQI joined to `routes.json` segments | Real background AQI; no real street-level AQI exists |

## Derived / regenerable layers (gitignored)

| Path | Contents |
|---|---|
| `raw/*.geojson` | Normalized OSM pulls: roads (2,025), fountains (53), parks (51), subway stations (37), subway entrances (276) |
| `raw/sources.json`, `raw/sources.md` | Pull-attempt provenance log, including failed pulls |
| `enriched/path_dataset/` | Output of `build_path_dataset.py`: shade polygons, road shade, water points, per-path metrics with quality metadata |
| `enriched/routes.json` | Review copy of `routes.json` with enrichment applied |
| `layers/segment_pollution.geojson` | GeoJSON form of `segment_air_quality.csv` |
| `reports/enrichment.json` | Log of the enrichment run (changes, warnings, sources) |

## LiDAR (`sources/lidar/`)

Point-cloud metadata (`manifest.json`, `tile_index.geojson`, `metadata.xml`,
`README.md`) is tracked; the 16 `.copc.laz` files themselves (212.8M
points, ~1.42GB, NOAA 2017 acquisition) are gitignored and must be
downloaded fresh per `lidar/README.md`. Not yet used to derive shade.

## Runtime data

`backend/app/data/routes.json` is what the live API actually serves: the
original hand-built demo, 2 OD pairs, 5 paths, 13 segments. Everything
above is offline enrichment — not wired into the running API yet.
