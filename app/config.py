"""Application configuration."""
from __future__ import annotations

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

WEB_DIR = BASE_DIR / "web"

DATABASE_URL = os.getenv("JAYNET_DATABASE_URL", f"sqlite:///{DATA_DIR / 'jaynet.db'}")

# Secret key for signing session cookies. Persisted to a file so sessions
# survive restarts. Override with JAYNET_SECRET_KEY in production.
_SECRET_FILE = DATA_DIR / "secret.key"


def _load_secret() -> str:
    env = os.getenv("JAYNET_SECRET_KEY")
    if env:
        return env
    if _SECRET_FILE.exists():
        return _SECRET_FILE.read_text(encoding="utf-8").strip()
    key = secrets.token_urlsafe(48)
    _SECRET_FILE.write_text(key, encoding="utf-8")
    return key


SECRET_KEY = _load_secret()

SESSION_COOKIE = "jaynet_session"
SESSION_MAX_AGE = 60 * 60 * 8  # 8 hours

# Default admin credentials, created on first run if no admin exists.
DEFAULT_ADMIN_USER = os.getenv("JAYNET_ADMIN_USER", "admin")
DEFAULT_ADMIN_PASS = os.getenv("JAYNET_ADMIN_PASS", "admin")

APP_NAME = "JayNet"
