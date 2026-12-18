"""Route recommendation via Gemini: the model gets every candidate path's
full exposure breakdown plus the filters the walker toggled on, and decides
which path wins and why. If the API key is missing or the call fails, we fall
back to a deterministic weighted score so the demo still works end to end.
"""

from __future__ import annotations

import json
import os

import requests

from . import grid

def _url() -> str:
    """Resolved per call, not at import. main.py loads .env after importing this
    module, so anything read at import time misses the configured model."""
    model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
    return f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def _keys() -> list[str]:
    """Keys are read per call so a rotated .env takes effect on reload. Several
    may be listed; a quota error on one just moves to the next."""
    raw = os.environ.get("GEMINI_API_KEYS") or os.environ.get("GEMINI_API_KEY", "")
    return [k.strip() for k in raw.split(",") if k.strip()]


GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")


def _post(prompt: str, temperature: float, timeout: int) -> dict:
    """One Gemini call, trying each key in turn. Raises if none succeed."""
    keys = _keys()
    if not keys:
        raise RuntimeError("no Gemini key set")
    last: Exception | None = None
    for key in keys:
        try:
            resp = requests.post(
                _url(),
                params={"key": key},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": temperature,
                        "responseMimeType": "application/json",
                    },
                },
                timeout=timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            return json.loads(data["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as exc:  # noqa: BLE001 try the next key
            last = exc
    raise RuntimeError(f"all {len(keys)} Gemini keys failed, last: {last}")

FILTER_LABELS = {
    "shade": "🌳 Shade: wants to stay out of direct sun",
    "clean_air": "😮‍💨 Clean air: wants to avoid heavy-traffic streets",
    "speed": "⚡ Speed: wants to get there fast",
    "cooling": "❄️ Cool stops: wants to pass cooling centers",
    "water": "💧 Water: wants water fountains along the way",
    "shaded_transit": "🚏 Shaded waits: wants covered transit stops",
}

BASE_WEIGHTS = {"time": 1.0, "heat": 0.5, "pollution": 0.5, "cooling": 0.0, "water": 0.0, "shelter": 0.0}

FILTER_EFFECTS = {
    "shade": {"heat": 2.5},
    "clean_air": {"pollution": 2.5},
    "speed": {"time": 2.0},
    "cooling": {"cooling": 3.0},
    "water": {"water": 2.0},
    "shaded_transit": {"shelter": 2.0},
}


def weights_for(filters: list[str], conditions: dict) -> dict[str, float]:
    weights = dict(BASE_WEIGHTS)
    for key in filters:
        for field, bump in FILTER_EFFECTS.get(key, {}).items():
            weights[field] += bump
    if conditions.get("wildfire_smoke_day"):
        # Smoke or ozone-action days: pollution dominates whatever else was picked.
        weights["pollution"] *= 2
    return weights


def _build_prompt(profile: dict, conditions: dict, path_summaries: list[dict]) -> str:
    active = [FILTER_LABELS[f] for f in profile["filters"] if f in FILTER_LABELS]
    slim_paths = [
        {
            "id": p["id"],
            "label": p["label"],
            "description": p["description"],
            "total_time_min": p["total_time_min"],
            "minutes_in_sun": p["minutes_in_sun"],
            "longest_sun_stretch_min": p["longest_sun_stretch_min"],
            "pollution_dose": p["pollution_dose"],
            "trees_total": p["trees_total"],
            "refuge_points": p["refuge_points"],
            "thermal_stress": p["thermal_stress"],
            "segments": [
                {
                    "name": s["name"],
                    "shade_fraction": s["shade_fraction"],
                    "traffic_level": s["traffic_level"],
                    "trees": s["trees"],
                    "bus_stop_shelter": s["bus_stop_shelter"],
                    "shelter_has_shade": s["shelter_has_shade"],
                }
                for s in p["segments"]
            ],
        }
        for p in path_summaries
    ]
    return f"""You are helping a pedestrian in NYC pick the least miserable walking route.

The walker turned on these filters (this is what they care about, in priority order):
{json.dumps(active, indent=2, ensure_ascii=False)}

They will tolerate up to {profile["max_detour_pct"]}% extra walking time versus the fastest route.

Current conditions: {json.dumps(conditions)}

Candidate walking routes (already filtered to fit the time budget), each with a
per-segment exposure breakdown (shade_fraction: 0 means full sun, 1 means fully
shaded or diffuse light):
{json.dumps(slim_paths, indent=2)}

Pick the single best route for this walker, weighing the filters they turned on.
If they did not turn on a filter, treat that factor as barely relevant.

Write the summary in a playful, warm, slightly funny voice, like a friend who
checks the weather obsessively. Use a couple of emojis. Never use em dashes.

In the tradeoff bullets, phrase every comparison as a positive gain, like
"6 min less sun" or "40% cleaner air". Never print a negative number and never
write a minus sign. If the winning route is worse on something, say so in
words, for example "slightly more traffic air". Do not repeat the route name,
the interface already shows it directly above your summary.
Keep it to 2 short sentences.

Respond with ONLY a JSON object matching this exact shape, no markdown fences:
{{
  "recommended_path_id": "<id of the winning path>",
  "summary": "<playful 2-sentence summary of why this route wins and what to expect>",
  "tradeoffs": ["<short bullet like '+6 min, 70% less sun, similar air'>", "..."],
  "per_path_notes": {{"<path_id>": "<one short playful clause per candidate path>"}}
}}"""


def _call_gemini(prompt: str) -> dict:
    parsed = _post(prompt, temperature=0.9, timeout=20)
    if "recommended_path_id" not in parsed:
        raise ValueError(f"Malformed Gemini response: {parsed}")
    return parsed


def build_tradeoffs(winner: dict, fastest: dict) -> list[str]:
    """The comparison bullets, computed rather than written.

    These are the most checkable numbers on the card, and a model asked to
    produce them will occasionally invent one. Gemini still writes the prose.
    """
    out: list[str] = []
    if winner["id"] != fastest["id"]:
        extra = winner["total_time_min"] - fastest["total_time_min"]
        sun_cut = (
            100 * (fastest["minutes_in_sun"] - winner["minutes_in_sun"]) / fastest["minutes_in_sun"]
            if fastest["minutes_in_sun"] > 0 else 0
        )
        air_cut = (
            100 * (fastest["pollution_dose"] - winner["pollution_dose"]) / fastest["pollution_dose"]
            if fastest["pollution_dose"] > 0 else 0
        )
        if air_cut >= 5:
            air = f"{air_cut:.0f}% cleaner air"
        elif air_cut <= -5:
            air = "a bit more traffic air"
        else:
            air = "similar air"
        out.append(f"+{extra:.0f} min, {sun_cut:.0f}% less sun, {air}")
    else:
        out.append("Also happens to be the fastest option 🎉")

    kinds = {r["type"] for r in winner["refuge_points"]}
    if "water_fountain" in kinds:
        out.append("💧 Water fountain on the way")
    if "cooling_center" in kinds:
        out.append("❄️ Passes a cooling spot")
    return out


def _count_refuges(path: dict, refuge_type: str) -> int:
    return sum(1 for r in path["refuge_points"] if r["type"] == refuge_type)


def _fallback_recommend(profile: dict, conditions: dict, path_summaries: list[dict]) -> dict:
    weights = weights_for(profile["filters"], conditions)

    def score(p: dict) -> float:
        shaded_shelters = sum(
            1 for s in p["segments"] if s["bus_stop_shelter"] and s["shelter_has_shade"]
        )
        return (
            p["total_time_min"] * weights["time"]
            + p["minutes_in_sun"] * weights["heat"]
            + p["pollution_dose"] * weights["pollution"]
            - _count_refuges(p, "cooling_center") * weights["cooling"]
            - _count_refuges(p, "water_fountain") * weights["water"]
            - shaded_shelters * weights["shelter"]
        )

    winner = min(path_summaries, key=score)
    fastest = min(path_summaries, key=lambda p: p["total_time_min"])

    tradeoffs = build_tradeoffs(winner, fastest)

    return {
        "recommended_path_id": winner["id"],
        "summary": (
            f"Your best bet right now 🌿 About {winner['minutes_in_sun']:.0f} min of direct sun "
            f"across a {winner['total_time_min']:.0f} min walk, and the longest unbroken sunny "
            f"stretch is {winner['longest_sun_stretch_min']:.0f} min."
        ),
        "tradeoffs": tradeoffs,
        "per_path_notes": {
            p["id"]: f"{p['total_time_min']:.0f} min, {p['minutes_in_sun']:.0f} min in sun"
            for p in path_summaries
        },
    }


# The UI renders source as "Current conditions favor {source}.", so it has to
# read as a phrase, not as a debug string.
FILTER_WORD = {
    "shade": "shade",
    "clean_air": "clean air",
    "speed": "speed",
    "cooling": "cool stops",
    "water": "water access",
    "shaded_transit": "shaded waits",
}


def _weighted_phrase(filters: list[str]) -> str:
    words = [FILTER_WORD[f] for f in filters if f in FILTER_WORD]
    return ", ".join(words) if words else "nothing in particular"


def recommend_route(profile: dict, conditions: dict, path_summaries: list[dict]) -> dict:
    phrase = _weighted_phrase(profile["filters"])
    try:
        prompt = _build_prompt(profile, conditions, path_summaries)
        result = _call_gemini(prompt)
        chosen = next(
            (p for p in path_summaries if p["id"] == result["recommended_path_id"]),
            None,
        )
        if chosen is not None:
            fastest = min(path_summaries, key=lambda p: p["total_time_min"])
            result["tradeoffs"] = build_tradeoffs(chosen, fastest)
        result["source"] = f"{phrase}, picked by Gemini"
        return result
    except Exception as exc:  # noqa: BLE001 any failure falls back so the demo stays up
        result = _fallback_recommend(profile, conditions, path_summaries)
        reason = "no Gemini key set" if not GEMINI_API_KEY else f"Gemini unavailable: {exc}"
        result["source"] = f"{phrase}, scored locally because {reason}"
        return result


PATH_PROMPT = """You know New York City well. A pedestrian wants to walk from
{origin} ({olat}, {olng}) to {dest} ({dlat}, {dlng}).

Give exactly 3 realistic walking routes between those two points:
1. the most direct one, on the bigger streets, with the least cover
2. the most comfortable one, favouring shade, trees and quieter streets
3. something in between

Rules:
- Coordinates must follow real walkable streets in order from origin to
  destination. Start the first segment at the origin and end the last at the
  destination. Never double back.
- 3 to 4 segments per route, 3 to 6 coordinates per segment, and each segment
  must start where the previous one ended.
- shade_side_deg is the compass bearing from the sidewalk toward whatever
  shades it. Remember the sun sits in the southern half of the sky in NYC, so
  at midday an east-west street is shaded by buildings on its south side
  (bearing 180), while a north-south avenue gets very little cross shade.
- Set trees, water_fountain, cooling_center and bus_stop_shelter from what is
  actually on those blocks. Parks and tree-lined streets should differ from
  bare avenues.
- Name each segment after the real street or place it follows.
- Never use em dashes.

Respond with ONLY this JSON, no markdown fences:
{{"paths":[{{"label":"<emoji + short name>","description":"<one sentence>",
"segments":[{{"name":"<real street or place>","points":[[lat,lng],[lat,lng]],
"shade_side_deg":0,"building_height":"tall|medium|short",
"traffic_level":"high|medium|low","trees":0,"water_fountain":false,
"cooling_center":false,"bus_stop_shelter":false,"shelter_has_shade":false}}]}}]}}"""

_HEIGHTS = {"tall", "medium", "short"}
_TRAFFIC = {"high", "medium", "low"}


def generate_paths(origin: dict, destination: dict) -> list[dict]:
    """Ask Gemini for walkable routes between two arbitrary places.

    Returns paths in the same shape routes.json uses, so everything downstream
    runs unchanged. Raises if the model gives nothing usable, and the caller
    falls back to the geometric synthesizer.
    """
    parsed = _post(
        PATH_PROMPT.format(
            origin=origin["name"], olat=origin["lat"], olng=origin["lng"],
            dest=destination["name"], dlat=destination["lat"], dlng=destination["lng"],
        ),
        temperature=0.4,
        timeout=18,
    )

    paths = []
    for i, raw in enumerate(parsed.get("paths", [])[:3]):
        segments = []
        for j, s in enumerate(raw.get("segments", [])):
            pts = [
                [float(a), float(b)]
                for a, b in (s.get("points") or [])
                # Anything outside the five boroughs is a hallucination, not a route.
                if 40.4 < float(a) < 41.0 and -74.3 < float(b) < -73.6
            ]
            if len(pts) < 2:
                continue
            # Straight lines between the model's corners cut through blocks.
            pts = grid.follow_grid(pts)
            segments.append({
                "id": f"g{i + 1}-s{j + 1}",
                "name": str(s.get("name") or f"Leg {j + 1}"),
                "points": pts,
                "street_bearing_deg": 0.0,
                "shade_side_deg": float(s.get("shade_side_deg") or 0) % 360,
                "building_height": s.get("building_height") if s.get("building_height") in _HEIGHTS else "medium",
                "traffic_level": s.get("traffic_level") if s.get("traffic_level") in _TRAFFIC else "medium",
                "trees": max(0, min(12, int(s.get("trees") or 0))),
                "water_fountain": bool(s.get("water_fountain")),
                "cooling_center": bool(s.get("cooling_center")),
                "bus_stop_shelter": bool(s.get("bus_stop_shelter")),
                "shelter_has_shade": bool(s.get("shelter_has_shade")),
            })
        if segments:
            paths.append({
                "id": f"g{i + 1}",
                "label": str(raw.get("label") or f"Route {i + 1}"),
                "description": str(raw.get("description") or ""),
                "segments": segments,
            })

    if len(paths) < 2:
        raise ValueError(f"Gemini returned {len(paths)} usable paths")
    return paths
