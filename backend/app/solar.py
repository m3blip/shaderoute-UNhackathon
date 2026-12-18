from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from astral import Observer, sun

NYC_TZ = ZoneInfo("America/New_York")


def sun_position(lat: float, lng: float, when: datetime) -> tuple[float, float]:
    """Returns (azimuth_deg, altitude_deg) for the given place and time."""
    if when.tzinfo is None:
        when = when.replace(tzinfo=NYC_TZ)
    obs = Observer(latitude=lat, longitude=lng)
    azimuth = sun.azimuth(obs, when)
    altitude = sun.elevation(obs, when)
    return azimuth, altitude
