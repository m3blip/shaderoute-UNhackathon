"""Vercel serverless entrypoint for the FastAPI backend.

Vercel looks for an ASGI app named `app` in files under /api. vercel.json
rewrites every /api/* request here, so the deployed frontend talks to the
backend on its own origin and needs no CORS or base URL config.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.main import app  # noqa: E402

__all__ = ["app"]
