"""The FastAPI application, built by `create_app`.

The factory takes the pieces that touch the outside world, so tests can supply
their own and never touch real data or GitHub:

    database  path of the SQLite file
    output    folder the public site is written to
    clock     () -> datetime, "now" in UTC
    sender    (site folder) -> None, sends the site to GitHub

Routes live in app/routes/. Keep this file small.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

from app import db, settings
from app.routes import auth, console, posts
from app.web import NotSignedIn, templates

SESSION_HOURS = 12


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def create_app(
    database: Path | None = None,
    output: Path | None = None,
    clock: Callable[[], datetime] | None = None,
    sender: Callable[[Path], None] | None = None,
) -> FastAPI:
    app = FastAPI(title="IPHS 400 MP2 CMS")
    app.state.database = Path(database or settings.DATABASE_PATH)
    app.state.output = Path(output or settings.SITE)
    app.state.clock = clock or _utc_now
    # The real sender arrives with the site-update ticket; until then nothing is sent.
    app.state.sender = sender
    db.init(app.state.database)

    app.add_middleware(
        SessionMiddleware, secret_key=settings.SECRET_KEY, max_age=SESSION_HOURS * 3600,
        same_site="lax", session_cookie="cms_session",
    )

    @app.exception_handler(NotSignedIn)
    def not_signed_in(request: Request, exc: NotSignedIn):
        return RedirectResponse(request.url_for("login_form"), status_code=303)

    app.include_router(auth.router)
    app.include_router(console.router)
    app.include_router(posts.router)

    @app.get("/")
    def public_home(request: Request):
        return templates.TemplateResponse(
            request, "public/home.html",
            {"title": settings.SITE_TITLE, "items": []},
        )

    return app
