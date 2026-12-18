"""Synthesized candidates for trips that are not hand-authored in routes.json.

The UI geocodes arbitrary NYC places, so the backend has to answer for trips it
has never seen. It cannot route, so it invents three plausible shapes between
the two points: a fairly direct one, a shaded detour, and something in between.
The frontend snaps these to real sidewalk geometry before drawing them.

Every attribute here is invented, exactly like the hand-authored routes in
routes.json. The value is that the rest of the pipeline (sun position, shade
rule, pollution proxy, time budget, narration) then works unchanged, because
this emits the same segment shape routes.json does.
"""

from __future__ import annotations

import math

SEGMENTS_PER_PATH = 4

# How far each archetype bows away from the straight line, as a fraction of the
# trip's length. Nothing is a pure straight line, because real walking follows a
# street grid, so even the direct option bends a little.
BEND_FRACTION = {"direct": 0.06, "balanced": 0.14, "shaded": 0.24}


def _bearing_deg(origin: tuple[float, float], destination: tuple[float, float]) -> float:
    lat1, lng1 = map(math.radians, origin)
    lat2, lng2 = map(math.radians, destination)
    dlng = lng2 - lng1
    y = math.sin(dlng) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlng)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def _shade_side_deg(travel_bearing_deg: float, shaded: bool) -> float:
    """Pick which side of the street the shading buildings sit on.

    The two candidates are the perpendiculars to the direction of travel. The
    one pointing further south shades the walker around midday in NYC, the one
    pointing north barely ever does. See the shade rule in exposure.py.
    """
    left = (travel_bearing_deg - 90) % 360
    right = (travel_bearing_deg + 90) % 360
    southmost = max(left, right, key=lambda b: -math.cos(math.radians(b)))
    northmost = left if southmost == right else right
    return southmost if shaded else northmost


def _arc_points(
    origin: tuple[float, float],
    destination: tuple[float, float],
    bend_fraction: float,
    shaded: bool,
) -> list[list[float]]:
    """Points along a shallow arc bowing off the straight line, in lat/lng."""
    (lat1, lng1), (lat2, lng2) = origin, destination
    # Longitude degrees are shorter than latitude degrees away from the equator,
    # so unskew before taking a perpendicular and reskew afterwards.
    lng_scale = math.cos(math.radians((lat1 + lat2) / 2)) or 1.0
    dlat, dlng = lat2 - lat1, (lng2 - lng1) * lng_scale
    span = math.hypot(dlat, dlng)
    if span == 0:
        return [[lat1, lng1], [lat2, lng2]]

    bearing = _bearing_deg(origin, destination)
    side = _shade_side_deg(bearing, shaded)
    offset = span * bend_fraction
    off_lat = math.cos(math.radians(side)) * offset
    off_lng = math.sin(math.radians(side)) * offset

    points = []
    for i in range(SEGMENTS_PER_PATH + 1):
        t = i / SEGMENTS_PER_PATH
        bow = math.sin(math.pi * t)  # zero at both ends, widest in the middle
        lat = lat1 + dlat * t + off_lat * bow
        lng = lng1 + (dlng * t + off_lng * bow) / lng_scale
        points.append([round(lat, 6), round(lng, 6)])
    return points


ARCHETYPES = [
    {
        "id": "p1",
        "label": "⚡ Fastest: most direct",
        "description": "The straightest shot. Bigger streets, more traffic, less cover.",
        "shape": "direct",
        "shaded": False,
        "building_height": "tall",
        "traffic_level": "high",
        "trees": [1, 0, 0, 1],
        "names": ["Avenue crossing", "Main corridor", "Busy block", "Final approach"],
        "water_at": None,
        "cooling_at": None,
        "shelter_at": 1,
        "shelter_shaded": False,
    },
    {
        "id": "p2",
        "label": "🌳 Coolest: shadier side streets",
        "description": "Swings onto quieter, leafier blocks that stay in building shade.",
        "shape": "shaded",
        "shaded": True,
        "building_height": "tall",
        "traffic_level": "low",
        "trees": [4, 6, 5, 3],
        "names": ["Tree-lined block", "Shaded side street", "Quiet cross street", "Last leafy stretch"],
        "water_at": 1,
        "cooling_at": 1,
        "shelter_at": 2,
        "shelter_shaded": True,
    },
    {
        "id": "p3",
        "label": "⚖️ Balanced: a bit of both",
        "description": "Cuts the corner on a calmer street, then rejoins the direct route.",
        "shape": "balanced",
        "shaded": True,
        "building_height": "medium",
        "traffic_level": "medium",
        "trees": [2, 4, 1, 1],
        "names": ["Side street start", "Shaded midblock", "Back on the avenue", "Final approach"],
        "water_at": 1,
        "cooling_at": None,
        "shelter_at": 3,
        "shelter_shaded": False,
    },
]


def synthesize_paths(origin: dict, destination: dict) -> list[dict]:
    """Three candidate paths between two arbitrary points, in routes.json shape."""
    o = (origin["lat"], origin["lng"])
    d = (destination["lat"], destination["lng"])

    paths = []
    for arch in ARCHETYPES:
        points = _arc_points(o, d, BEND_FRACTION[arch["shape"]], arch["shaded"])
        segments = []
        for i in range(SEGMENTS_PER_PATH):
            leg = [points[i], points[i + 1]]
            travel = _bearing_deg(tuple(leg[0]), tuple(leg[1]))
            segments.append(
                {
                    "id": f"{arch['id']}-s{i + 1}",
                    "name": arch["names"][i],
                    "points": leg,
                    "street_bearing_deg": round(travel, 1),
                    "shade_side_deg": round(_shade_side_deg(travel, arch["shaded"]), 1),
                    "building_height": arch["building_height"],
                    "traffic_level": arch["traffic_level"],
                    "trees": arch["trees"][i],
                    "water_fountain": arch["water_at"] == i,
                    "cooling_center": arch["cooling_at"] == i,
                    "bus_stop_shelter": arch["shelter_at"] == i,
                    "shelter_has_shade": arch["shelter_at"] == i and arch["shelter_shaded"],
                }
            )
        paths.append(
            {
                "id": arch["id"],
                "label": arch["label"],
                "description": arch["description"],
                "segments": segments,
            }
        )
    return paths
