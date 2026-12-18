# Roadmap

The initial UI milestones below are retained history. The active architecture is
the [four-seam project plan](../../AGENTS.md#where-it-goes-next) and
[two-call routing roadmap](../../docs/two-call-routing-plan.md).

- [x] Rebuild ShadeRoute to the new spec: fixed OD pairs, filter toggles, weather presets, time budget, candidate routes on a Leaflet map, emoji segment markers, happy-path summary, alternatives, caveat.
- [x] Replace the current panel tabs with Search, Favorites, and Settings navigation.
- [x] Add natural-language trip entry with voice input to Search while preserving From and To fields.
- [x] Move weather to a backend-ready automatic conditions flow and remove weather choices from the interface.
- [x] Add polished mock Favorites and editable profile Settings screens.
- [x] Remove decorative emoji outside the map and refine labels, typography, spacing, and motion.
- [x] Initial Lovable UI integrated into the shared GitHub repository (PR #6).

## Current integration work

- [ ] Consume the two-call backend response while preserving X/Y entry, filters and the existing API shapes.
- [ ] Display Agent 2's selected path, computed metrics and explanation; use the exact backend-scored geometry rather than rerouting it after selection.
- [ ] Show metric provenance and missing/estimated values without presenting mocked cooling sites or traffic proxies as measured facts.
- [ ] Maitri + Pratham: choose the SSR host (Cloudflare Workers via Lovable or nitro `aws-lambda`), set `VITE_API_BASE_URL`, and coordinate backend `CORS_ORIGINS` with Pratham.

Bedrock Agent + Knowledge Base selection/narration remains backend work owned by
Pratham, with Gemini and deterministic fallbacks. These integration tasks are
planned; the existing working UI remains in place.
