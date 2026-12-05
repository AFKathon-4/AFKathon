# Deployment Guide (Vercel + FastAPI Backend + PostgreSQL)

## 1. Frontend (Vercel)
- **Root Directory**: `frontend`
- **Config**: `frontend/vercel.json` (`framework: nextjs`, `pnpm install --frozen-lockfile`, `pnpm build`)
- **API Proxy**: `frontend/next.config.ts` rewrites `/api/v1/:path*` to `${BACKEND_URL}/api/v1/:path*` so the browser calls same-origin `/api/v1` without exposing backend keys.
- **Required Vercel Environment Variables**:
  - `BACKEND_URL`: Deployed FastAPI backend base URL (e.g., `https://knowledge-gps-api-xxxx.run.app`, no trailing slash).

## 2. Backend (Cloud Run / Docker) & PostgreSQL
- **Auto-migration on startup**: `backend/Dockerfile` runs `python migrate.py && uvicorn app.main:app --host 0.0.0.0 --port 8000`.
  - When `DATABASE_URL` is set, `backend/migrate.py` runs Alembic `upgrade head` for `knowledge`, `diagnosis`, and `learning` (each with its own version table: `alembic_version_knowledge`, `alembic_version_diagnosis`, `alembic_version_learning`).
  - When `DATABASE_URL` is unset, migrations are skipped and repositories use in-memory mode for local mock/unit testing.
- **Required Backend Environment Variables**:
  - `API_MODE`: `live` (production) or `mock` (demo/test)
  - `DATABASE_URL`: PostgreSQL 16 connection string (`postgresql+psycopg://...`)
  - `AI_PROVIDER`: `mock`, `gemini`, or `vertex`
  - `GEMINI_MODEL`: Required when `AI_PROVIDER` is `gemini` or `vertex`
  - `GEMINI_API_KEY`: Required when `AI_PROVIDER=gemini` (server-side only; never expose to frontend)
  - `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`: Required when `AI_PROVIDER=vertex`

## 3. Local Docker Compose
```bash
cp .env.example .env
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend health: `http://localhost:8000/health`
- OpenAPI docs: `http://localhost:8000/docs`
