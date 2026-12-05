"""Run Alembic migrations for all backend modules when DATABASE_URL is configured."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

MIGRATION_CONFIGS = [
    "app/knowledge/alembic.ini",
    "app/diagnosis/alembic.ini",
    "app/learning/alembic.ini",
]


def run_all_migrations() -> bool:
    if not os.getenv("DATABASE_URL", "").strip():
        print("DATABASE_URL is not set; skipping database migrations.")
        return False

    root = Path(__file__).resolve().parent
    env = dict(os.environ)
    env["PYTHONPATH"] = str(root) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )

    for cfg in MIGRATION_CONFIGS:
        cfg_path = root / cfg
        if not cfg_path.exists():
            continue
        print(f"Running migrations for {cfg}...")
        subprocess.run(
            [sys.executable, "-m", "alembic", "-c", str(cfg_path), "upgrade", "head"],
            cwd=str(root),
            env=env,
            check=True,
        )
    return True


if __name__ == "__main__":
    run_all_migrations()
