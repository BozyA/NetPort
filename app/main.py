"""JayNet FastAPI application entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from .config import APP_NAME, DEFAULT_ADMIN_PASS, DEFAULT_ADMIN_USER, WEB_DIR
from .database import SessionLocal, init_db
from .models import AdminUser
from .security import hash_password
from .api import auth, dashboard, hotspot, reports, settings, vouchers


def _seed_admin() -> None:
    with SessionLocal() as db:
        exists = db.scalars(select(AdminUser).limit(1)).first()
        if not exists:
            db.add(
                AdminUser(
                    username=DEFAULT_ADMIN_USER,
                    password_hash=hash_password(DEFAULT_ADMIN_PASS),
                )
            )
            db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    _seed_admin()
    yield


app = FastAPI(title=f"{APP_NAME} WiFi ISP Portal", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(hotspot.router)
app.include_router(vouchers.router)
app.include_router(reports.router)
app.include_router(settings.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": APP_NAME}


# --- static frontend ----------------------------------------------------
app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")


@app.get("/login")
def login_page():
    return FileResponse(WEB_DIR / "login.html")


@app.get("/{full_path:path}")
def spa(full_path: str):
    """Serve the dashboard shell for any non-API route (client-side routing)."""
    if full_path.startswith("api/"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    return FileResponse(WEB_DIR / "index.html")
