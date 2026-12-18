<!-- Converted from Ideas.docx with pandoc. Source of the project concept; CLAUDE.md is the working plan. -->

Walking apps find the shortest or fastest route. They don't consider what you'll be breathing or standing in along the way. In New York, that matters: the sunny side of a street can feel 20°C hotter than the shaded side, and an avenue can have far dirtier air than the street next to it. Citywide temperature and air quality numbers hide these differences, because they barely change across a single walk.

**Goal:** Given a start, a destination, a departure time, and your health sensitivities, suggest walking or walking-plus-subway routes that expose you to the least heat and pollution, without adding more than a set amount of extra time.

just now

### **End state**

**Inputs:** A, B, departure time (now or planned), profile (heat sensitivity, respiratory sensitivity, pace), and max detour tolerance (e.g. +20% time).

**Outputs:**

- 2-4 candidate routes (fastest, coolest, cleanest, balanced), each with an exposure breakdown: minutes in direct sun, longest continuous sunlit stretch, relative pollution dose vs. the fastest route, and estimated thermal stress.

- Explicit tradeoffs, e.g. "+6 min, 70% less sun, similar pollution."

- Transit options where they win, with platform waits and station type counted as exposure.

- Refuge points on the route (parks, cooled interiors, water) where data exists.

- A "leave later/earlier" suggestion when a different departure time cuts exposure sharply.

**Behavior:**

- **Regime-aware:** Overcast or night collapses the shade weight. Wildfire smoke or an ozone action day switches to indoor/transit preference and drops fine-grained street pollution weighting.

- **Honest uncertainty:** Pollution and platform values are labeled as estimates, and the app makes no medical claims.

### **Datasets**

||
||
||
||
||
||
||
||
||
||
||
||
||
||
||

### **Approach**

**Architecture:** an offline precompute plus a thin online router. Compute per-edge attributes once and key them by time bin, so query-time routing is just weighted graph search.

1.  **MVP (walking only, one dense area such as Midtown/Lower Manhattan).** Build the sidewalk graph. Cast shadows from footprints+heights at hourly bins for representative dates, sample them along each sidewalk edge, and add a traffic-distance pollution proxy. Fixed weights, static cloud gate.

2.  **Real shade model.** Move to the DSM (1-2 m). Separate building from tree transmissivity. Add surface type and, optionally, SOLWEIG-style radiant load.

3.  **Routing engine.** Time-dependent Dijkstra/A\* with the cost t × \[w_h·heat + w_p·pollution×ventilation + w_c·comfort\] + node penalties. Carry continuous sun-stretch length in the path state so long unbroken sun is penalized more than the same total split by shade. Enforce the time budget by sweeping weights to generate candidates and filtering to time ≤ (1+α) × fastest.

4.  **Live layer.** Weather-driven UTCI, cloud gating, and an AirNow-driven regime switch.

5.  **Multimodal.** Generate k candidate itineraries with OpenTripPlanner or r5py on MTA GTFS, then re-score each with your exposure model and platform heat/PM multipliers. Only write a custom multimodal router if the best-exposure route never appears among the candidates.

6.  **Personalization.** Weight presets by profile, with ventilation rate scaling by pace.

### **Validation**

- **Shade:** Compare against ShadeMap and against your own ground-truth walks (photograph or log sun/shade along a route at known times).

- **Heat:** Aggregate per-edge exposure to NTAs and check correlation with NTA surface temperature.

- **Pollution:** Check that the proxy ranks NYCCAS cells and monitor sites correctly. Optionally carry a portable PM2.5 sensor on test walks.

### **Risks and open questions**

- **Pollution proxy is the weakest link.** It captures the avenue vs. side-street contrast but not much else.

- **Health-optimal weights aren't established.** Treat them as tunable parameters and don't claim health outcomes.

- **Platform PM and heat multipliers come from the literature**, not live data.

- **Data staleness:** the DSM and footprints miss recent construction, and tree data has a leaf-on/leaf-off gap.

- **Diffuse and reflected radiation:** Shade only removes direct beam, so hot facades and pavement still load you. Handle this via surface albedo and, if you go further, SOLWEIG.

I can turn this into a doc if you want something to iterate on.

Give a title to this project

**Best pick: ShadeRoute**

Short, and it names the dominant signal. The tradeoff is that it undersells the air-quality and transit side.

Alternatives, depending on the emphasis:

- **CoolWalk NYC**: reads well for the heat-first framing.

- **ExposureMap** / **Least-Exposure Routing**: descriptive and accurate to the "minimize personal exposure" goal, less catchy.

- **Canyon**: a nod to street canyons, which drive both the shade and the pollution retention. It's a good codename, though it says nothing to a newcomer.

- **Breathe & Shade**: covers both objectives, but a bit soft.
