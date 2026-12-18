"""Helpers shared by every route: templates, session, CSRF, the signed-in user."""
from __future__ import annotations

import secrets
import sqlite3
from collections.abc import Iterator
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException, Request
from fastapi.templating import Jinja2Templates

from app import accounts, db, settings
from app.accounts import User

templates = Jinja2Templates(directory=str(settings.TEMPLATES))

EASTERN = ZoneInfo("America/New_York")  # times are stored in UTC and shown in Eastern


def eastern(value: str | None) -> str:
    if not value:
        return ""
    when = datetime.fromisoformat(value).astimezone(EASTERN)
    return f"{when:%b} {when.day}, {when.year}, {when.hour % 12 or 12}:{when:%M %p}"


templates.env.filters["eastern"] = eastern


class NotSignedIn(Exception):
    """Raised for a request that needs a signed-in user. Handled in create_app."""


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    conn = db.connect(request.app.state.database)
    try:
        yield conn
    finally:
        conn.close()


def current_user(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> User | None:
    user_id = request.session.get("user_id")
    return accounts.get_active_user(conn, user_id) if user_id else None


def require_user(user: User | None = Depends(current_user)) -> User:
    if user is None:
        raise NotSignedIn
    return user


def csrf_token(request: Request) -> str:
    token = request.session.get("csrf")
    if not token:
        token = request.session["csrf"] = secrets.token_urlsafe(32)
    return token


async def verify_csrf(request: Request) -> None:
    """Dependency for every state-changing form: refuse a POST without its token."""
    form = await request.form()
    sent = form.get("csrf_token")
    expected = request.session.get("csrf")
    if not (isinstance(sent, str) and expected and secrets.compare_digest(sent, expected)):
        raise HTTPException(status_code=403, detail="Missing or invalid CSRF token.")


def flash(request: Request, kind: str, text: str) -> None:
    """Queue a message ("success" or "error") to show on the next screen."""
    request.session["flash"] = [*request.session.get("flash", []), {"kind": kind, "text": text}]


def render(request: Request, name: str, status_code: int = 200, **context):
    context.setdefault("title", settings.SITE_TITLE)
    context["messages"] = request.session.pop("flash", [])
    context["csrf_token"] = csrf_token(request)
    context["site_title"] = settings.SITE_TITLE
    return templates.TemplateResponse(request, name, context, status_code=status_code)
