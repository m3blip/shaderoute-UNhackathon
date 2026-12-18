# ShadeRoute frontend completion plan

## Goal
Turn the current prototype into the complete map-first Cornell Tech → Times Square demo: playful, polished, fully interactive, and isolated from the future routing and environmental backend.

## Build
- Keep one canonical demo dataset under `src/data/demo/`, expanding it to the complete route, weather, place, transit, cold, and snow fields requested. Remove every emoji from data and interface copy.
- Strengthen the API-shaped service boundary with typed request objects for origin, destination, departure time, and preferences. Add the missing places service and expose one swappable service set; screens and visual components will receive typed results only.
- Add Framer Motion and create the staged 1–2 second route-analysis sequence, staggered route cards, route drawing, selected-route focus, sliding details, animated exposure meters, and subtle environmental transitions with reduced-motion support.
- Upgrade the mock map into a pan-and-zoom surface with cursor-anchored wheel zoom, drag pan, zoom controls, route selection, origin/destination labels, and separately toggled Sun, Heat, Air, Shade, Water, and Transit layers.
- Split map places into reusable marker components for trees, water, subway, bus, bodegas, parks, and cooling refuge. Add restrained tree sway, water ripples, transit movement, heat shimmer, and contextual popovers.
- Refine the floating search panel with editable-looking origin/destination fields, departure “Now,” climate preferences, and a functional maximum-extra-time slider passed into the route request.
- Refine route cards and route details so each route clearly communicates time, exposure, explanation, nearby places, and a segment timeline without becoming a dashboard.
- Make “Should I walk?” prominent and collapsible, with Walk / Bus / Subway comparison and route-aware copy based only on service-provided demo values.

## Interaction flow
1. Open directly on the NYC map with Cornell Tech and Times Square filled in.
2. Select preferences and press **Find my route**.
3. Watch the staged street analysis, then four routes draw and their cards arrive in sequence.
4. Select any route to focus its line and update exposure, timeline, nearby places, and travel advice.
5. Toggle environmental layers, pan/zoom the map, and open place markers.

## Technical details
- Keep `MapView`, route cards, details, layers, timeline, and travel comparison unaware of demo files and route-computation logic.
- Preserve the existing TanStack Start/Vite structure and shadcn controls.
- Add explicit backend integration comments for future `/api/routes`, `/api/environment`, `/api/weather`, `/api/transit`, and `/api/places` calls and the OpenRouteService Hosted route/scoring replacement.
- Verify the full flow in the live preview at desktop and mobile sizes, including map gestures, loading sequence, route selection, layer controls, marker popovers, and panel fit.

## Out of scope
- Authentication, database, backend endpoints, OpenRouteService calls, live weather/transit/place feeds, and real environmental calculations.
