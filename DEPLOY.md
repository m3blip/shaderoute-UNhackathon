# Deploying to Vercel

Two projects from this one repo: the UI and the API. They are separate because
the frontend build emits Vercel's prebuilt output format, which cannot also
host Python functions.

## 1. API

New Vercel project from this repo.

- Root Directory: `.` (repo root)
- Framework Preset: Other
- Environment variables:
  - `GEMINI_API_KEYS` comma separated, same values as `backend/.env`
  - `GEMINI_MODEL` = `gemini-2.5-flash-lite`

Deploy, then check `https://<api>.vercel.app/api/health`. It should report
`"llm": "gemini"`. If it says `fallback`, the keys did not get set.

## 2. UI

Second Vercel project from the same repo.

- Root Directory: `frontend/lovable-ui`
- Framework Preset: leave auto-detected
- Environment variable:
  - `VITE_API_BASE_URL` = `https://<your-api-project>.vercel.app/api`

CORS already allows any `*.vercel.app` origin, so no extra config.

## Faster option if a link is needed right now

Deploy only the UI project and set `VITE_USE_MOCK=true` instead of
`VITE_API_BASE_URL`. The app then runs entirely in the browser against the
mock engine, with no API project and no keys. Everything works except that
the numbers come from the mock rather than from our shade model and Gemini.

## Local

Unchanged. `uvicorn app.main:app --port 8000` in `backend/`, and
`npm run dev` in `frontend/lovable-ui` on port 8080, proxied through Vite.
