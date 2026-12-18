"""The whole exposure model, deliberately simple:

- Shade is not ray-traced against real geometry. Each hand-authored segment
  just says which compass direction its shading buildings/canopy sit in
  (`shade_side_deg`) and how tall they are; we combine that with the sun's
  actual azimuth/altitude for the query time (see solar.py) to get a shade
  fraction. A building at bearing B shades the segment when the sun is
  roughly *at* bearing B too (it's behind the building from the segment's
  point of view), tapering off with the angle between them.
- Pollution is a proxy from each segment's hand-labeled traffic level, not
  measured air quality -- this is the weakest link in the model by design
  (see project notes) and is only meant to separate avenues from side streets.

Everything here operates on the plain dicts loaded from routes.json.
"""

from __future__ import annotations

import math

BUILDING_HEIGHT_FACTOR = {"tall": 0.9, "medium": 0.6, "short": 0.3}
TRAFFIC_POLLUTION_INDEX = {"high": 0.9, "medium": 0.5, "low": 0.15}
SUNLIT_THRESHOLD = 0.4  # shade_fraction below this counts as "in direct sun" for streak purposes
MIN_SUN_ALTITUDE_DEG = 2.0  # below this the sun is grazing/below the horizon; no direct beam to dodge

EARTH_RADIUS_M = 6_371_000


def haversine_m(p1: tuple[float, float], p2: tuple[float, float]) -> float:
    lat1, lon1 = map(math.radians, p1)
    lat2, lon2 = map(math.radians, p2)
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def segment_length_m(points: list[list[float]]) -> float:
    return sum(haversine_m(tuple(a), tuple(b)) for a, b in zip(points, points[1:]))


def segment_shade_fraction(
    segment: dict,
    sun_azimuth_deg: float,
    sun_altitude_deg: float,
    cloud_cover_pct: float,
) -> float:
    if sun_altitude_deg <= MIN_SUN_ALTITUDE_DEG:
        return 1.0  # night / near-horizon: no meaningful direct beam to avoid

    height_factor = BUILDING_HEIGHT_FACTOR.get(segment["building_height"], 0.5)
    alignment = max(0.0, math.cos(math.radians(sun_azimuth_deg - segment["shade_side_deg"])))
    building_shade = height_factor * alignment
    canopy_shade = min(0.5, segment.get("trees", 0) * 0.12)
    raw = min(1.0, building_shade + canopy_shade)

    # Overcast skies scatter light everywhere, so the sun/shade contrast that
    # makes route choice matter mostly disappears -- pull toward "diffuse everywhere".
    overcast_pull = (cloud_cover_pct / 100) * 0.7
    return raw + (1 - raw) * overcast_pull


def summarize_path(
    path: dict,
    sun_azimuth_deg: float,
    sun_altitude_deg: float,
    cloud_cover_pct: float,
    pace_mps: float,
) -> dict:
    segment_details = []
    for seg in path["segments"]:
        length_m = segment_length_m(seg["points"])
        walk_time_min = length_m / pace_mps / 60
        shade_fraction = segment_shade_fraction(seg, sun_azimuth_deg, sun_altitude_deg, cloud_cover_pct)
        is_night = sun_altitude_deg <= MIN_SUN_ALTITUDE_DEG
        sun_exposure_min = 0.0 if is_night else walk_time_min * (1 - shade_fraction)
        pollution_index = TRAFFIC_POLLUTION_INDEX.get(seg["traffic_level"], 0.4)
        segment_details.append(
            {
                "id": seg["id"],
                "name": seg.get("name", seg["id"]),
                "points": seg["points"],
                "length_m": round(length_m, 1),
                "walk_time_min": round(walk_time_min, 2),
                "shade_fraction": round(shade_fraction, 2),
                "sun_exposure_min": round(sun_exposure_min, 2),
                "pollution_index": pollution_index,
                "traffic_level": seg["traffic_level"],
                "trees": seg.get("trees", 0),
                "water_fountain": seg.get("water_fountain", False),
                "cooling_center": seg.get("cooling_center", False),
                "bus_stop_shelter": seg.get("bus_stop_shelter", False),
                "shelter_has_shade": seg.get("shelter_has_shade", False),
            }
        )

    total_time_min = sum(s["walk_time_min"] for s in segment_details)
    total_length_m = sum(s["length_m"] for s in segment_details)
    minutes_in_sun = sum(s["sun_exposure_min"] for s in segment_details)
    pollution_dose = sum(s["walk_time_min"] * s["pollution_index"] for s in segment_details)

    longest_sun_stretch_min = 0.0
    running = 0.0
    for s in segment_details:
        if s["shade_fraction"] < SUNLIT_THRESHOLD:
            running += s["walk_time_min"]
            longest_sun_stretch_min = max(longest_sun_stretch_min, running)
        else:
            running = 0.0

    refuge_points = [
        {"segment_id": s["id"], "name": s["name"], "type": "water_fountain"}
        for s in segment_details
        if s["water_fountain"]
    ] + [
        {"segment_id": s["id"], "name": s["name"], "type": "cooling_center"}
        for s in segment_details
        if s["cooling_center"]
    ]

    return {
        "id": path["id"],
        "label": path["label"],
        "description": path.get("description", ""),
        "segments": segment_details,
        "total_time_min": round(total_time_min, 1),
        "total_length_m": round(total_length_m, 1),
        "minutes_in_sun": round(minutes_in_sun, 1),
        "longest_sun_stretch_min": round(longest_sun_stretch_min, 1),
        "pollution_dose": round(pollution_dose, 2),
        "trees_total": sum(s["trees"] for s in segment_details),
        "refuge_points": refuge_points,
    }


def thermal_stress(conditions: dict, minutes_in_sun: float, total_time_min: float) -> dict:
    """A deliberately simple, labeled *estimate* -- not a medical claim."""
    sun_fraction = (minutes_in_sun / total_time_min) if total_time_min > 0 else 0.0
    feels_like_f = (
        conditions["temp_f"]
        + sun_fraction * 8
        + max(0.0, conditions["humidity_pct"] - 50) * 0.05
    )
    if feels_like_f < 80:
        label = "Low"
    elif feels_like_f < 90:
        label = "Moderate"
    elif feels_like_f < 100:
        label = "High"
    else:
        label = "Extreme"
    return {"estimated_feels_like_f": round(feels_like_f, 1), "label": label}
