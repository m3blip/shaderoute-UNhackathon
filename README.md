# 🌳 ShadeRoute
Finds the shadiest, coolest walking route in Manhattan. Top 6 finalist at the UN x Health in Climate AI Hackathon.
Walking routes that dodge the sun and the smog, not just the distance.

Walking apps optimize for time. They do not care that the sunny side of a NYC
street can feel 20°C hotter than the shaded side, or that an avenue can have
much dirtier air than the side street one block over. ShadeRoute picks the
route that exposes you to the least heat and pollution, within a time budget
you set, and explains the tradeoff in plain language ("+2 min, 88% less sun,
55% cleaner air").

Built as a hackathon project. The current skeleton uses hand-authored route data
rather than a real GIS pipeline; the evolution plan lives in the project brain.

**Start here:** [`CLAUDE.md`](CLAUDE.md) (Claude Code) or [`AGENTS.md`](AGENTS.md) (Codex).
Same content, kept byte-identical by `scripts/sync_agent_docs.sh`. Architecture,
team ownership, API contract, and the plan are all in there. AWS console runbook:
[`docs/aws-clickops.md`](docs/aws-clickops.md).

## Active roadmap

The [two-call routing plan](docs/two-call-routing-plan.md) is the current direction:
X/Y input → LLM 1 proposes paths and major coordinates → resolve walking geometry
and compute each path's dataset → LLM 2 selects using that dataset and user filters
→ display the chosen path on the map. Existing data and working components are
retained. This flow is planned; the capabilities below describe the current app. The
[four-seam table](AGENTS.md#where-it-goes-next) keeps candidate generation, path
metrics, narration/selection and hosting explicit. Bedrock Agent + KB on OpenSearch
Serverless and the Lambda/SSR hosting targets remain in scope, with Gemini and
local scoring as fallbacks.

## What it does

- Pick a route, tap the filters you care about (🌳 shade, 😮‍💨 clean air, ⚡ speed,
  ❄️ cool stops, 💧 water, 🚏 shaded waits), and set your extra time budget.
- The backend computes real sun position for the departure time, derives a
  shade fraction per street segment, scores traffic pollution exposure, and
  filters out routes that blow the time budget.
- Gemini reads every surviving candidate and picks the winner, with a playful
  summary and tradeoff bullets. If there is no API key, a deterministic
  fallback scorer takes over so the demo never breaks.
- The mobile UI shows all candidates on a real map, highlights the happy path,
  and drops emoji markers for trees, water fountains, cooling centers, bus
  shelters and sun-blasted stretches.

## Running it

**Backend**
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your GEMINI_API_KEY here
uvicorn app.main:app --reload --port 8000
```

**Frontend** (start the backend first, the UI calls it on load)
```bash
cd frontend/lovable-ui
npm install
npm run dev
```

Open http://localhost:8080. It is built mobile first, so use your browser's
device toolbar at iPhone size, or open it on your phone. On a wide screen it
renders inside a phone frame. It also ships a PWA manifest, so "Add to Home
Screen" on a phone gives you a real app icon and a standalone window.

The UI reaches the backend through a Vite proxy on `/api`, so there is no CORS
setup in dev. To run the UI with no backend at all, `VITE_USE_MOCK=true npm run dev`.

Without `GEMINI_API_KEY` everything still works, the route is just scored by a
local fallback instead of the model. The app tells you which one it used.

## Project layout

```
backend/app/
  main.py        FastAPI endpoints
  models.py      request models, filter keys, detour tolerance
  exposure.py    shade rule, pollution proxy, per-route aggregates
  solar.py       sun azimuth and altitude via astral
  llm.py         Gemini call, prompt, deterministic fallback
  synth.py       invented paths for trips outside routes.json
  data/routes.json   the hand-authored demo routes
frontend/lovable-ui/
  src/lib/shadeApi.ts        the only network code
  src/types/shaderoute.ts    TypeScript mirror of the API contract
  src/components/shade/      map, route panel, planner, place search
```

## Honest limits

- Shade and pollution come from hand-authored per-segment attributes, not from
  building footprints, LiDAR or measured air quality.
- Two demo origin and destination pairs only. There is no routing over
  arbitrary coordinates yet.
- Walking only, no transit legs.
- Comfort and pollution numbers are labeled estimates from a proxy model. Not
  measured data, and not medical advice.
