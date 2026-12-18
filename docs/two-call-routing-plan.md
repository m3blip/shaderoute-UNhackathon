# ShadeRoute: two-call route planning roadmap

This is the active roadmap. It replaces the earlier avoid-and-score-first sequence. The working frontend, API, source files, enrichment tools and fallback scoring are retained. This document describes planned behavior; the two-call flow is not implemented yet.

The [four-seam table](../AGENTS.md#where-it-goes-next) is the concise architecture
and ownership reference: candidate paths (Agent 1), path dataset/exposure (backend
computation), narration/selection (Agent 2), and hosting. This document expands
those same seams into contracts and implementation phases. Agent 1 and Agent 2
name application responsibilities; their deployment as Bedrock resources is an
implementation choice, not a requirement to duplicate the hosting stack.

## User journey

1. The user supplies X (from) and Y (to), departure time and existing filter toggles.
2. LLM call 1 proposes several candidate paths. Each has a path ID, a textual description such as “X to Y via A, B and C”, and an ordered list of major coordinates.
3. The backend validates those proposals, resolves connected walking geometry and builds one dataset row per path using the existing local sources.
4. LLM call 2 receives the candidate dataset plus the user's filters and chooses the best eligible path, with an explanation based on the supplied values.
5. The user sees the chosen path, explanation and metrics on the map. Existing alternate-route display can remain available.

```mermaid
flowchart TD
    A[User: X, Y, departure time and filters] --> B[LLM 1: candidate IDs, descriptions and major coordinates]
    B --> C[Validate candidates and resolve walking geometry]
    C --> D[Sample route coordinates and compute path dataset]
    D --> E[Apply detour budget]
    E --> F[LLM 2: dataset plus filters]
    F --> G[Validate selected path ID]
    G --> H[Display selected geometry, metrics and explanation]
```

## Candidate proposal contract

Working defaults: request three distinct candidates and at most eight major coordinates per candidate, including X and Y. These are implementation defaults, not additional user requirements.

```json
{
  "paths": [
    {
      "path_id": "candidate_1",
      "description": "Walk from X to Y via A, B and C",
      "major_coordinates": [
        {"lat": 40.7536, "lng": -73.9832},
        {"lat": 40.7527, "lng": -73.9772}
      ]
    }
  ]
}
```

Call 1 proposes paths; it does not supply environmental measurements. Validate structured output, unique IDs, finite coordinates, supported geography, endpoint agreement and waypoint order. Descriptions are proposals until checked against the resolved route. Reject implausible or disconnected proposals and remove duplicate resolved paths.

Use the existing free ORS/Valhalla walking-routing integration where reusable to turn major coordinates into a continuous route. Reuse or adapt it behind the backend seam so the same geometry is measured and returned to the map. Straight lines between LLM waypoints are not verified walking directions. This route-resolution step supports LLM 1; it does not replace it with the old avoid-and-score pipeline. Do not make the frontend independently reroute the winning path after scoring.

Retain stable path IDs through proposal, geometry, metrics, selection and display. Validate any turn-by-turn claims against the routing response; otherwise show only a high-level route summary.

## Path dataset

One row per validated path. Keep the requested metrics, plus duration and quality metadata needed to compare them honestly. Store generated artifacts under `backend/app/data/sources/`, with dataset scripts under `backend/app/data/`.

Offline preparation now exists in `build_path_dataset.py`; see [the workflow](path-dataset.md). The 2026-09-20 scope update uses the existing water-shop CSV for water access and derives estimated road shade from building height, solar elevation/azimuth and mapped covered ways. The height/tangent formula supplies shadow length; unioned corridor intersections supply area. New waterbody collection is deferred in this pass, so its reserved count remains null. P2/P4 integration and the remaining source gaps are still pending.

| Field | Meaning and computation |
|---|---|
| `path_id` | ID shared with LLM 1 and the map geometry |
| `shaded_area_percent` | Percentage of a consistently defined walking corridor covered by shade at the requested time, 0 to 100. Use unioned shade coverage to avoid double counting. If only line samples exist, report an explicitly labeled shaded-length estimate rather than claiming measured shaded area. |
| `number_of_trees` | Unique tree IDs within 15 m of the resolved path; deduplicate across samples. Use the existing tree inventory and its actual status fields. |
| `number_of_cooling_centers` | Count of verified designated cooling centers within 75 m. The existing mocked candidates are a separate `estimated_cooling_opportunities` count, never confirmed centers. Unknown verified coverage produces null, not zero. |
| `number_of_waterbodies` | Unique rivers, lakes or ponds intersecting a 50 m path buffer. Working interpretation of “waterbodies”; distinct from fountains or water shops. This polygon source still needs collection. |
| `bus_stop_shade` | Count of unique OSM-confirmed sheltered bus stops within 30 m; roof shade is an estimate. Preserve unknown/mock status. |
| `average_temperature_f` | Distance-weighted mean of supported temperature observations/estimates at route samples, in degrees Fahrenheit |
| `average_aqi` | Distance-weighted mean of supported AQI at route samples, or null if unavailable. Include spatial resolution and time; city-scale background may be identical for every path. |
| `humidity_percent` | Distance-weighted mean relative humidity at route samples, 0 to 100 |
| `pollution_proxy_index` | Separate distance-weighted traffic proxy when street AQI is unavailable; retain the existing 0 to 1 scale and identify the method. Never relabel it AQI. |
| `duration_min`, `distance_m` | Walking-route totals used for speed preference and detour eligibility |
| `drinking_water_points`, `water_purchase_points` | Separate optional counts that preserve the existing Water filter's meaning; waterbody proximity does not imply drinking-water access |
| `quality` | Per-metric source, timestamp, method, coverage fraction, unit, estimated/verified status and missing-data reason |

Sample along the full resolved geometry at a consistent spacing, initially 10 m, including endpoints. Major LLM coordinates alone are too sparse to represent the whole path. Aggregate a continuous value as `sum(value * represented_distance) / sum(valid_represented_distance)` and report the covered fraction separately. Never let missing observations silently become zero. Counts use unique source entities along the whole path, not averages or sums of duplicate sample hits. Shade uses an area fraction, or a clearly labeled length-based fallback.

Resolve departure times in `America/New_York`. Initially evaluate the path at departure time; walking-time-dependent sampling can follow. The existing July 15 hourly snapshots only support that date and hour. Do not silently use them for July 21, September 21 or current conditions. A single grid cell may legitimately give all paths the same temperature, AQI and humidity.

## Existing data to reuse

- Buildings: 6,868 existing records with locations and PLUTO attributes.
- Trees: 9,147 inventory records.
- Sun/exposure: 24 hourly sun-position rows and five existing heuristic path-metric rows. The five coordinate rows describe specific fixed-trip alternatives; their metrics cannot be assigned to new LLM paths without recomputation.
- Conditions: 24 hourly rows for the documented July 15, 2026 scenario.
- Refuges: 173 water shops, 360 bus stops and 21 mocked cooling candidates, plus local raw OSM fountain and park sources.
- Pollution: 13 existing segment records and 2,025 raw OSM road ways. Rejoin road data to newly proposed paths; do not transfer metrics using path IDs from another trip.
- LiDAR: 16 downloaded official tiles, 212,777,493 validated points. Preserve the native CRS and provenance. Surface/shadow derivation remains required work, but the two-call prototype can first use explicitly labeled existing heuristics.

Waterbody polygons and verified cooling-center coverage are gaps. LiDAR and building/tree/sun inputs remain part of the plan. Data collection already completed should not be repeated just to change the routing flow.

## Second LLM call and ranking

Input: validated candidate descriptions, computed dataset rows, metric quality, user filters, departure context and detour limits. Preserve the existing `none` / `some` / `lots` detour presets (10% / 35% / 70%). Resolve a baseline fastest walking route and exclude candidates outside its budget before selection. Keep that baseline as an eligible fallback.

Output: `recommended_path_id`, `summary`, `tradeoffs` and `per_path_notes`, retaining the existing recommendation contract. The chosen ID must be in the supplied eligible set. The model must use provided values, acknowledge missing metrics, label proxies and estimates, and make no medical claims. It must not invent scores, route geometry or new candidate IDs.

Shade favors shade coverage; clean air favors supported AQI or the explicitly labeled traffic proxy; speed favors duration; cooling favors verified centers with estimated opportunities distinguished; water favors drinking-water access; shaded transit favors sheltered stops. Waterbodies remain a displayed metric unless a new user filter is explicitly added.

Extend the existing `recommend_route()` seam for call 2 and retain deterministic scoring on timeout, malformed output or an invalid selected ID. Add a separate candidate-proposal seam for call 1. Bedrock remains the planned provider integration, with Gemini and deterministic/routing fallbacks retained. The normal successful flow has two LLM calls; fallbacks must not require extra model calls. KB context can support narration but cannot supply fabricated path measurements.

If call 1 fails, use existing curated candidates for known demo trips or verified walking-router alternatives/baseline for other trips. If routing also fails, return a clear unavailable result; never label synthetic straight-line geometry as a verified walk. If fewer than three distinct candidates survive, return the actual count rather than duplicate paths.

## Retained narration and hosting commitments

`/chat` is a separate feature. This routing pivot leaves its endpoint, behavior
and existing Bedrock Agent configuration unchanged.

Pratham owns the Bedrock Agent + Knowledge Base on OpenSearch Serverless integration.
The KB retains refuge POIs, station facts and regime guidance, with documents supplied
by Himali and Jai. Call 2 performs selection and narration using the backend's computed
metrics and supporting KB context. Gemini and deterministic scoring remain fallbacks;
no third narration call is required. The KB does not replace spatial computation.

Pratham owns backend deployment: keep FastAPI, wrap it with `mangum`, expose it through
a Lambda Function URL and configure `CORS_ORIGINS` from the environment. Maitri and
Pratham decide frontend hosting: the SSR app needs a server runtime, either Cloudflare
Workers via Lovable or nitro `aws-lambda`. `VITE_API_BASE_URL` points at the backend.
The retained KB workstream has three explicit tasks in `AGENTS.md`:

1. **6. KB docs (Himali, Jai):** implement `backend/app/data/build_kb.py`, emitting entity Markdown and `.md.metadata.json` sidecars plus guidance under `backend/app/data/sources/kb/`, then upload to S3 `kb/`.
2. **7. Bedrock KB (Pratham):** Titan Text Embeddings V2 and OpenSearch Serverless; entity data without chunking, guidance with fixed-size chunking; sync and verify filtered retrieval.
3. **8. Bedrock narration / selection (Pratham):** integrate the routing Agent, KB and any required action group into call 2 behind `llm.py`, with Bedrock preferred, Gemini next and deterministic scoring retained. Keep the current human-readable `source` phrase while identifying Bedrock. This supports P4 and does not change the separate `/chat` configuration.

These commitments survive the routing pivot. Use [the AWS runbook](aws-clickops.md)
for the deployment steps, and retain the OpenSearch teardown task.

## Implementation phases and acceptance

1. **Candidate schema and first LLM call.** Add the proposal contract and provider seam using current X/Y inputs. Test valid and malformed responses, duplicate IDs, missing endpoints and out-of-area coordinates. Done when a fixed Midtown trip produces inspectable structured proposals or a clear fallback.
2. **Walking geometry resolution.** Resolve and validate proposal waypoints, remove duplicate paths, attach duration/distance and a fastest baseline. Done when each candidate is a connected walk from X to Y and the measured polyline is the one returned for display.
3. **Path dataset builder.** Reuse existing data tools and sources to sample new routes and emit the table above. Add waterbody collection; keep unverified cooling/AQI values explicit. Done when two candidate geometries produce reproducible, source-backed metrics, deduplicated counts and correct missing-data behavior.
4. **Second LLM selection.** Adapt the existing recommendation seam to consume those rows and filters. Enforce budget and selected-ID validation. Done when filter changes produce explainable choices and provider failures still return an eligible deterministic choice.
5. **API and map integration.** Preserve `/api/od-pairs`, existing inline `od_pair`, `candidates[].segments[]` and recommendation fields. Add optional `major_coordinates`, `path_metrics` and provenance fields. Done when X/Y through winner display works end to end without changing the scored geometry.
6. **Quality and deployment.** Validate several known trips, sparse coverage, same-grid conditions, night shade, detour rejection and both LLM failures. Derive LiDAR surface/shadow layers and compare sample blocks; replace heuristic metric internals behind the same dataset contract. Continue Bedrock/KB and existing hosting work without rebuilding the app.

The next implementation task is phase 1: define and validate the first-call candidate response, then connect it to the existing X/Y request. This plan rewrite does not implement those phases or change current runtime behavior.
