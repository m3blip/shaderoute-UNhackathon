# Data sources

For exact schemas, types, units, joins and missing-data rules, read
[DATA_DICTIONARY.md](DATA_DICTIONARY.md) before writing data-processing or LLM code.

Static, one-time extracts, not a live pipeline. Everything here was pulled
2026-09-19 while `data.cityofnewyork.us` (Socrata / NYC Open Data) was down
for scheduled platform maintenance, so every source below is independent of
Socrata. Scope is Midtown Manhattan, 34th St to 64th St (see "Why Midtown
only" below), except `conditions.csv` and `sun_positions.csv` which are
single-point snapshots.

## Quick reference: what's real vs mocked

| File | Locations | Attribute of interest | Status |
|---|---|---|---|
| `buildings_midtown_34th_to_64th.csv` | Real | floors, year built, area | Real |
| `trees_midtown_34th_to_64th.csv` | Real | species, health, diameter | Real |
| `water_points_midtown_34th_to_64th.csv` | Real | shop type | Real |
| `bus_stops_midtown_34th_to_64th.csv` | Real | `has_shelter` | Real for 306/360 stops, **mocked** for 54/360 (no OSM tag) |
| `bus_stops_midtown_34th_to_64th.csv` | Real | `shelter_has_shade_assumed` | **Assumed**, not independently verified (see below) |
| `cooling_centers_midtown_34th_to_64th.csv` | Real (libraries/community centers) | "is a cooling center" | **Mocked** — location is real, designation is not |
| `conditions.csv` | Real (Open-Meteo grid cell) | temp/humidity/cloud/AQI | Real |
| `sun_positions.csv` | N/A (computed) | azimuth/elevation | Real (exact astronomical calculation) |
| `paths_metrics.csv` / `paths_coordinates.csv` | Real (OSRM street routing) | shaded_area | Derived heuristic, see methodology below |

## Why Midtown only (34th St to 64th St)

The full Manhattan pull (62,569 trees / 42,023 buildings) was too slow/large
for iterating on the demo, so scope was narrowed to a lat band approximating
34th-64th St: `lat 40.747-40.769`, full east-west width of the island
(`lng -74.02 to -73.95`). The full-Manhattan files were deleted; if a wider
area is needed later, the same scripts work with a different bbox.

## Buildings: `buildings_midtown_34th_to_64th.csv`

Source: NYC Dept of City Planning's own ArcGIS FeatureServer
(`services5.arcgis.com/GfwWNkhOj9bNBqoJ/.../MAPPLUTO/FeatureServer/0`), the
same PLUTO data (`64uk-42ks` on Socrata) but hosted on Esri infrastructure.
Filtered by `Borough='MN'` plus the Midtown bounding box. 6,868 rows
(6,507 pass validity filtering: floors >= 1, area > 0, has address/year
built). `num_floors` and `bldg_area_sqft` support heuristic estimates of building
height and footprint (see path methodology below); neither is measured geometry.

## Trees: `trees_midtown_34th_to_64th.csv`

Source: GBIF occurrence API, dataset `d1e9202b-7300-4712-868c-d25133fb6f08`
("New York City Street Tree Census - 2015"), a public mirror of NYC Open
Data's 2015 Street Tree Census (`uvpi-gqnh`). Filtered with
`gadmGid=USA.33.32_1` (GADM code for New York County = Manhattan, avoids
bleed across the East/Harlem rivers) plus the Midtown bounding box.
9,147 rows.

## Water points: `water_points_midtown_34th_to_64th.csv`

Source: OpenStreetMap via the Overpass API (`overpass-api.de`), real
crowd-sourced points tagged `shop=convenience`, `deli`, `kiosk`, or
`supermarket` — i.e. places you can actually buy a bottle of water,
matching what was asked for (bodegas/delis), not official drinking
fountains. 173 rows, each with an OSM id, name (where tagged), and shop
type. Real data, not mocked.

Note: Overpass needs a real `User-Agent` header or it returns a bare 406
with no explanation — worth remembering if this query is ever rerun.

## Cooling centers: `cooling_centers_midtown_34th_to_64th.csv`

**Locations are real, the "cooling center" designation is mocked.** NYC's
actual seasonal cooling-center list isn't in any stable open dataset (the
one open-data proxy found, "Cool It! NYC" outdoor misting sites, is
Socrata-only and isn't the same thing as an indoor cooling center anyway —
see prior research). Instead, this file pulls real OSM locations tagged
`amenity=library`, `community_centre`, or `social_facility` (21 rows) —
plausible real-world cooling-center host sites, since NYC's actual program
draws mostly from libraries and community centers — and marks all 21 with
`is_cooling_center_mocked=true`. This is an assumption for demo purposes,
not a verified list of this year's actual designated sites.

## Bus stops: `bus_stops_midtown_34th_to_64th.csv`

**Locations and most shelter data are real**, not mocked. Source: OSM via
Overpass, `highway=bus_stop` nodes (360 total). OSM separately tags
`shelter=yes/no` on 306 of them — genuinely real, surveyed data, not a
Socrata dependency at all, and it resolves the original bus-stop-shelter
gap without needing NYC DOT's Socrata-only dataset.

For the 54 stops with no `shelter` tag, `has_shelter` is **mocked**: a
deterministic pseudo-random draw at a 34.6% yes-rate, matching the real
observed rate among the 306 tagged stops (106 yes / 306 = 34.6%). The
`shelter_source` column says `osm` or `mocked` per row so the two are
never confused.

`shelter_has_shade_assumed` is set equal to `has_shelter` for every row —
**assumed**, not independently verified. NYC's standard bus shelter design
includes a solid roof panel, so "has a shelter" and "shelter blocks sun"
are treated as the same thing here, but this hasn't been checked against
real shelter design/orientation data.

## Sun position: `sun_positions.csv`

Not pulled from any dataset. Computed locally with the `astral` library
(already a backend dependency, same one `solar.py` uses), one hour at a
time, for a single 24-hour snapshot on 2026-07-15. Columns: `hour`,
`azimuth_deg`, `elevation_deg`. Exact astronomical calculation, not an
approximation. One file covers all of Manhattan since sun angle barely
varies across this distance for a fixed time.

## Weather + air quality: `conditions.csv`

Source: Open-Meteo's Archive API (temperature/humidity/cloud cover) and
Air Quality API (US AQI/PM2.5), both free and keyless. One 24-hour
snapshot for 2026-07-15. Real data, but gridded at city-scale resolution
(~11km cells) — not street-level precision, and both original OD-pair test
points landed on the same grid cell, which is why one file covers all of
Manhattan.

## `paths_metrics.csv` and `paths_coordinates.csv`: methodology

Five **alternate routes between the same fixed A and B** (not five
different building pairs): 31st St & 8th Ave (near Penn Station) to 42nd
St & Lexington Ave (near Grand Central) — deliberately on a different
cross street *and* a different avenue at each end. An earlier version of
this dataset used Bryant Park to Grand Central, but those are both
essentially on 42nd St, which left the 5 "alternates" nowhere real to
diverge; this pair replaces it. Both endpoints snapped to the nearest real
row in `buildings_midtown_34th_to_64th.csv`: 252 West 31st St (333 ft from
target) and 109 East 42nd St (341 ft from target).

The five path IDs are `direct_default`, `via_8th_ave_north`,
`via_bryant_park`, `via_madison_ave`, and `via_broadway_diagonal` — this
supersedes any earlier reference to `direct_42nd_st`/`via_40th_st_south`/
`via_45th_st_north`/`via_44th_madison`/`via_41st_vanderbilt` (the Bryant
Park version's IDs), including in `DATA_DICTIONARY.md`, which has been
updated to match.

- **Route geometry**: real street-following walking directions from the
  public OSRM pedestrian-routing server (`routing.openstreetmap.de/routed-
  foot`), not straight lines. The 5 alternates are produced by forcing OSRM
  through different intermediate waypoints (`direct_default` has none; the
  other 4 route via a specific corner near 8th Ave, Bryant Park, Madison
  Ave, or a Broadway diagonal) so each one takes a genuinely different set
  of avenues, the same way the original hand-built `routes.json` paths
  differ (direct vs. park cut-through vs. side streets). OSRM's own
  `alternatives=true` was tried first but only returned 2 near-identical
  routes for this pair, hence the manual waypoint approach. Total path
  length only varies modestly across the 5 (7,006-7,415 ft, a property of
  Manhattan's grid — most reasonable routes between two grid points end up
  a similar total distance), but the exposure metrics differ a lot because
  each route runs alongside different buildings/trees/amenities:
  `shaded_area` ranges 5,922-14,235 sqft, tree count 4-28, water points
  4-7, cooling centers 0-4, bus stop shades 3-7. That's the actually
  meaningful signal for a shade-routing app, not total distance. This is
  the only real "path" input; every other path-level number below is a
  derived calculation over it.
- **shaded_area** (sq ft): for each building within 350 ft of the path,
  footprint side = `sqrt(bldg_area_sqft / num_floors)`, height =
  `num_floors * 12 ft` (assumed average floor height, not measured),
  shadow length = `height / tan(sun_elevation)`, shadow direction = `sun_
  azimuth + 180°`. A building counts as shading the path if the path falls
  within the shadow's reach and direction (40° angular tolerance). Shaded
  length is summed and multiplied by an assumed 12 ft sidewalk width,
  capped at the path's total sidewalk area. Sun angle used is the fixed
  13:00 (1pm) snapshot from `sun_positions.csv`/`conditions.csv`'s date
  (2026-07-15) — not a daily average, since shadow geometry needs one sun
  position, not an average of them.
- **no_of_trees**: real tree count within 50 ft of the path centerline.
- **no_of_waterpoints**, **no_of_cooling_centers**, **bus_stop_shades**:
  real (or, for the flagged rows above, mocked) point counts within 200 ft
  of the path centerline. `bus_stop_shades` only counts stops where
  `has_shelter` is true.
- **avg_temp, avg_aqi, humidity**: 24-hour averages from `conditions.csv`
  (same value for all 5 paths, since it's one Manhattan-wide snapshot).
- `paths_coordinates.csv`'s `path_coordinates_list` column is a JSON array
  of `[lat, lng]` pairs (a string inside the CSV cell), in the same
  `[lat, lng]` convention `routes.json` already uses.

All buffer distances, the floor-height constant, sidewalk width, and angle
tolerance are simplifying assumptions for a hackathon-scale heuristic, not
measured values — consistent with how `exposure.py`'s existing shade model
works (see the main `CLAUDE.md`).

## Not included here

The available files do not include verified cooling-center coverage, waterbody
polygons, measured street-level AQI, measured building footprint polygons, or
subway platform temperatures. LiDAR point clouds are now collected, but derived
DSM and hourly sunlit layers still need processing. See the data dictionary for
the distinction between current sources and planned outputs.

## Generated segment pollution records

`segment_air_quality.csv` is generated by `backend/app/data/enrich_segments.py` for the existing
13 route segments. Street AQI is blank where unavailable; `pollution_index` is an
explicit traffic proxy, with the method recorded per row. Background AQI stays
separate and only uses the matching date/hour from `conditions.csv`. See
[the enrichment workflow](../../../../docs/dataset-enrichment.md) for sources,
regeneration commands, uncertainty handling and outstanding work.

## LiDAR: `lidar/`

The official 2017 NYC point-cloud tiles for the project Midtown bbox are downloaded:
16 COPC LAZ files, 212,777,493 points, about 1.42 GB. All point records were decoded
and checked against header counts. See [LiDAR provenance and download instructions](lidar/README.md).
The native CRS is NAD83(2011) / UTM 18N with NAVD88/GEOID18 heights in metres.
These source point clouds complement the existing building, tree, sun-position and
heuristic path-exposure files; DSM and hourly shadow-layer generation remain pending.
