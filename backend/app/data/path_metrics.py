"""Small geometry and aggregation primitives for the offline path dataset."""
from __future__ import annotations

import math
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from backend.app.data.enrich_segments import LEVELS, road_level

NYC = ZoneInfo('America/New_York')
CONDITIONS_DATE = '2026-07-15'


def local_time(value):
    when = datetime.fromisoformat(value) if isinstance(value, str) else value
    if not isinstance(when, datetime):
        raise ValueError('An explicit departure date and time is required')
    if isinstance(value, str) and 'T' not in value and ' ' not in value:
        raise ValueError('An explicit departure date and time is required')
    if when.tzinfo is not None:
        return when.astimezone(NYC)
    first, second = when.replace(tzinfo=NYC, fold=0), when.replace(tzinfo=NYC, fold=1)
    if first.utcoffset() != second.utcoffset():
        raise ValueError('Ambiguous or nonexistent local time: provide an explicit UTC offset')
    if first.astimezone(timezone.utc).astimezone(NYC).replace(tzinfo=None) != when:
        raise ValueError('Nonexistent local departure time')
    return first


def number(value, minimum=None, maximum=None):
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(result) or (minimum is not None and result < minimum) or (maximum is not None and result > maximum):
        return None
    return result


def sample_line(line, spacing=10.0):
    if not math.isfinite(spacing) or spacing <= 0 or line.length <= 0:
        raise ValueError('Positive sample spacing and nonzero path required')
    length = line.length
    chainages = [i * spacing for i in range(math.ceil(length / spacing))] + [length]
    boundaries = [0] + [(a + b) / 2 for a, b in zip(chainages, chainages[1:])] + [length]
    return [(line.interpolate(c), boundaries[i + 1] - boundaries[i]) for i, c in enumerate(chainages)]


def count_near(line, layer, radius, id_key, predicate=lambda p: True):
    if layer is None:
        return {'value': None, 'observed_count': 0, 'coverage_fraction': 0.0, 'missing_reason': 'source_unavailable'}
    corridor = line.buffer(radius)
    fraction = corridor.intersection(layer['extent']).area / corridor.area
    identities = {p[id_key] for g, p in layer['features'] if g.distance(line) <= radius + 1e-8 and predicate(p)}
    return {
        'value': len(identities) if fraction >= 1 - 1e-9 else None,
        'observed_count': len(identities), 'coverage_fraction': min(1.0, fraction),
        'missing_reason': None if fraction >= 1 - 1e-9 else 'partial_inventory_coverage',
    }


def conditions_at(rows, when):
    when = local_time(when)
    fields = {'average_temperature_f': ('temp_f', None, None), 'average_aqi': ('us_aqi', 0, 500),
              'humidity_percent': ('humidity_pct', 0, 100)}
    matches = [r for r in rows if r.get('hour') == when.strftime('%H:00')] if when.date().isoformat() == CONDITIONS_DATE else []
    row = matches[0] if len(matches) == 1 else {}
    return {key: number(row.get(column), minimum, maximum) for key, (column, minimum, maximum) in fields.items()}


def traffic_proxy(samples, layer):
    total = sum(w for _, w in samples)
    weighted = valid = 0.0
    if layer:
        for point, weight in samples:
            if not layer['extent'].covers(point.buffer(15)):
                continue
            tree = layer.get('tree')
            nearby = [layer['features'][i] for i in tree.query(point.buffer(15))] if tree is not None else layer['features']
            levels = [LEVELS[level] for geometry, props in nearby
                      if geometry.distance(point) <= 15 and (level := road_level(props)) is not None]
            if levels:
                weighted += max(levels) * weight
                valid += weight
    return {'value': weighted / valid if valid else None, 'coverage_fraction': valid / total if total else 0.0,
            'missing_reason': None if valid else 'no_supported_road_samples'}
