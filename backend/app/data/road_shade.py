"""Estimated building shadow area and mapped covered passages, offline only."""
from __future__ import annotations

import math

from shapely.affinity import translate
from shapely.geometry import GeometryCollection
from shapely.ops import unary_union
from shapely.strtree import STRtree

CORRIDOR_WIDTH_M = 12 * 0.3048


def shadow_length(height_m, elevation_deg):
    """Height / tan(elevation) is a length in metres, not an area."""
    if not (math.isfinite(height_m) and height_m > 0
            and math.isfinite(elevation_deg) and 0 < elevation_deg <= 90):
        raise ValueError('Positive height and solar elevation in (0, 90] required')
    return height_m / math.tan(math.radians(elevation_deg))


def cast_shadow(footprint, height_m, elevation_deg, azimuth_deg):
    if not math.isfinite(azimuth_deg) or not 0 <= azimuth_deg < 360:
        raise ValueError('Solar azimuth must be finite and in [0, 360)')
    length = shadow_length(height_m, elevation_deg)
    bearing = math.radians(azimuth_deg + 180)
    shifted = translate(footprint, xoff=length * math.sin(bearing), yoff=length * math.cos(bearing))
    # Sweeping a convex estimated footprint gives its ground shadow plus interior.
    return unary_union([footprint, shifted]).convex_hull


def covered_reason(tags):
    """Bridge or negative layer alone says nothing about a roof over this way."""
    if tags.get('tunnel') in {'yes', 'building_passage'}:
        return 'tunnel=' + tags['tunnel']
    if tags.get('covered') in {'yes', 'arcade', 'colonnade'}:
        return 'covered=' + tags['covered']
    if tags.get('indoor') == 'yes':
        return 'indoor=yes'
    return None


class ShadeScene:
    def __init__(self, polygons, covered_lines, extent, elevation, azimuth, footprints=()):
        self.polygons = polygons
        self.tree = STRtree(polygons) if polygons else None
        self.covered_lines = covered_lines
        self.cover_tree = STRtree(covered_lines) if covered_lines else None
        self.extent = extent
        self.elevation = elevation
        self.azimuth = azimuth
        self.footprints = footprints
        self.footprint_tree = STRtree(footprints) if footprints else None

    def measure(self, line, width_m=CORRIDOR_WIDTH_M, tags=None):
        if not math.isfinite(width_m) or width_m <= 0 or line.length <= 0:
            raise ValueError('Nonzero line and positive finite corridor width required')
        corridor = line.buffer(width_m / 2, cap_style=2, join_style=2)
        area = corridor.area
        covered = corridor if covered_reason(tags or {}) else GeometryCollection()
        if covered.is_empty and self.cover_tree is not None:
            pieces = []
            for index in self.cover_tree.query(line, predicate='intersects'):
                overlap = line.intersection(self.covered_lines[index])
                # Exact shared line portions only: a point crossing is not an underpass match.
                if overlap.length > 0:
                    pieces.append(overlap.buffer(width_m / 2, cap_style=2, join_style=2))
            covered = unary_union(pieces).intersection(corridor)
        mapped_covered_area = covered.area
        interiors = GeometryCollection()
        if self.footprint_tree is not None:
            interiors = unary_union([self.footprints[i] for i in self.footprint_tree.query(corridor, predicate='intersects')]).intersection(corridor)
            covered = covered.union(interiors)
        regime = ('unknown_sun' if self.elevation is None else 'night' if self.elevation <= 0
                  else 'low_sun' if self.elevation <= 2 else 'day')
        support = corridor.intersection(self.extent).union(covered)
        coverage = min(1.0, support.area / area)
        full = coverage >= 1 - 1e-9
        pieces = [covered]
        if self.tree is not None:
            pieces.extend(self.polygons[i].intersection(support) for i in self.tree.query(support, predicate='intersects'))
        observed = min(area, unary_union(pieces).intersection(corridor).area)
        all_covered = covered.area >= area * (1 - 1e-9)
        missing_reason = None
        if regime == 'night':
            # A no-direct-sun regime, not a claim of a physical roof everywhere.
            value, coverage = area, 1.0
            observed = area
        elif all_covered:
            value, coverage = area, 1.0
        elif regime != 'day':
            value = None
            missing_reason = regime
        elif not full:
            value = None
            missing_reason = 'partial_building_inventory_coverage'
        else:
            value = observed
        return {
            'corridor_width_m': width_m, 'corridor_area_m2': area,
            'shade_area_m2': value,
            'shaded_area_percent': None if value is None else min(100.0, 100 * value / area),
            'observed_shade_area_m2': observed, 'covered_area_m2': min(area, covered.area),
            'mapped_covered_area_m2': mapped_covered_area,
            'building_interior_area_m2': interiors.area,
            'coverage_fraction': coverage, 'regime': regime,
            'sun_elevation_deg': self.elevation, 'sun_azimuth_deg': self.azimuth,
            'estimated': True, 'method': 'estimated_building_shadow_union_and_mapped_cover',
            'missing_reason': missing_reason,
        }
