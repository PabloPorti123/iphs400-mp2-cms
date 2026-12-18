"""The admin console. T01 only needs a greeting and a sign-out button."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.accounts import User
from app.web import render, require_user

router = APIRouter()


@router.get("/admin", name="admin_home")
def admin_home(request: Request, user: User = Depends(require_user)):
    return render(request, "admin/home.html", title="Admin", user=user)
