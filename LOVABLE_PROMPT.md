# ShadeRoute: UI build brief for Lovable

Copy everything below the line into Lovable as your prompt.

---

Build a mobile-first web app called **ShadeRoute**. It is a walking route
planner for New York City that picks the route exposing you to the least heat
and pollution, not just the shortest one. Think Google Maps, but cute, warm and
playful, and obsessed with keeping you in the shade.

Make it colorful, bouncy and full of personality. Emojis everywhere. Smooth
spring animations on everything that moves. It should feel like a friendly app
that genuinely cares whether you are about to melt on the sidewalk.

## Tech requirements

- React with Vite, TypeScript, Tailwind CSS.
- **react-leaflet + Leaflet** for the map with OpenStreetMap tiles. Do not use
  Mapbox or Google Maps.
- **framer-motion** for all animations.
- Mobile first, designed for a 390px wide phone screen. On desktop, render the
  whole app inside a centered phone frame (rounded corners, dark bezel, soft
  drop shadow) against a soft mint background.
- Include a PWA manifest so it can be added to a phone home screen as a
  standalone app.
- **Use mock data matching the exact API contract at the bottom of this brief.**
  Put the API base URL in a single config constant so a real backend can be
  plugged in later by changing one line. Build a `getRoute()` function that
  returns the mock response after a short artificial delay, so loading states
  are visible and real.

## Visual direction

**Colors**

| Role | Hex |
|---|---|
| Primary mint | `#2FC08A` |
| Deep mint (text on light, gradients) | `#17976A` |
| Soft mint (fills, chips) | `#DFF6EC` |
| Sun yellow (heat, highlights) | `#FFC93C` |
| Coral (hot, warnings) | `#FF7A6B` |
| Sky blue (water, cool) | `#6FC8FF` |
| Lavender (alternate routes) | `#B79CF5` |
| Ink (body text) | `#163A2E` |
| Muted text | `#6D8A80` |
| App background | `#EEF7F2` |

Use gradients generously: the header is a mint gradient, the primary button is
a mint gradient, the winner card has a soft mint-to-white gradient.

**Typography**

Rounded and friendly. Load `Fredoka` for headings and big numbers, `Nunito`
for body text, both from Google Fonts. Headings are heavy (700 to 800 weight).

**Shape and depth**

Everything is rounded. Cards `rounded-3xl`, chips and pills fully rounded,
buttons `rounded-2xl`. Soft green-tinted shadows, never harsh grey ones.
Generous padding. Nothing sharp or boxy anywhere.

## Screen layout

One single screen. Three stacked layers, top to bottom.

### 1. Header (fixed top)

- App name "ShadeRoute" with a 🌳 emoji that gently sways back and forth on a
  loop.
- Below it, a full width white pill button showing the current trip, for
  example "📍 Bryant Park → Grand Central Terminal" with a ▾ caret. Tapping it
  opens a route picker popover.

### 2. Map (fills the middle, full bleed)

- Leaflet map with OpenStreetMap tiles, no zoom control buttons, drag and
  pinch enabled.
- **Route lines.** Draw every candidate route as a polyline. The recommended
  route ("the happy path") is a thick mint green line with a white casing
  underneath it, exactly like Google Maps draws the active route. All other
  routes are thinner, dashed, semi transparent, in lavender and sky blue.
- **Animate the winning route drawing itself** from start to finish when
  results arrive, using an SVG stroke-dashoffset animation over about 900ms.
- Start pin is 📍 and destination pin is 🎯. Both drop in with a bounce when
  results load.
- **Emoji markers along each route segment.** Each segment of a route can have
  several of these, grouped into one marker. They should bob gently up and
  down on a slow loop, with a slight stagger so they are not synchronized:
  - 🌳 segment has street trees
  - 💧 water fountain
  - ❄️ cooling center
  - 🚏☂️ bus stop with a shaded shelter
  - 🚏☀️ bus stop with no shade
  - 🥵 this stretch is in direct sun (shade_fraction below 0.3)
  - Tapping a marker opens a small rounded popup with the segment name, its
    shade percentage, and its traffic level.
- **Floating pill buttons over the top of the map**, side by side:
  - Conditions picker, showing the current preset like "☀️ Sunny noon ▾"
  - Time budget picker, showing the current setting like "🚶 A little ▾"
- **Filter chip strip**, floating near the bottom of the map, just above the
  bottom sheet. A small "I CARE ABOUT" label, and below it a horizontally
  scrolling row of toggle chips (hide the scrollbar). Six chips:
  - 🌳 Shade
  - 😮‍💨 Clean air
  - ⚡ Speed
  - ❄️ Cool stops
  - 💧 Water
  - 🚏 Shaded waits

  Chips default to Shade and Clean air being on. An active chip is filled mint
  green with white text, inactive is white with dark text. Tapping a chip
  should **pop with a springy scale bounce** and immediately re-run the route
  search, so the map visibly updates as the user taps. Add a tiny confetti or
  sparkle burst when a chip is switched on.

### 3. Bottom sheet (floats over the map)

A white sheet with a rounded top, a grab handle bar, and a soft upward shadow.
It **overlays the map rather than resizing it**. Two heights: a peek state at
about 44% of screen height, and an expanded state at about 82%. It should be
draggable with framer-motion, snapping between the two states, and also
toggle when the handle is tapped.

**Before any search has run**, the sheet shows:
- Friendly copy: "Pick what you care about, then let's find you the comfiest
  way there 🌿"
- A big gradient mint button: "✨ Find my happy path"
- While loading, the button text cycles through playful lines like "Sniffing
  out shade...", "Asking the trees...", "Dodging the sun...", with a small
  walking 🚶 emoji animating across the button.

**After a search**, the sheet shows, in order:

1. **Winner card.** A soft mint gradient card with a mint border.
   - A 🏆 trophy that pops in with a spring and a sparkle burst.
   - The route name, for example "🌳 Coolest: through Bryant Park".
   - The playful summary sentence from the API response.
   - **Tradeoff pills**: small rounded outlined pills, staggered fading in one
     after another, for example "+2 min, 88% less sun, 55% cleaner air",
     "💧 Water fountain on the way", "❄️ Passes a cooling spot".
   - **Four stat tiles** in a row, each a small white rounded card:
     - total walking minutes, labeled "min 🚶"
     - minutes in direct sun, labeled "min ☀️"
     - longest unbroken sunny stretch, labeled "longest 🥵"
     - thermal stress, shown as a face emoji plus its label, where Low is 😎,
       Moderate is 🙂, High is 🥵, Extreme is 🫠
   - **The numbers in the stat tiles should count up** from zero when they
     appear.

2. **"Other ways to go"** section. One card per alternative route, sliding in
   staggered from the bottom. Each shows the route name, its total time, and a
   row of small stats: "☀️ X min sun", "😮‍💨 dose Y", and the thermal stress
   emoji plus label. Tapping an alternative card should make the map highlight
   that route instead, so the user can compare visually, with the line styles
   smoothly swapping.

3. A soft "🔄 Recalculate" button.

4. A small honest caveat in muted text: "Sun, air and comfort numbers are
   friendly estimates from a proxy model 🤓 Not measured data, and definitely
   not medical advice."

5. A tiny attribution line showing whether the recommendation came from the AI
   or the local fallback, for example "picked gemini".

### Popovers

Tapping the trip pill, the conditions pill, or the time budget pill opens a
rounded white popover card near the top of the screen, above everything
including the bottom sheet, with a dimmed scrim behind it that closes the
popover when tapped. The popover scales and fades in with a spring. Each
option is a big rounded tappable row, and the currently selected one is
filled soft mint with a mint border.

- **Trip picker**, titled "🗺️ Where to?": lists the available trips.
- **Conditions picker**, titled "🕐 What is it like out?": four options,
  "☀️ Sunny noon", "☁️ Cloudy 3pm", "🌆 Evening", "🔥 Smoky day".
- **Time budget picker**, titled "⏱️ Extra time budget": three options,
  "🏃 No detours", "🚶 A little", "🐢 Take my time".

Changing any of these immediately re-runs the search if results are already on
screen.

## What the app actually does, feature by feature

1. **Picks a trip.** The user chooses a start and destination from a list of
   available trips.
2. **Sets what they care about.** Six togglable filters, not sliders. Shade
   and clean air are about avoiding exposure. Speed favors the quickest route.
   Cool stops, water and shaded waits reward routes that pass a cooling
   center, a water fountain, or a covered bus shelter.
3. **Sets the weather context.** A conditions preset covering temperature,
   humidity, cloud cover, air quality, and whether it is a wildfire smoke day.
   Heavy cloud cover makes sun exposure matter much less. A smoke day makes
   air quality dominate the decision.
4. **Sets a time budget.** How much extra walking time they will accept versus
   the fastest possible route. Routes that blow the budget are excluded before
   anything is recommended.
5. **Gets 2 to 4 candidate routes**, each with a full exposure breakdown:
   total time, minutes in direct sun, the longest unbroken sunlit stretch, a
   relative pollution dose, and an estimated thermal stress level.
6. **Sees one route recommended as the happy path**, chosen by AI reading all
   the candidates and the user's active filters, along with a short playful
   explanation of why it won and what the tradeoff is.
7. **Sees the hyperlocal details on the map**: which stretches are baking in
   the sun, where the trees are, where to refill water, where there is a
   cooled place to duck into, and whether the bus stop on the way actually has
   shade.
8. **Compares alternatives** and can switch the map highlight between them.

## Tone of voice

Warm, funny, a little dramatic about the weather, like a friend who checks the
forecast obsessively and worries about you. Emojis are welcome in copy.

**Never use em dashes anywhere in the app copy.** Use commas, colons, or two
separate sentences instead. This applies to every string in the interface.

## Animation checklist

- Route line draws itself on when results arrive.
- Map pins drop in with a bounce.
- Emoji markers bob gently on a staggered loop.
- Filter chips spring-scale on tap, with a sparkle burst when switched on.
- Bottom sheet drags and snaps with spring physics.
- Trophy pops in with sparkles.
- Stat numbers count up from zero.
- Tradeoff pills and alternative route cards stagger in.
- Popovers scale and fade in, scrim fades.
- Every button has a satisfying press-down scale.
- Keep it smooth. Nothing should feel janky or slow.

## API contract

The app calls two endpoints. Mock both, and keep the shapes exact.

**`GET /api/od-pairs`** returns the available trips:

```json
[
  {
    "id": "bryant_park_to_grand_central",
    "label": "Bryant Park → Grand Central Terminal",
    "origin": { "name": "Bryant Park (6th Ave & 42nd St)", "lat": 40.7536, "lng": -73.9832 },
    "destination": { "name": "Grand Central Terminal", "lat": 40.7527, "lng": -73.9772 }
  },
  {
    "id": "union_square_to_washington_square",
    "label": "Union Square → Washington Square Park",
    "origin": { "name": "Union Square Park", "lat": 40.7359, "lng": -73.9911 },
    "destination": { "name": "Washington Square Park (arch)", "lat": 40.7308, "lng": -73.9973 }
  }
]
```

**`POST /api/route`** takes:

```json
{
  "od_pair_id": "bryant_park_to_grand_central",
  "departure_time": "2026-07-15T13:00:00",
  "profile": {
    "filters": ["shade", "clean_air"],
    "detour_tolerance": "some",
    "pace_mps": 1.3
  },
  "conditions": {
    "temp_f": 92,
    "humidity_pct": 60,
    "cloud_cover_pct": 5,
    "aqi_baseline": 60,
    "wildfire_smoke_day": false
  }
}
```

Valid `filters` values are `shade`, `clean_air`, `speed`, `cooling`, `water`,
`shaded_transit`. Valid `detour_tolerance` values are `none`, `some`, `lots`.

The four conditions presets map to these payloads:

- Sunny noon: time `13:00`, temp 92, humidity 60, cloud 5, aqi 60, smoke false
- Cloudy 3pm: time `15:00`, temp 80, humidity 65, cloud 85, aqi 45, smoke false
- Evening: time `19:00`, temp 78, humidity 55, cloud 20, aqi 40, smoke false
- Smoky day: time `13:00`, temp 88, humidity 50, cloud 30, aqi 160, smoke true

And it returns:

```json
{
  "od_pair": {
    "id": "bryant_park_to_grand_central",
    "label": "Bryant Park → Grand Central Terminal",
    "origin": { "name": "Bryant Park (6th Ave & 42nd St)", "lat": 40.7536, "lng": -73.9832 },
    "destination": { "name": "Grand Central Terminal", "lat": 40.7527, "lng": -73.9772 }
  },
  "sun": { "azimuth_deg": 178.6, "altitude_deg": 70.7 },
  "conditions": { "temp_f": 92, "humidity_pct": 60, "cloud_cover_pct": 5, "aqi_baseline": 60, "wildfire_smoke_day": false },
  "fastest_time_min": 6.6,
  "time_budget_min": 8.9,
  "candidates": [
    {
      "id": "p2",
      "label": "🌳 Coolest: through Bryant Park",
      "description": "Cuts through Bryant Park's tree canopy, then sticks to quieter side streets.",
      "total_time_min": 8.6,
      "total_length_m": 669.3,
      "minutes_in_sun": 0.7,
      "longest_sun_stretch_min": 0,
      "pollution_dose": 2.7,
      "trees_total": 9,
      "refuge_points": [
        { "segment_id": "p2-s1", "name": "Bryant Park south promenade", "type": "water_fountain" },
        { "segment_id": "p2-s1", "name": "Bryant Park south promenade", "type": "cooling_center" }
      ],
      "thermal_stress": { "estimated_feels_like_f": 93.2, "label": "High" },
      "segments": [
        {
          "id": "p2-s1",
          "name": "Bryant Park south promenade",
          "points": [[40.7536, -73.9832], [40.7524, -73.9823], [40.7514, -73.9812]],
          "length_m": 298.2,
          "walk_time_min": 3.82,
          "shade_fraction": 0.81,
          "sun_exposure_min": 0.73,
          "pollution_index": 0.15,
          "traffic_level": "low",
          "trees": 6,
          "water_fountain": true,
          "cooling_center": true,
          "bus_stop_shelter": false,
          "shelter_has_shade": false
        }
      ]
    }
  ],
  "recommendation": {
    "recommended_path_id": "p2",
    "summary": "Bryant Park has your back today 🌳 You will spend under a minute in real sun, and there is a fountain halfway if you start wilting.",
    "tradeoffs": ["+2 min, 88% less sun, 55% cleaner air", "💧 Water fountain on the way", "❄️ Passes a cooling spot"],
    "per_path_notes": { "p1": "Fast but you will cook", "p3": "Decent compromise" },
    "source": "gemini"
  }
}
```

Build three mock candidate routes for the Bryant Park trip, so the comparison
UI has real content to show:

- `p1` "⚡ Fastest: 42nd St direct", 6.6 min, 5.8 min in sun, longest sun
  stretch 6.6 min, pollution dose 5.97, thermal stress High, no refuge points.
  Three segments running east along 42nd St, all with `shade_fraction` around
  0.15, `traffic_level` high, one with an unshaded bus shelter.
- `p2` "🌳 Coolest: through Bryant Park", as shown above, 8.6 min, 0.7 min in
  sun, pollution dose 2.7, thermal stress High, water fountain and cooling
  center, and a shaded bus shelter.
- `p3` "⚖️ Balanced: park cut-through", 7.6 min, 5.5 min in sun, longest sun
  stretch 4.8 min, pollution dose 5.74, thermal stress High, one park segment
  with trees.

Use real NYC coordinates in that area so the routes draw sensibly on the map
between Bryant Park at `40.7536, -73.9832` and Grand Central at
`40.7527, -73.9772`.

When the filters change, the mock should return a different winner so the live
update is visible: if only `speed` is on, `p1` wins. Otherwise `p2` wins.

## Do not build

- No login, no accounts, no database.
- No freeform address search or geocoding. Trips come from the fixed list.
- No turn by turn navigation.
- No transit or subway legs.
