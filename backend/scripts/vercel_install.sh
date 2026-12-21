#!/usr/bin/env bash
# Vercel install step for the demo API (project root: backend/).
# Installs deps and, on PRODUCTION deploys backed by the Neon integration,
# applies migrations and seeds the idempotent demo tenant — the job the
# Docker entrypoint does on Railway. Preview deploys never touch the DB.
set -euo pipefail
pip install -r requirements-vercel.txt
if [[ "${VERCEL_ENV:-}" == "production" && -n "${NEON_DATABASE_URL:-}" ]]; then
  python -m alembic upgrade head
  PYTHONPATH=. python scripts/seed_demo.py
fi
