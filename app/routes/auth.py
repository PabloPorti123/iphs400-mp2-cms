"""Sign in and sign out."""
from __future__ import annotations

import secrets
import sqlite3

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app import accounts
from app.accounts import User
from app.web import current_user, get_db, render, verify_csrf

router = APIRouter()

# One message for a wrong password and an unknown email, so it reveals nothing.
BAD_LOGIN = "That email and password do not match. Please try again."


@router.get("/login", name="login_form")
def login_form(request: Request, user: User | None = Depends(current_user)):
    if user:
        return RedirectResponse(request.url_for("admin_home"), status_code=303)
    return render(request, "admin/login.html", title="Sign in")


@router.post("/login", name="login", dependencies=[Depends(verify_csrf)])
def login(request: Request, email: str = Form(""), password: str = Form(""),
          conn: sqlite3.Connection = Depends(get_db)):
    user = accounts.authenticate(conn, email, password)
    if user is None:
        return render(request, "admin/login.html", status_code=401,
                      title="Sign in", error=BAD_LOGIN, email=email)
    request.session.clear()  # a new session on sign-in, never reuse an old one
    request.session["user_id"] = user.id
    request.session["csrf"] = secrets.token_urlsafe(32)
    return RedirectResponse(request.url_for("admin_home"), status_code=303)


@router.post("/logout", name="logout", dependencies=[Depends(verify_csrf)])
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(request.url_for("login_form"), status_code=303)
