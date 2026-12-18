# P3 Path Dataset Preparation Plan

> **Status:** Revised per user instructions on 2026-09-20; offline preparation implemented and validated; runtime integration remains pending.
> **For agentic workers:** Use superpowers:executing-plans to implement the approved scope task by task in this session.

**Goal:** Produce reproducible, source-backed metric rows for resolved walking paths, ready for Pratham to connect between P2 and P4.

**Architecture:** Start with an offline Python builder under `backend/app/data/`, using the existing source snapshots and projected distance calculations. Accept full resolved geometry and departure context through an explicit input contract. Export JSON containing metrics and quality metadata, plus a readable comparison report.

**Tech stack:** Python 3.12+, standard-library CSV/JSON/unittest, existing offline Shapely and pyproj dependencies.

**Spec:** `docs/two-call-routing-plan.md`, especially Path dataset and phase 3 acceptance; `backend/app/data/sources/DATA_DICTIONARY.md` governs source interpretation.

## Proposed scope and alternatives

Recommended: prepare an offline builder and test its contract against existing street-following path geometries. This can proceed before P1/P2 are implemented. It establishes metric semantics without coupling dataset work to routing providers or the app request handler.

Alternative: integrate directly into `exposure.py` now. This brings metrics into the running app sooner, but couples Jai/Himali's data work to Pratham's unfinished geometry contract and risks scoring geometry that the frontend later changes.

Alternative: derive LiDAR shadows first. This gives a stronger eventual shade input but delays the count, coverage, conditions and provenance work. Surface/shadow generation belongs to P6.

The user requested a derived road-shade dataset in this milestone. Compute shadow length as building height divided by tangent of solar elevation, sweep estimated square building footprints away from the sun, and union their intersection with a 12 ft road/path corridor to derive square metres and percent. Include estimated building interiors and mapped tunnel/covered/indoor road portions. Preserve the distinction between estimated footprints and verified walking connectivity. LiDAR integration remains P6.

The user selected the existing water-points CSV for this pass. It supplies purchased-water opportunities. Remove new waterbody collection from scope; keep the waterbody field null rather than relabel shops as rivers/lakes. Existing mapped fountains remain a separate optional metric.

## Global constraints

- No em dashes in new text, code comments or generated reports.
- Keep raw CSVs, current `routes.json`, app behavior, API shapes and `/chat` unchanged.
- Geo dependencies remain in the offline environment at `backend/app/data/.venv`; do not add pyproj or other heavy dependencies to `backend/requirements.txt`.
- The offline callable is an integration reference, not a Lambda-ready module. Runtime integration will require a separate dependency review with Pratham.
- No paid APIs, fresh routing calls or LLM calls are needed for the local preparation milestone.
- Preserve `[lat, lng]` at the route boundary; explicitly convert to GeoJSON `[lng, lat]` and EPSG:32618 for metric joins.
- Snapshot coverage and evidence completeness are distinct. Partial or unavailable evidence must remain visible.
- Update the data dictionary with the new output contract. Edit only `AGENTS.md` for status updates, then run `scripts/sync_agent_docs.sh --from AGENTS.md`.

## Findings from the local inspection

- CSV headers and row counts match the dictionary: 9,147 trees, 6,868 building records, 173 shops, 360 stops and 21 mocked cooling candidates.
- Local normalized snapshots exist for 2,025 road ways and 53 drinking-water locations. Their manifest statuses are `ok`; implementation must still verify hashes and geometry.
- CSV coverage starts at latitude 40.747, missing the southern part of the project bbox. Full-path counts must account for the entire search corridor, not just the centerline.
- Conditions have 24 hourly rows for July 15, 2026. There is no support for silently applying them to July 21 or September 21.
- Five existing coordinate sequences are documented as OSRM pedestrian routes. They can exercise the builder without pretending to be newly validated P2 output. Their old metric rows must not be reused.
- `enrich_segments.py` already implements source checks, coordinate projection, road classification and date-aware background AQI. Its segment-level preserve-old-values behavior is unsuitable for new arbitrary paths.

## Proposed input and output

CLI input is a JSON object with `paths`; departure time is an explicit CLI argument. Output records `schema_version` and normalized `departure_time`. Each path supplies a unique `path_id`, full `points_lat_lng`, `geometry_provenance`, optional router `duration_min` and optional router `distance_m`.

Require an explicit date and time. Interpret naive datetimes in America/New_York; normalize offset-aware timestamps. Reject ambiguous or nonexistent naive local times. P1/P2, not this builder, establish walking connectivity. Preserve input geometry exactly and include its hash in the output.

Compute projected geometry length for sampling. Preserve router totals when supplied and report calculated length separately for audit. For the existing fixture paths, derive duration from an explicitly supplied pace of 1.3 m/s and label it estimated; do not present it as a router duration.

Each output row contains all roadmap metric keys, with JSON null for unknown values. Add `estimated_cooling_opportunities`, geometry identity, and per-metric `quality`. Quality records source ID/hash, source date or timestamp, method, unit, coverage fraction, evidence status, missing reason, and count completeness. Unknown source timestamps remain null.

For count metrics, a fully covered search corridor permits an inventory count. Partial coverage produces a null full-path count, with `observed_count` in quality as a lower bound. For sheltered stops, distinguish mapped-positive counts from unknown/mock shelter attributes and report unknown counts. A count of mapped-positive shelters is not the total number of real shaded stops.

## Metric rules

| Metric | Initial computation |
| --- | --- |
| Trees | Unique `gbif_id` within 15 m of the entire path; retain historical vitality/health semantics. |
| Verified cooling centers | Null until a verified inventory exists. |
| Estimated cooling opportunities | Unique mocked facility candidates within 75 m, explicitly unverified; do not combine parks with facility counts. |
| Waterbodies | Null; the requested CSV supplies water-purchase opportunities instead. |
| Bus-stop shade | Unique OSM-sourced `has_shelter=true` stops within 30 m; roof shade remains an assumption; mocked rows are unknown. |
| Drinking water | Unique mapped drinking-water entities within 50 m, applying the existing restrictive-access exclusions; operating status unverified. |
| Water purchase | Unique shops within 50 m, separate from free water. |
| Temperature, humidity, AQI | Match the local date and containing hourly bin of the documented July 15 scenario; mark city-scale resolution and hourly-bin method. Other dates return null. |
| Traffic proxy | At 10 m samples, strongest recognized road class within 15 m using existing 0.15/0.5/0.9 mapping. No recognized match gives null, not clean air or an inherited label. |
| Shade area percentage | Recompute estimated shadow unions and mapped coverage over a 12 ft corridor. Source or solar gaps stay explicit. |

Sample at chainages 0, 10, 20, ... metres and the final endpoint, deduplicating coincident endpoints. Assign each sample the distance between adjacent chainage midpoints, with the route ends as boundaries. Weights must sum to route length, including backtracking. Continuous means divide the weighted sum by valid represented distance; coverage is valid distance divided by full length. Counts use exact full-polyline distance queries and source identities, independent of sample spacing.

## Tasks and acceptance checks

### 1. Define the contract and geometry sampler

**Create:** `backend/app/data/path_metrics.py`, `backend/app/data/tests/test_path_dataset.py`.

**Interface:** `build_dataset(source_dir, paths, departure_time, pace_mps=None) -> (report, layers)` in `build_path_dataset.py`; `paths` follows the contract above and the builder loads validated local evidence. Sampling helpers stay internal.

- [x] Verify empty paths, duplicate IDs, nonfinite/reversed coordinates, zero-length paths, repeated vertices, backtracking, invalid duration and invalid pace through unit tests and input-rejection checks.
- [x] Implement validation and projected sampling. Reject invalid geometry input with a path-specific error rather than generating a metric row.
- [x] Check a 25 m fixture yields chainages 0, 10, 20, 25 and weights 5, 10, 7.5, 2.5. A constant value must retain the same average when the input line has extra vertices.
- [x] Test naive/offset-aware New York time handling and ambiguous/nonexistent local timestamps.
- [x] Run the targeted unittest module and confirm expected geometry hashes remain stable.

### 2. Load evidence with explicit coverage

**Create:** `backend/app/data/path_sources.py`, `backend/app/data/tests/test_path_dataset.py`.

**Interface:** `load_sources(source_dir) -> (layers, warnings)`, with projected features, source identities, extent, provenance and load warnings per dataset.

- [x] Validate missing sources, conflicting duplicate IDs and malformed raw manifests in P3 tests; retain the existing raw-loader malformed/incomplete snapshot and boolean/provenance regression coverage.
- [x] Load existing CSV/GeoJSON sources using their actual headers. Reuse small existing helpers where appropriate; do not import the entire segment-enrichment workflow into the new builder.
- [x] Preserve unknown evidence and load warnings. Use source-specific IDs; never merge numeric OSM CSV IDs with typed IDs from another source without a verified crosswalk.
- [x] Test a corridor crossing the source boundary and an outside-route scenario. Ensure partial full-path count null and observed lower bounds differ from source-covered zero results.

### 3. Compute counts, conditions and traffic proxy

**Modify:** `path_metrics.py`; extend `test_path_dataset.py`.

- [x] Verify 15/30/50/75 m threshold joins and repeated-visit deduplication; retain mock-shelter evidence tests in the existing enrichment suite.
- [x] Implement unique full-path counts, per-metric quality and separate verified/estimated cooling fields.
- [x] Test source-covered empty inventories produce zero; unavailable inventories produce null.
- [x] Test July 15 13:30 uses the documented 13:00 bin, an offset timestamp resolves to the correct local bin, other dates produce null, and missing fields do not erase unrelated valid fields.
- [x] Implement distance-weighted traffic sampling with no invented fallback. Test unequal weights, partial road support and all-missing support.
- [x] Compute shade using task 4; never reuse legacy path metrics or hand-authored segment labels by matching path IDs.

### 4. Derive road-shade and water-purchase layers

**Create:** `backend/app/data/road_shade.py`; extend `build_path_dataset.py` and `tests/test_path_dataset.py`.
**Generate:** `sources/enriched/path_dataset/building_shadows.geojson`, `road_shade.geojson`, `water_purchase_points.geojson`.

- [x] Estimate building height as floors times 12 ft and square footprint side as sqrt(floor area / floors), converting to metres. Skip unusable dimensions and record source hash and row identity.
- [x] Compute shadow length using height / tan(elevation), translating footprints away from solar azimuth. Use the supported July 15 hourly solar snapshot.
- [x] Union shadow footprints and building interiors before corridor intersection; test direction and double-count prevention with analytical fixtures.
- [x] Include mapped covered ways and exact shared covered line portions of paths. Test that crossing a tunnel at a point, bridge=yes and negative layer alone do not imply overhead cover.
- [x] Retain building-interior and mapped-cover evidence without solar data. Distinguish night, low sun and unsupported snapshots.
- [x] Export all 173 supplied water-shop points with purchase/unverified labels and preserve their source identity. Keep fountains and waterbodies separate.

### 5. Export two reproducible examples and document the handoff

**Create:** `backend/app/data/build_path_dataset.py`, `docs/path-dataset.md`.
**Modify:** `sources/DATA_DICTIONARY.md`, project status through the synced agent-doc pair.
**Generate:** `sources/enriched/path_dataset/path_dataset.json`, `sources/enriched/path_dataset/path_dataset.md`.

- [x] Add a CLI accepting a candidate JSON file and an explicit departure time, plus a documented adapter for `paths_coordinates.csv` fixtures.
- [x] Run `direct_42nd_st` and `via_45th_st_north` at July 15, 2026, 13:00 local with the explicit 1.3 m/s fixture pace. Export the exact geometry hash, all metric fields and evidence metadata.
- [x] Repeat the run and compare metric rows and source hashes. Generation timestamps may differ; computed values must not.
- [x] Repeat at September 21, 2026, 13:00 local and confirm weather/AQI are null with the date-mismatch reason.
- [x] Run `backend/app/data/.venv/bin/python -m unittest discover -s backend/app/data/tests -v`, covering existing enrichment regressions and the new fixtures.
- [x] Document how Pratham supplies P2 geometry and router totals and consumes P3 JSON. Keep Lambda/runtime integration a separate reviewed change.
- [x] Mark only the completed preparation milestone in project status. Leave full P3 unchecked until its remaining acceptance requirements and integration are actually satisfied.

## Review focus

1. Search corridors partly outside inventories must not produce apparently complete counts. Covered by task 2 boundary fixtures.
2. Mocked cooling/shelter evidence must not become verified facts. Covered by task 3 provenance fixtures.
3. Same-grid weather must remain equal across routes, with no invented differences or date substitutions. Covered by task 3 and task 5 scenarios.
4. Backtracking must contribute exposure duration/distance without counting the same nearby entity twice. Covered by task 1 weights and task 3 identity fixtures.
5. Missing solar snapshots, unusable building dimensions and malformed raw manifests must not produce false zero shade or hide valid independent CSV water. Covered by regression fixtures and task 5 reports.

## Proposed completion boundary

The reviewable result is five reproducible path rows, derived road-shade and water-shop layers, a source/coverage report, tests and a documented P2/P4 handoff. Shade remains a labeled estimate. Verified-cooling and waterbody fields stay null. Full runtime P3 integration and LiDAR processing remain open.

Execution follows the user's revised instruction to create the datasets and update the dictionary. No source downloads, dependency installs, API changes or runtime wiring are needed. Changes are left uncommitted for review.


## Execution record and decisions

- User scope update: use the local shops CSV for water; replace waterbody collection with derived road shade.
- Formula interpretation: height/tan(elevation) is shadow length; geometric corridor intersection supplies area and percentage. No numerical length is mislabeled as area.
- Work stays in the shared checkout with reversible, uncommitted edits; no deployment or external write occurs.
- Reuse the existing raw-source validator and road classification helpers; isolate malformed raw manifests so independent CSV inputs still work.
- Implemented `path_sources.py`, `path_metrics.py`, `road_shade.py`, `build_path_dataset.py` and analytical/integration tests.
- Fresh review identified all-invalid building inventories falsely proving zero shade and malformed raw manifests blocking CSVs. Both now have reproducing regression tests and fixes.
- Initial source inspection: building point extrema exceed the documented CSV bbox. Document observed extrema without claiming enlarged complete inventory coverage.
- Shade provenance includes building, solar and covered-road sources and hashes.

- Final validation: 29 unittest cases passed, including 12 existing enrichment regressions. All three derived GeoJSON layers have valid nonempty geometry. Two identical CLI runs were byte-identical across all outputs; September inputs retained unknown weather/AQI and unroofed shade. All 52 explicitly covered road records had 100% modeled cover. Original CSVs and routes.json hashes were unchanged; AGENTS.md and CLAUDE.md were synchronized.
