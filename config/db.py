
"""
Database configuration for the Poultry Inventory System.

Resolution order (highest priority first):
    1. DATABASE_URL environment variable   → dj-database-url
    2. Explicit DB_* environment variables → hand-rolled PostgreSQL
    3. SQLite file in BASE_DIR             → local dev fallback

Each branch returns a dict ready to assign to Django's DATABASES["default"].
"""

from __future__ import annotations

import os
from pathlib import Path

import dj_database_url

# ─── Tunables ──────────────────────────────────────────────────────
CONN_MAX_AGE       = int(os.environ.get("DB_CONN_MAX_AGE", 600))
CONN_HEALTH_CHECKS = os.environ.get("DB_CONN_HEALTH_CHECKS", "1") == "1"
CONNECT_TIMEOUT    = int(os.environ.get("DB_CONNECT_TIMEOUT", 10))
STATEMENT_TIMEOUT  = int(os.environ.get("DB_STATEMENT_TIMEOUT_MS", 0))  # 0 = disabled
ATOMIC_REQUESTS    = os.environ.get("DB_ATOMIC_REQUESTS", "0") == "1"


def _database_url_config() -> dict | None:
    """Priority 1 — DATABASE_URL (Heroku, Render, Docker, CI…)."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        return None
    return dj_database_url.parse(
        url,
        conn_max_age=CONN_MAX_AGE,
        conn_health_checks=CONN_HEALTH_CHECKS,
    )


def _explicit_pg_config() -> dict | None:
    """Priority 2 — discrete DB_* env vars."""
    if not os.environ.get("DB_NAME"):
        return None

    options: dict[str, str] = {"connect_timeout": str(CONNECT_TIMEOUT)}
    if STATEMENT_TIMEOUT:
        options["options"] = f"-c statement_timeout={STATEMENT_TIMEOUT}"

    sslmode = os.environ.get("DB_SSLMODE")
    if sslmode:
        options["sslmode"] = sslmode  # require | verify-full | prefer | disable

    return {
        "ENGINE":       "django.db.backends.postgresql",
        "NAME":         os.environ["DB_NAME"],
        "USER":         os.environ.get("DB_USER", "poultry_app"),
        "PASSWORD":     os.environ.get("DB_PASSWORD", ""),
        "HOST":         os.environ.get("DB_HOST", "127.0.0.1"),
        "PORT":         os.environ.get("DB_PORT", "5432"),
        "CONN_MAX_AGE": CONN_MAX_AGE,
        "CONN_HEALTH_CHECKS": CONN_HEALTH_CHECKS,
        "ATOMIC_REQUESTS":    ATOMIC_REQUESTS,
        "OPTIONS":      options,
        "TEST": {
            "NAME": os.environ.get("DB_TEST_NAME", "test_poultry_db"),
            "CHARSET": "UTF8",
        },
    }


def _sqlite_config(base_dir: Path) -> dict:
    """Priority 3 — zero-config local dev."""
    return {
        "ENGINE":       "django.db.backends.sqlite3",
        "NAME":         base_dir / "db.sqlite3",
        "ATOMIC_REQUESTS":    ATOMIC_REQUESTS,
        "CONN_MAX_AGE":       0,
        "CONN_HEALTH_CHECKS": False,
        "OPTIONS": {
            # Enable FK enforcement — SQLite needs it explicitly
            "init_command": "PRAGMA foreign_keys = ON;",
            "transaction_mode": "IMMEDIATE",
            "timeout": 20,
        },
    }


def build_databases(base_dir: Path) -> dict:
    """
    Return the full ``DATABASES`` dict for Django settings.

    Example::

        from config.db import build_databases
        DATABASES = build_databases(BASE_DIR)
    """
    default = (
        _database_url_config()
        or _explicit_pg_config()
        or _sqlite_config(base_dir)
    )
    return {"default": default}


# ─── Debug helper ──────────────────────────────────────────────────
def describe(db: dict) -> str:
    """Human-readable one-liner for startup logging."""
    engine = db.get("ENGINE", "?").rsplit(".", 1)[-1]
    name   = db.get("NAME", "?")
    host   = db.get("HOST", "")
    return f"{engine}:{name}" + (f"@{host}" if host else "")