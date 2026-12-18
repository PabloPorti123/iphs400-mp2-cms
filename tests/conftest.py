"""Shared test fixtures.

`client` gives you the app. `client_as(role)` gives you a client that is logged
in as a seeded user of that role — it works as soon as your login route exists,
so access-control tests stay one line:

    def test_editor_cannot_manage_users(client_as):
        assert client_as("editor").get("/admin/users").status_code in (302, 403)
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.accounts import seed_demo_users
from app.main import create_app

# Matches scripts/seed_demo.py (Tom is the admin, Karen and Linda are editors).
# Passwords come from the environment there; in tests they are fixed and meaningless.
PASSWORDS = {"admin": "test-admin-pw", "editor": "test-editor-pw"}
DEMO_USERS = {
    "admin": {"email": "tom@example.test", "password": PASSWORDS["admin"], "name": "Tom"},
    "editor": {"email": "karen@example.test", "password": PASSWORDS["editor"], "name": "Karen"},
    "editor2": {"email": "linda@example.test", "password": PASSWORDS["editor"], "name": "Linda"},
}


@pytest.fixture
def database(tmp_path):
    """A temporary database with the demo accounts, never the real one."""
    path = tmp_path / "test.db"
    seed_demo_users(path, admin_password=PASSWORDS["admin"],
                    editor_password=PASSWORDS["editor"])
    return path


@pytest.fixture
def make_app(database, tmp_path):
    def _make() -> FastAPI:
        return create_app(
            database=database,
            output=tmp_path / "site",
            clock=lambda: datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc),
            sender=lambda site: None,
        )
    return _make


@pytest.fixture
def client(make_app) -> TestClient:
    return TestClient(make_app())


@pytest.fixture
def client_as(make_app):
    """Return a factory: client_as("editor") -> a logged-in TestClient."""

    def _login(role: str) -> TestClient:
        user = DEMO_USERS[role]
        c = TestClient(make_app())
        page = c.get("/login")
        if page.status_code == 404:
            pytest.skip("No /login route yet — build the login ticket first.")
        token = re.search(r'name="csrf_token" value="([^"]+)"', page.text).group(1)
        response = c.post("/login", data={"email": user["email"],
                                          "password": user["password"],
                                          "csrf_token": token},
                          follow_redirects=False)
        assert response.status_code in (200, 302, 303), (
            f"Login as {role} failed with {response.status_code}")
        return c

    return _login
