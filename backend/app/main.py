from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import exposure, llm, synth
from .models import RouteRequest
from .solar import sun_position

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

DATA_PATH = Path(__file__).parent / "data" / "routes.json"
ROUTES = json.loads(DATA_PATH.read_text())
OD_PAIRS_BY_ID = {p["id"]: p for p in ROUTES["od_pairs"]}

app = FastAPI(title="ShadeRoute API")

# Explicit origins (comma separated env, for the deployed frontend) plus any localhost port for dev.
CORS_ORIGINS = [
    o.strip()
    for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?|https://[a-z0-9-]+\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)


def _parse_departure(value: str | None) -> datetime:
    """Accepts a full ISO datetime or a bare HH:MM, which the UI sends for its
    time-of-day presets. Only the time of day matters for sun position."""
    if not value:
        return datetime.now()
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        pass
    try:
        hour, minute = (int(part) for part in value.split(":")[:2])
        return datetime.now().replace(hour=hour, minute=minute, second=0, microsecond=0)
    except ValueError:
        raise HTTPException(422, f"Could not read departure_time '{value}'")


@app.get("/api/health")
def health():
    """Cheap liveness check for the frontend and for warming the Lambda before a demo."""
    return {
        "status": "ok",
        "od_pairs": len(ROUTES["od_pairs"]),
        "llm": "gemini" if llm._keys() else "fallback",
        "model": os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
    }


@app.get("/api/od-pairs")
def list_od_pairs():
    return [
        {"id": p["id"], "label": p["label"], "origin": p["origin"], "destination": p["destination"]}
        for p in ROUTES["od_pairs"]
    ]


@app.post("/api/route")
def get_route(req: RouteRequest):
    od_pair = OD_PAIRS_BY_ID.get(req.od_pair_id)
    if od_pair is not None:
        paths = od_pair["paths"]
        path_source = "curated"
    elif req.od_pair is not None:
        # The UI geocodes arbitrary places. Ask Gemini for routes it knows from
        # the real city first, and fall back to the geometric synthesizer so a
        # slow or failed call still returns something drawable.
        od_pair = req.od_pair.model_dump()
        try:
            paths = llm.generate_paths(od_pair["origin"], od_pair["destination"])
            path_source = "gemini"
        except Exception as exc:  # noqa: BLE001 any failure degrades to the local synthesizer
            print(f"[route] gemini path generation failed, using local shapes: {exc}", flush=True)
            paths = synth.synthesize_paths(od_pair["origin"], od_pair["destination"])
            path_source = "local"
    else:
        raise HTTPException(404, f"Unknown od_pair_id '{req.od_pair_id}' and no inline od_pair")

    when = _parse_departure(req.departure_time)
    azimuth_deg, altitude_deg = sun_position(od_pair["origin"]["lat"], od_pair["origin"]["lng"], when)

    profile = req.profile.model_dump()
    profile["max_detour_pct"] = req.profile.max_detour_pct
    conditions = req.conditions.model_dump()

    all_summaries = [
        exposure.summarize_path(
            path, azimuth_deg, altitude_deg, conditions["cloud_cover_pct"], profile["pace_mps"]
        )
        for path in paths
    ]
    for s in all_summaries:
        s["thermal_stress"] = exposure.thermal_stress(conditions, s["minutes_in_sun"], s["total_time_min"])

    fastest_time = min(s["total_time_min"] for s in all_summaries)
    time_budget = fastest_time * (1 + profile["max_detour_pct"] / 100)
    candidates = [s for s in all_summaries if s["total_time_min"] <= time_budget] or all_summaries

    recommendation = llm.recommend_route(profile, conditions, candidates)

    return {
        "od_pair": {
            "id": od_pair["id"],
            "label": od_pair["label"],
            "origin": od_pair["origin"],
            "destination": od_pair["destination"],
        },
        "sun": {"azimuth_deg": round(azimuth_deg, 1), "altitude_deg": round(altitude_deg, 1)},
        "conditions": conditions,
        "fastest_time_min": round(fastest_time, 1),
        "time_budget_min": round(time_budget, 1),
        "path_source": path_source,
        "candidates": candidates,
        "recommendation": recommendation,
    }
