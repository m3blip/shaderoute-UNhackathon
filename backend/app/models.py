from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

FilterKey = Literal["shade", "clean_air", "speed", "cooling", "water", "shaded_transit"]
DetourTolerance = Literal["none", "some", "lots"]

DETOUR_PCT: dict[str, float] = {"none": 10.0, "some": 35.0, "lots": 70.0}


class Profile(BaseModel):
    """What the walker actually cares about, expressed as togglable filters
    rather than abstract sensitivity numbers."""

    filters: list[FilterKey] = ["shade", "clean_air"]
    detour_tolerance: DetourTolerance = "some"
    pace_mps: float = Field(1.3, gt=0)

    @property
    def max_detour_pct(self) -> float:
        return DETOUR_PCT[self.detour_tolerance]


class Conditions(BaseModel):
    temp_f: float = 88
    humidity_pct: float = 55
    cloud_cover_pct: float = Field(10, ge=0, le=100)
    aqi_baseline: int = 55
    wildfire_smoke_day: bool = False


class Place(BaseModel):
    name: str
    lat: float
    lng: float


class OdPair(BaseModel):
    id: str
    label: str
    origin: Place
    destination: Place


class RouteRequest(BaseModel):
    od_pair_id: str
    od_pair: OdPair | None = Field(
        None, description="Inline trip, used when the id is not one of the hand-authored routes"
    )
    departure_time: str | None = Field(
        None, description="ISO datetime or HH:MM, defaults to now"
    )
    profile: Profile = Profile()
    conditions: Conditions = Conditions()
