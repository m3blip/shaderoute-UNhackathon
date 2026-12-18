# ShadeRoute: short Lovable brief

Copy everything below the line into Lovable.

---

Build **ShadeRoute**, a mobile web app that finds the coolest, cleanest way to
walk somewhere in New York City.

The insight: walking apps optimize for time and ignore what you are actually
standing in. The sunny side of a NYC street can feel 20°C hotter than the
shaded side, and an avenue can have far dirtier air than the side street one
block over. ShadeRoute picks the route that keeps you out of the sun and away
from traffic fumes, within a time budget you set, and tells you the tradeoff
in plain language like "+2 min, 88% less sun".

## Make it beautiful

This should look like a premium consumer phone app, not a dashboard. Go all in
on craft: bold rounded typography, rich color, depth, glow, generous spacing,
delightful motion everywhere. Springy, tactile, alive. Every tap should feel
satisfying. Emojis used as real visual language, not decoration.

The mood is warm and sunlit but protective. Greens, sunlight yellows, soft
corals, cool blues. Surprise me with the execution. Design the layout, the
navigation and the transitions yourself, you have full creative freedom on
structure as long as every feature below is reachable and obvious.

Voice: a friend who checks the forecast obsessively and worries about you.
Funny, warm, a little dramatic about the weather. **Never use em dashes in any
app copy.** Use commas, colons or separate sentences.

## Tech

React, Vite, TypeScript, Tailwind, framer-motion. Map must be **react-leaflet
with OpenStreetMap tiles**, not Mapbox or Google. Mobile first for a 390px
phone, and on desktop show the app inside a phone frame. Include a PWA
manifest.

There is no backend yet, so build against mock data that matches the contract
below exactly, behind a single `getRoute()` function and one configurable API
base URL constant, so a real API can be swapped in later.

## Features

1. **Pick a trip** from a short fixed list of NYC origin and destination pairs.
   No address search, no geocoding.
2. **Pick what you care about**, as togglable filters rather than sliders:
   🌳 Shade, 😮‍💨 Clean air, ⚡ Speed, ❄️ Cool stops, 💧 Water, 🚏 Shaded waits.
   Shade and Clean air are on by default. Toggling one instantly re-runs the
   search and visibly changes the result.
3. **Pick the weather**, from four presets: ☀️ Sunny noon, ☁️ Cloudy 3pm,
   🌆 Evening, 🔥 Smoky day. Cloud cover makes sun exposure matter less, a
   smoke day makes air quality dominate.
4. **Pick a time budget**: 🏃 No detours, 🚶 A little, 🐢 Take my time. Routes
   that exceed it are excluded.
5. **See 2 to 4 candidate routes on the map**, with one crowned the "happy
   path", drawn prominently while the others stay visible for comparison. Let
   the user switch which route is highlighted.
6. **See the hyperlocal stuff on the route** as emoji markers: 🌳 trees,
   💧 water fountain, ❄️ cooling center, 🚏☂️ shaded bus stop, 🚏☀️ unshaded bus
   stop, 🥵 a stretch baking in direct sun. Tapping one reveals that segment's
   name, shade percentage and traffic level.
7. **See why it won**: a playful one or two sentence summary, tradeoff pills,
   and four key numbers. Total walking minutes, minutes in direct sun, the
   longest unbroken sunny stretch, and a thermal stress rating shown as a face
   (Low 😎, Moderate 🙂, High 🥵, Extreme 🫠).
8. **Compare the alternatives** with their own time, sun minutes and pollution
   dose.
9. **An honest caveat somewhere quiet**: these are friendly estimates from a
   proxy model, not measured data, and not medical advice.

## Data contract

`GET /api/od-pairs` returns trips:

```json
[{ "id": "bryant_park_to_grand_central",
   "label": "Bryant Park → Grand Central Terminal",
   "origin": { "name": "Bryant Park", "lat": 40.7536, "lng": -73.9832 },
   "destination": { "name": "Grand Central Terminal", "lat": 40.7527, "lng": -73.9772 } }]
```

`POST /api/route` sends `{ od_pair_id, departure_time, profile: { filters[], detour_tolerance, pace_mps }, conditions: { temp_f, humidity_pct, cloud_cover_pct, aqi_baseline, wildfire_smoke_day } }`
where `filters` are the six keys `shade | clean_air | speed | cooling | water | shaded_transit`
and `detour_tolerance` is `none | some | lots`.

It returns `{ od_pair, sun: { azimuth_deg, altitude_deg }, conditions, fastest_time_min, time_budget_min, candidates[], recommendation }`.

Each candidate:

```json
{ "id": "p2", "label": "🌳 Coolest: through Bryant Park",
  "description": "Cuts through Bryant Park's tree canopy, then quieter side streets.",
  "total_time_min": 8.6, "total_length_m": 669.3,
  "minutes_in_sun": 0.7, "longest_sun_stretch_min": 0,
  "pollution_dose": 2.7, "trees_total": 9,
  "refuge_points": [{ "segment_id": "p2-s1", "name": "Bryant Park south promenade", "type": "water_fountain" }],
  "thermal_stress": { "estimated_feels_like_f": 93.2, "label": "High" },
  "segments": [{ "id": "p2-s1", "name": "Bryant Park south promenade",
    "points": [[40.7536, -73.9832], [40.7524, -73.9823], [40.7514, -73.9812]],
    "length_m": 298.2, "walk_time_min": 3.82,
    "shade_fraction": 0.81, "sun_exposure_min": 0.73,
    "pollution_index": 0.15, "traffic_level": "low",
    "trees": 6, "water_fountain": true, "cooling_center": true,
    "bus_stop_shelter": false, "shelter_has_shade": false }] }
```

`recommendation` is `{ recommended_path_id, summary, tradeoffs[], per_path_notes{}, source }`.
`shade_fraction` runs 0 for full sun to 1 for fully shaded. Show the 🥵 marker
below 0.3.

Mock three routes between Bryant Park and Grand Central, using real
coordinates in that area so they draw sensibly:

| id | label | time | sun | longest sun | pollution | notes |
|---|---|---|---|---|---|---|
| p1 | ⚡ Fastest: 42nd St direct | 6.6 | 5.8 | 6.6 | 5.97 | high traffic, unshaded bus stop, no refuges |
| p2 | 🌳 Coolest: through Bryant Park | 8.6 | 0.7 | 0 | 2.7 | water fountain, cooling center, shaded bus stop |
| p3 | ⚖️ Balanced: park cut-through | 7.6 | 5.5 | 4.8 | 5.74 | one shaded park segment |

Make the mock return `p1` as the winner when only ⚡ Speed is active, and `p2`
otherwise, so toggling filters visibly changes the outcome.

## Do not build

Login, accounts, a database, address search, turn by turn navigation, or
transit legs.
