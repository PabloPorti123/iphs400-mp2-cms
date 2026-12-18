"""T01: sign in and out. Each test names the acceptance criterion it covers."""
import datetime as dt
import re

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

from conftest import DEMO_USERS, PASSWORDS


def csrf_token(client: TestClient, path: str = "/login") -> str:
    html = client.get(path).text
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, f"no CSRF token on {path}"
    return match.group(1)


def sign_in(client: TestClient, email: str, password: str, **kw):
    return client.post(
        "/login",
        data={"email": email, "password": password, "csrf_token": csrf_token(client)},
        follow_redirects=False, **kw,
    )


# --- The application can be created with its own collaborators -------------

def test_app_is_created_with_its_own_database_output_clock_and_sender(tmp_path):
    clock = lambda: dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)  # noqa: E731
    sender = lambda site: None  # noqa: E731
    database = tmp_path / "own.db"

    app = create_app(database=database, output=tmp_path / "site", clock=clock, sender=sender)
    response = TestClient(app).get("/login")

    assert response.status_code == 200
    assert database.exists()  # it used its own database, not the real one
    assert app.state.output == tmp_path / "site"
    assert app.state.clock is clock
    assert app.state.sender is sender


# --- Not signed in -> sign-in screen ---------------------------------------

@pytest.mark.parametrize("path", ["/admin"])
def test_someone_not_signed_in_is_redirected_to_the_sign_in_screen(client, path):
    response = client.get(path, follow_redirects=False)

    assert response.status_code in (302, 303)
    assert response.headers["location"].endswith("/login")
    assert "hello" not in response.text.lower()


# --- Sign in, see your name, sign out ---------------------------------------

@pytest.mark.parametrize("role", ["admin", "editor"])
def test_a_seeded_person_signs_in_sees_their_name_and_signs_out(make_app, role):
    person = DEMO_USERS[role]
    client = TestClient(make_app())

    response = sign_in(client, person["email"], person["password"])
    assert response.status_code in (302, 303)

    console = client.get("/admin")
    assert console.status_code == 200
    assert person["name"] in console.text
    assert "Sign out" in console.text

    token = csrf_token(client, "/admin")
    out = client.post("/logout", data={"csrf_token": token}, follow_redirects=False)
    assert out.status_code in (302, 303)
    assert client.get("/admin", follow_redirects=False).status_code in (302, 303)


# --- Wrong password and unknown email look the same ------------------------

def test_wrong_password_and_unknown_email_show_the_same_message(client):
    wrong_password = sign_in(client, DEMO_USERS["admin"]["email"], "not-the-password")
    unknown_email = sign_in(client, "nobody@example.test", "not-the-password")

    assert wrong_password.status_code == unknown_email.status_code == 401
    message = lambda r: re.search(r'role="alert">([^<]+)<', r.text).group(1)  # noqa: E731
    assert message(wrong_password) == message(unknown_email)
    # And neither signed anyone in.
    assert client.get("/admin", follow_redirects=False).status_code in (302, 303)


# --- CSRF -------------------------------------------------------------------

def test_sign_in_rejects_a_request_without_a_valid_csrf_token(client):
    person = DEMO_USERS["admin"]
    client.get("/login")  # start a session, as a browser would

    for data in (
        {"email": person["email"], "password": person["password"]},
        {"email": person["email"], "password": person["password"], "csrf_token": "forged"},
    ):
        response = client.post("/login", data=data, follow_redirects=False)
        assert response.status_code == 403
    assert client.get("/admin", follow_redirects=False).status_code in (302, 303)


def test_sign_out_rejects_a_request_without_a_valid_csrf_token(client_as):
    client = client_as("editor")

    for data in ({}, {"csrf_token": "forged"}):
        assert client.post("/logout", data=data, follow_redirects=False).status_code == 403
    assert client.get("/admin").status_code == 200  # still signed in


# --- Passwords --------------------------------------------------------------

def test_stored_passwords_are_argon2_hashes(database):
    import sqlite3

    rows = sqlite3.connect(database).execute(
        "SELECT email, password_hash FROM users").fetchall()

    assert len(rows) == 3
    for email, stored in rows:
        assert stored.startswith("$argon2"), email
        assert not any(pw in stored for pw in PASSWORDS.values())


# --- The seed script --------------------------------------------------------

def test_seed_script_creates_the_three_people_and_can_run_twice(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    database = tmp_path / "seeded.db"
    env = {**os.environ, "CMS_DATABASE": str(database),
           "CMS_ADMIN_PASSWORD": "seed-admin-pw", "CMS_EDITOR_PASSWORD": "seed-editor-pw"}

    for _ in range(2):  # the second run must also succeed and change nothing
        run = subprocess.run([sys.executable, str(root / "scripts" / "seed_demo.py")],
                             env=env, capture_output=True, text=True, cwd=tmp_path)
        assert run.returncode == 0, run.stdout + run.stderr

    app = create_app(database=database, output=tmp_path / "site")
    for email, password, name in (
        ("tom@example.test", "seed-admin-pw", "Tom"),
        ("karen@example.test", "seed-editor-pw", "Karen"),
        ("linda@example.test", "seed-editor-pw", "Linda"),
    ):
        client = TestClient(app)
        assert sign_in(client, email, password).status_code in (302, 303)
        assert name in client.get("/admin").text


def test_seed_script_refuses_to_run_without_passwords(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    env = {k: v for k, v in os.environ.items()
           if k not in ("CMS_ADMIN_PASSWORD", "CMS_EDITOR_PASSWORD")}
    env["CMS_DATABASE"] = str(tmp_path / "x.db")
    # Blank passwords (as if unset) must stop the script before it creates anything.
    run = subprocess.run(
        [sys.executable, "-c",
         "import os; os.environ['CMS_ADMIN_PASSWORD']=''; os.environ['CMS_EDITOR_PASSWORD']='';"
         f"import runpy; runpy.run_path({str(root / 'scripts' / 'seed_demo.py')!r}, run_name='__main__')"],
        env=env, capture_output=True, text=True, cwd=tmp_path)

    assert run.returncode != 0
    assert not (tmp_path / "x.db").exists()


# --- Test helpers fixed by this ticket --------------------------------------

def test_client_as_gets_a_csrf_token_before_signing_in(client_as):
    assert DEMO_USERS["admin"]["name"] in client_as("admin").get("/admin").text


# --- Small screens ----------------------------------------------------------

def test_sign_in_screen_fits_a_phone_width(client):
    html = client.get("/login").text
    assert 'name="viewport" content="width=device-width, initial-scale=1"' in html
    # No fixed pixel widths that could force sideways scrolling at 390 px.
    assert not re.search(r"(?<!max-)width:\s*\d+px", html)
