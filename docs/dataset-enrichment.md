# Offline segment enrichment

The repository already has the working app and contract hardening. Dataset Track 1 is partially implemented: this pass reuses existing CSVs, enriches the nine Midtown demo segments, and exports pollution records for all 13 segments. Union Square keeps its original route data. Building, tree, sun-position and heuristic sun-exposure inputs are already available in `backend/app/data/sources/`. LiDAR point-cloud downloads and their provenance are under `sources/lidar/`; see that folder's README. Bedrock remains in the agreed project scope.

## Place in the active roadmap

This is the existing offline workflow supporting the path dataset / exposure seam
in [the four-seam plan](../AGENTS.md#where-it-goes-next). The active
[two-call roadmap](two-call-routing-plan.md) proceeds from Agent 1 proposals to
resolved walking geometry, backend-computed metrics, then Agent 2 selection.
Read [the data dictionary](../backend/app/data/sources/DATA_DICTIONARY.md) for
exact schemas. Reuse these source imports for P3; the current script enriches
fixed demo segments and does not yet generate metrics for arbitrary proposed
paths. Completing every older Track 1 source gap is not a prerequisite for P1.

## Run

```bash
python3 -m venv backend/app/data/.venv
backend/app/data/.venv/bin/pip install -r backend/app/data/requirements-precompute.txt
backend/app/data/.venv/bin/python backend/app/data/pull_raw.py --fetch-missing
backend/app/data/.venv/bin/python backend/app/data/enrich_segments.py
backend/app/data/.venv/bin/python -m unittest discover -s backend/app/data/tests -v
```

For subsequent offline runs, omit `--fetch-missing` to reuse `backend/app/data/sources/raw/downloads/`. The flag refreshes the three OSM query groups, not the supplied CSVs. Review `backend/app/data/sources/reports/enrichment.md`, then apply with:

```bash
backend/app/data/.venv/bin/python backend/app/data/enrich_segments.py --output backend/app/data/routes.json
```

Restart the backend after applying because routes load at import time. No backend dependencies or API fields need changing for the enriched traffic labels, fountain flags and shelter flags to affect scoring.

## Source contracts and completed imports

Original CSV columns and files are preserved. GeoJSON uses EPSG:4326 `[longitude, latitude]`; route points retain `[latitude, longitude]`. Distance joins use EPSG:32618 in metres. Snapshot metadata includes coverage, completeness, source hashes and provenance. Attempts are logged in `backend/app/data/sources/raw/sources.md` and the latest status in `sources.json`. Invalid, failed, or insufficiently covered sources preserve the existing values.

| Source | Imported rows | Use |
|---|---:|---|
| Existing water shops CSV | 173 | Optional `water_purchase`, never a fountain |
| Existing cooling candidates CSV | 21 | Optional estimated cooling opportunity |
| Existing bus stops CSV | 360 | Shelter joins using OSM attributes only; 54 mocked rows remain unknown |
| OSM road ways | 2,025 | Relative traffic pollution proxy |
| OSM drinking water | 53 | Fountain proximity; availability unverified |
| OSM park ways | 51 | Estimated cooling opportunity; relation-only parks excluded |
| OSM subway stations | 37 | Optional nearest station; unknown structure remains null |
| OSM subway entrances | 276 | Prepared raw source for later entrance integration |

OSM sources are from OpenStreetMap contributors via `https://overpass-api.de/api/interpreter`. Exact queries and original responses are kept under `backend/app/data/sources/raw/downloads/`; normalized sources are under `backend/app/data/sources/raw/`. These generated directories are gitignored, so use the fetch command on a fresh checkout.

## Air quality by segment

`backend/app/data/sources/segment_air_quality.csv` has one row per existing route segment, keyed by `od_pair_id`, `path_id`, and `segment_id`. `street_aqi` stays blank because no street-resolution measured AQI source was available. `pollution_index` is an estimated relative index: high traffic 0.9, medium 0.5, low 0.15. It is not a US AQI value or a measured concentration.

Official truck routes take precedence when a valid snapshot is available: Through is high, Local/Limited Local medium, no nearby truck route low. The NYC endpoint returned HTTP 503 during this attempt, so this run uses OSM road classes within 15 m: primary/trunk/motorway high, secondary/tertiary medium, residential/service/living street/unclassified low. Road classification is a coarse proxy, not measured traffic volume. Where the approximate demo polyline has no road match, the original traffic label is retained and labeled `existing_traffic_label_fallback`. Cross-street proximity can affect the strongest matched class.

The existing `conditions.csv` supplies separate `background_us_aqi` and `background_pm2_5` only for its documented July 15, 2026 date and matching hour. The default export is 13:00 local for that scenario. Pass `--departure-time 2026-09-21T15:00:00` for another scenario; background fields will be empty without a matching snapshot. City-scale background AQI is never converted into invented street AQI. The accompanying `backend/app/data/sources/layers/segment_pollution.geojson` uses line features and the same attributes. It is a segment export, not the future polygon-based `pollution.geojson` exposure-layer contract.

## Remaining work and limits

Mocked cooling candidates and parks add `cooling_opportunity` and `cooling_opportunity_estimated` without changing `cooling_center`. These optional annotations, water purchases, nearest stations and detailed provenance remain in static route records for later API integration. The existing API does not expose them yet. Roof shade remains an assumption, and mapped fountains are not verified open.

Official truck routes and active shed snapshots are still unavailable locally. Sheds preserve existing values. A future `sheds.geojson` needs issue/expiry dates, permit status and complete coverage metadata; the join rejects expired permits. Integration of the existing building/tree inputs, LiDAR-derived surface and sunlit layers, map checks, KB documents, Bedrock and deployment remain outstanding. Full Track 1 is therefore not marked complete.
