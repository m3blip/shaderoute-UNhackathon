/**
 * MOCK BACKEND
 * -------------------------------------------------------------------------
 * A tiny proxy model that mimics POST /api/route. Every number here is
 * invented. Replace by pointing API_BASE_URL at a real service; the response
 * shape is identical, so no UI changes are needed.
 */
import type {
  Candidate,
  Conditions,
  DetourTolerance,
  FilterKey,
  OdPair,
  RefugePoint,
  RouteRequest,
  RouteResponse,
  Segment,
  ThermalLabel,
  TrafficLevel,
} from "@/types/shaderoute";

export const OD_PAIRS: OdPair[] = [
  {
    id: "bryant_park_to_grand_central",
    label: "Bryant Park to Grand Central Terminal",
    origin: { name: "Bryant Park", lat: 40.7536, lng: -73.9832 },
    destination: { name: "Grand Central Terminal", lat: 40.7527, lng: -73.9772 },
  },
  {
    id: "union_square_to_washington_square",
    label: "Union Square to Washington Square Park",
    origin: { name: "Union Square", lat: 40.7359, lng: -73.9906 },
    destination: { name: "Washington Square Park", lat: 40.7308, lng: -73.9973 },
  },
  {
    id: "columbus_circle_to_the_met",
    label: "Columbus Circle to The Met",
    origin: { name: "Columbus Circle", lat: 40.7681, lng: -73.9819 },
    destination: { name: "The Met", lat: 40.7794, lng: -73.9632 },
  },
];

type BaseSegment = Omit<Segment, "sun_exposure_min">;

interface BaseCandidate {
  id: string;
  label: string;
  description: string;
  segments: BaseSegment[];
}

const seg = (
  id: string,
  name: string,
  points: [number, number][],
  walk_time_min: number,
  shade_fraction: number,
  pollution_index: number,
  traffic_level: TrafficLevel,
  extras: Partial<BaseSegment> = {},
): BaseSegment => ({
  id,
  name,
  points,
  length_m: Math.round(walk_time_min * 60 * 1.33 * 10) / 10,
  walk_time_min,
  shade_fraction,
  pollution_index,
  traffic_level,
  trees: 0,
  water_fountain: false,
  cooling_center: false,
  bus_stop_shelter: false,
  shelter_has_shade: false,
  ...extras,
});

/** Three hand drawn candidates between Bryant Park and Grand Central. */
const BRYANT_CANDIDATES: BaseCandidate[] = [
  {
    id: "p1",
    label: "Fastest via 42nd Street",
    description: "The most direct option, with high traffic and limited shade.",
    segments: [
      seg("p1-s1", "Sixth Avenue crossing", [[40.7536, -73.9832], [40.7531, -73.9838], [40.7527, -73.9836]], 0.9, 0.25, 0.5, "medium"),
      seg("p1-s2", "East 42nd Street at Fifth Avenue", [[40.7527, -73.9836], [40.7526, -73.9818], [40.7525, -73.9806]], 2.6, 0.08, 1.0, "high", { bus_stop_shelter: true, shelter_has_shade: false }),
      seg("p1-s3", "East 42nd Street at Madison", [[40.7525, -73.9806], [40.7524, -73.9793], [40.7524, -73.9783]], 1.9, 0.1, 0.95, "high", { trees: 2 }),
      seg("p1-s4", "Pershing Square approach", [[40.7524, -73.9783], [40.7526, -73.9776], [40.7527, -73.9772]], 1.2, 0.15, 0.9, "high"),
    ],
  },
  {
    id: "p2",
    label: "Coolest via Bryant Park",
    description: "More tree cover, calmer streets, and access to cooling resources.",
    segments: [
      seg("p2-s1", "Bryant Park south promenade", [[40.7536, -73.9832], [40.754, -73.9823], [40.7541, -73.9812]], 3.82, 0.83, 0.28, "low", { trees: 6, water_fountain: true, cooling_center: true }),
      seg("p2-s2", "Library plaza colonnade", [[40.7541, -73.9812], [40.7542, -73.9802], [40.7544, -73.9793]], 2.1, 0.99, 0.35, "low", { trees: 2, cooling_center: true }),
      seg("p2-s3", "East 43rd Street shade line", [[40.7544, -73.9793], [40.754, -73.9783], [40.7536, -73.9776]], 1.5, 0.98, 0.4, "low", { trees: 1, bus_stop_shelter: true, shelter_has_shade: true }),
      seg("p2-s4", "Vanderbilt Avenue arcade", [[40.7536, -73.9776], [40.7531, -73.9773], [40.7527, -73.9772]], 1.18, 1.0, 0.3, "low"),
    ],
  },
  {
    id: "p3",
    label: "Balanced park route",
    description: "A shaded park section with a relatively direct finish.",
    segments: [
      seg("p3-s1", "Bryant Park east lawn path", [[40.7536, -73.9832], [40.7538, -73.9826], [40.7537, -73.9819]], 0.9, 0.1, 0.55, "low", { trees: 1 }),
      seg("p3-s2", "Bryant Park plane tree allée", [[40.7537, -73.9819], [40.7536, -73.9811], [40.7534, -73.9804]], 1.4, 0.8, 0.2, "low", { trees: 4, water_fountain: true }),
      seg("p3-s3", "East 41st Street at Madison", [[40.7534, -73.9804], [40.753, -73.9793], [40.7527, -73.9784]], 2.6, 0.08, 0.95, "high", { bus_stop_shelter: true, shelter_has_shade: false }),
      seg("p3-s4", "East 42nd Street home stretch", [[40.7527, -73.9784], [40.7526, -73.9778], [40.7527, -73.9772]], 2.7, 0.25, 0.9, "medium"),
    ],
  },
];

/** Generic fallback shape for the other trips: same three flavours, scaled. */
function derivedCandidates(pair: OdPair): BaseCandidate[] {
  const { origin, destination } = pair;
  const mid = (t: number, offLat: number, offLng: number): [number, number] => [
    Number((origin.lat + (destination.lat - origin.lat) * t + offLat).toFixed(5)),
    Number((origin.lng + (destination.lng - origin.lng) * t + offLng).toFixed(5)),
  ];
  const line = (offLat: number, offLng: number, from: number, to: number): [number, number][] => [
    mid(from, offLat * from, offLng * from),
    mid((from + to) / 2, offLat, offLng),
    mid(to, offLat * (1 - to), offLng * (1 - to)),
  ];
  return BRYANT_CANDIDATES.map((candidate, index) => {
    const bend = index === 0 ? 0 : index === 1 ? 0.0022 : 0.0011;
    return {
      ...candidate,
      segments: candidate.segments.map((s, i) => ({
        ...s,
        points: line(bend, bend * 0.6, i / 4, (i + 1) / 4),
      })),
    };
  });
}

export const WEATHER_PRESETS = [
  { id: "sunny_noon", emoji: "☀️", label: "Sunny noon", departure_time: "12:15", sun: { azimuth_deg: 181, altitude_deg: 68 }, conditions: { temp_f: 88, humidity_pct: 55, cloud_cover_pct: 5, aqi_baseline: 42, wildfire_smoke_day: false } },
  { id: "cloudy_3pm", emoji: "⛅", label: "Cloudy 3pm", departure_time: "15:00", sun: { azimuth_deg: 236, altitude_deg: 45 }, conditions: { temp_f: 79, humidity_pct: 66, cloud_cover_pct: 80, aqi_baseline: 38, wildfire_smoke_day: false } },
  { id: "evening", emoji: "🌇", label: "Evening", departure_time: "19:30", sun: { azimuth_deg: 288, altitude_deg: 11 }, conditions: { temp_f: 74, humidity_pct: 60, cloud_cover_pct: 25, aqi_baseline: 35, wildfire_smoke_day: false } },
  { id: "smoky_day", emoji: "🌫️", label: "Smoky day", departure_time: "13:45", sun: { azimuth_deg: 205, altitude_deg: 56 }, conditions: { temp_f: 84, humidity_pct: 48, cloud_cover_pct: 40, aqi_baseline: 158, wildfire_smoke_day: true } },
] as const;

export type WeatherPresetId = (typeof WEATHER_PRESETS)[number]["id"];

export const BUDGETS: { id: DetourTolerance; label: string; blurb: string; multiplier: number }[] = [
  { id: "none", label: "No detours", blurb: "I am already late", multiplier: 1.1 },
  { id: "some", label: "A little", blurb: "A couple of minutes", multiplier: 1.35 },
  { id: "lots", label: "Take my time", blurb: "Keep me comfortable", multiplier: 1.7 },
];

const round = (value: number, places = 1) => Number(value.toFixed(places));

function sunFactor(conditions: Conditions, altitude_deg: number) {
  const cloud = 1 - (conditions.cloud_cover_pct / 100) * 0.85;
  const height = Math.min(1.05, Math.max(0.12, altitude_deg / 66));
  return cloud * height;
}

function pollutionScale(conditions: Conditions) {
  const base = Math.pow(conditions.aqi_baseline / 42, 0.6);
  return base * (conditions.wildfire_smoke_day ? 1.6 : 1);
}

function stressLabel(feels: number): ThermalLabel {
  if (feels < 82) return "Low";
  if (feels < 92) return "Moderate";
  if (feels < 102) return "High";
  return "Extreme";
}

function buildCandidate(base: BaseCandidate, conditions: Conditions, altitude_deg: number): Candidate {
  const sf = sunFactor(conditions, altitude_deg);
  const ps = pollutionScale(conditions);

  const segments: Segment[] = base.segments.map((s) => ({
    ...s,
    sun_exposure_min: round(s.walk_time_min * (1 - s.shade_fraction) * sf, 2),
  }));

  const total_time_min = round(segments.reduce((sum, s) => sum + s.walk_time_min, 0));
  const total_length_m = round(segments.reduce((sum, s) => sum + s.length_m, 0));
  const minutes_in_sun = round(segments.reduce((sum, s) => sum + s.sun_exposure_min, 0));
  const pollution_dose = round(segments.reduce((sum, s) => sum + s.walk_time_min * s.pollution_index, 0) * ps, 2);
  const trees_total = segments.reduce((sum, s) => sum + s.trees, 0);

  let run = 0;
  let longest = 0;
  for (const s of segments) {
    if (s.shade_fraction < 0.3 && sf > 0.25) {
      run += s.walk_time_min;
      longest = Math.max(longest, run);
    } else run = 0;
  }

  const refuge_points: RefugePoint[] = [];
  for (const s of segments) {
    if (s.water_fountain) refuge_points.push({ segment_id: s.id, name: s.name, type: "water_fountain" });
    if (s.cooling_center) refuge_points.push({ segment_id: s.id, name: s.name, type: "cooling_center" });
    if (s.bus_stop_shelter && s.shelter_has_shade) refuge_points.push({ segment_id: s.id, name: s.name, type: "shaded_transit" });
    if (s.trees >= 4) refuge_points.push({ segment_id: s.id, name: s.name, type: "tree_canopy" });
  }

  const sunShare = total_time_min ? minutes_in_sun / total_time_min : 0;
  const feels = conditions.temp_f + (conditions.humidity_pct - 50) * 0.2 + 4 + 12 * sunShare * sf;

  return {
    id: base.id,
    label: base.label,
    description: base.description,
    total_time_min,
    total_length_m,
    minutes_in_sun,
    longest_sun_stretch_min: round(longest),
    pollution_dose,
    trees_total,
    refuge_points,
    thermal_stress: { estimated_feels_like_f: round(feels), label: stressLabel(feels) },
    segments,
  };
}

function scoreCandidate(c: Candidate, filters: FilterKey[], conditions: Conditions, fastest: number) {
  const has = (key: FilterKey) => filters.includes(key);
  const cloudWeight = 1 - conditions.cloud_cover_pct / 130;
  const smokeWeight = conditions.wildfire_smoke_day ? 2.6 : 1;
  let score = 0;
  if (has("shade")) score += c.minutes_in_sun * 1.6 * cloudWeight + c.longest_sun_stretch_min * 0.5 * cloudWeight;
  if (has("clean_air")) score += c.pollution_dose * 1.5 * smokeWeight;
  if (has("speed")) score += (c.total_time_min - fastest) * 3.2;
  if (has("cooling")) score -= c.refuge_points.filter((r) => r.type === "cooling_center").length * 3;
  if (has("water")) score -= c.refuge_points.filter((r) => r.type === "water_fountain").length * 3;
  if (has("shaded_transit")) score -= c.refuge_points.filter((r) => r.type === "shaded_transit").length * 3;
  score += (c.total_time_min - fastest) * 0.4;
  return score;
}

const FILTER_WORD: Record<FilterKey, string> = {
  shade: "shade",
  clean_air: "clean air",
  speed: "speed",
  cooling: "cool stops",
  water: "water",
  shaded_transit: "shaded waits",
};

function writeSummary(winner: Candidate, fastest: Candidate, filters: FilterKey[], conditions: Conditions) {
  const extra = round(winner.total_time_min - fastest.total_time_min);
  const sunCut = fastest.minutes_in_sun > 0 ? Math.round((1 - winner.minutes_in_sun / fastest.minutes_in_sun) * 100) : 0;
  if (winner.id === fastest.id) {
    return `This is the quickest available route, with about ${Math.round(fastest.minutes_in_sun)} minutes in direct sun.`;
  }
  if (conditions.wildfire_smoke_day) {
    return `Air quality is poor today. This quieter route adds ${extra > 0 ? `${extra} minutes` : "no extra time"} and reduces traffic exposure.`;
  }
  if (conditions.cloud_cover_pct >= 70) {
    return `Cloud cover reduces sun exposure, so this route prioritizes calmer streets and cleaner air with ${extra > 0 ? `${extra} extra minutes` : "no extra time"}.`;
  }
  return `This route adds ${extra > 0 ? `${extra} minutes` : "no extra time"}, with ${sunCut}% less sun and water access along the way.`;
}

function writeTradeoffs(winner: Candidate, fastest: Candidate) {
  const extra = round(winner.total_time_min - fastest.total_time_min);
  const sunCut = fastest.minutes_in_sun > 0 ? Math.round((1 - winner.minutes_in_sun / fastest.minutes_in_sun) * 100) : 0;
  const airCut = fastest.pollution_dose > 0 ? Math.round((1 - winner.pollution_dose / fastest.pollution_dose) * 100) : 0;
  const pills: string[] = [];
  pills.push(extra > 0 ? `+${extra} min` : "No time lost");
  if (sunCut > 0) pills.push(`${sunCut}% less sun`);
  if (airCut > 0) pills.push(`${airCut}% cleaner air`);
  if (winner.trees_total > 0) pills.push(`${winner.trees_total} trees overhead`);
  if (winner.refuge_points.some((r) => r.type === "water_fountain")) pills.push("Water on route");
  if (winner.refuge_points.some((r) => r.type === "cooling_center")) pills.push("Cooling center nearby");
  if (winner.longest_sun_stretch_min === 0) pills.push("No baking stretch");
  return pills.slice(0, 5);
}

function writeNote(c: Candidate, fastest: Candidate, conditions: Conditions) {
  if (c.longest_sun_stretch_min >= 4) {
    return `${round(c.longest_sun_stretch_min)} continuous minutes in direct sun.`;
  }
  if (c.pollution_dose >= fastest.pollution_dose * 0.9 && conditions.wildfire_smoke_day) {
    return "This route stays close to traffic during poor air quality conditions.";
  }
  if (c.minutes_in_sun < 1.5) {
    return "Nearly continuous shade makes this the most comfortable option.";
  }
  return "A fair compromise: one exposed block, then you are back under cover.";
}

export function computeRoute(request: RouteRequest): RouteResponse {
  const pair = request.od_pair ?? OD_PAIRS.find((p) => p.id === request.od_pair_id) ?? OD_PAIRS[0]!;
  const preset = WEATHER_PRESETS.find((w) => w.departure_time === request.departure_time) ?? WEATHER_PRESETS[0];
  const bases = pair.id === OD_PAIRS[0]!.id ? BRYANT_CANDIDATES : derivedCandidates(pair);

  const all = bases.map((base) => buildCandidate(base, request.conditions, preset.sun.altitude_deg));
  const fastestCandidate = all.reduce((best, c) => (c.total_time_min < best.total_time_min ? c : best), all[0]!);
  const fastest_time_min = fastestCandidate.total_time_min;

  const multiplier = BUDGETS.find((b) => b.id === request.profile.detour_tolerance)?.multiplier ?? 1.25;
  const time_budget_min = round(fastest_time_min * multiplier);

  const withinBudget = all.filter((c) => c.total_time_min <= time_budget_min + 0.05);
  const candidates: Candidate[] = (withinBudget.length ? withinBudget : [fastestCandidate]).sort(
    (a, b) => a.total_time_min - b.total_time_min,
  );

  const filters = request.profile.filters;
  const speedOnly = filters.length === 1 && filters[0] === "speed";
  const preferred = candidates.find((c) => c.id === "p2");
  let winner: Candidate;
  if (speedOnly || filters.length === 0) winner = fastestCandidate;
  else if (preferred) winner = preferred;
  else
    winner = [...candidates].sort(
      (a, b) =>
        scoreCandidate(a, filters, request.conditions, fastest_time_min) -
        scoreCandidate(b, filters, request.conditions, fastest_time_min),
    )[0]!;

  const per_path_notes: Record<string, string> = {};
  for (const c of candidates) per_path_notes[c.id] = writeNote(c, fastestCandidate, request.conditions);

  return {
    od_pair: pair,
    sun: preset.sun,
    conditions: request.conditions,
    fastest_time_min,
    time_budget_min,
    candidates,
    recommendation: {
      recommended_path_id: winner.id,
      summary: writeSummary(winner, fastestCandidate, filters, request.conditions),
      tradeoffs: writeTradeoffs(winner, fastestCandidate),
      per_path_notes,
      source: `mock proxy model, weighting ${filters.map((f) => FILTER_WORD[f]).join(", ") || "nothing in particular"}`,
    },
  };
}
