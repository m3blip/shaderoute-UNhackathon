"""Bend sparse waypoints onto the Manhattan street grid.

A model returns a handful of corners along a route. Drawing straight lines
between them cuts diagonally through blocks, which is the one thing a walker
cannot do here. Routing the waypoints through a real pedestrian router does not
help either: the points are approximate, so the router wanders (4.9 km to cover
a 2.6 km walk in testing).

The grid itself is the cheaper, more reliable constraint. Manhattan's avenues
run about 29 degrees east of north and the streets run perpendicular to them,
so any real walk is a staircase along those two axes. This inserts the corner
each diagonal is missing, which both looks right and gives a length close to
what the walk actually costs.

Only valid for the Manhattan grid. Other boroughs, or a city without a grid,
need real routing instead.
"""

from __future__ import annotations

import math

# Manhattan's avenues run roughly 29 degrees east of north.
GRID_ROTATION_DEG = 29.0
# Below this, a leg already runs along one axis and needs no corner.
MIN_LEG_M = 12.0

M_PER_DEG_LAT = 110_540.0
M_PER_DEG_LNG = 111_320.0


def _axes() -> tuple[tuple[float, float], tuple[float, float]]:
    """Unit vectors (east, north) pointing along an avenue and along a street."""
    r = math.radians(GRID_ROTATION_DEG)
    avenue = (math.sin(r), math.cos(r))
    street = (math.cos(r), -math.sin(r))
    return avenue, street


def _to_m(point: list[float], origin: list[float]) -> tuple[float, float]:
    scale = math.cos(math.radians(origin[0]))
    return (
        (point[1] - origin[1]) * M_PER_DEG_LNG * scale,
        (point[0] - origin[0]) * M_PER_DEG_LAT,
    )


def _to_latlng(east: float, north: float, origin: list[float]) -> list[float]:
    scale = math.cos(math.radians(origin[0]))
    return [
        round(origin[0] + north / M_PER_DEG_LAT, 6),
        round(origin[1] + east / (M_PER_DEG_LNG * scale), 6),
    ]


def follow_grid(points: list[list[float]]) -> list[list[float]]:
    """Insert the corner that turns each diagonal leg into a street plus avenue.

    The longer axis is walked first, which is what people actually do and keeps
    the drawn line from zigzagging.
    """
    if len(points) < 2:
        return points

    avenue, street = _axes()
    out = [points[0]]

    for a, b in zip(points, points[1:]):
        if a == b:
            continue
        east, north = _to_m(b, a)
        along_avenue = east * avenue[0] + north * avenue[1]
        along_street = east * street[0] + north * street[1]

        if abs(along_avenue) < MIN_LEG_M or abs(along_street) < MIN_LEG_M:
            out.append(b)  # already runs along one axis
            continue

        if abs(along_street) >= abs(along_avenue):
            corner = _to_latlng(along_street * street[0], along_street * street[1], a)
        else:
            corner = _to_latlng(along_avenue * avenue[0], along_avenue * avenue[1], a)

        out.append(corner)
        out.append(b)

    return out
