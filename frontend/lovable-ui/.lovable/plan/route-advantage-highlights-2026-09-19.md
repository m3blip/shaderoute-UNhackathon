# Route advantage highlights

## What will change
- Add a prominent “Route advantages” area to the selected search result.
- Derive the highlights from each route’s actual segment data, including shade coverage, water fountains, cooling locations, tree canopy, and shaded bus shelters.
- Show only benefits that exist on the selected route, with clear counts or percentages where useful.
- Animate the highlights into view in a short stagger when results load or the selected route changes.
- Keep the presentation professional with interface icons, while preserving emoji only on the map.

## Technical details
- Compute advantage summaries inside the route result UI from `segments` and `refuge_points`, without changing the backend contract.
- Use the existing semantic colors, typography, and Motion spring settings.
- Respect reduced-motion preferences and keep the current route selection behavior unchanged.
- Verify the result on a phone-sized viewport and check that switching alternatives updates the highlights correctly.
