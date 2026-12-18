"""Accounts: who may sign in. Passwords are stored only as argon2 hashes."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app import db

_hasher = PasswordHasher()
# Verified against when the email is unknown, so a miss takes as long as a wrong password.
_DUMMY_HASH = _hasher.hash("not-a-real-password")


@dataclass(frozen=True)
class User:
    id: int
    display_name: str
    email: str
    role: str


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _user(row: sqlite3.Row) -> User:
    return User(row["id"], row["display_name"], row["email"], row["role"])


def create_user(conn: sqlite3.Connection, display_name: str, email: str,
                role: str, password: str) -> None:
    conn.execute(
        "INSERT INTO users (display_name, email, role, password_hash) VALUES (?, ?, ?, ?)",
        (display_name, normalize_email(email), role, _hasher.hash(password)),
    )


def authenticate(conn: sqlite3.Connection, email: str, password: str) -> User | None:
    """Return the active user whose email and password match, else None."""
    row = conn.execute(
        "SELECT * FROM users WHERE email = ? AND active = 1", (normalize_email(email),)
    ).fetchone()
    stored = row["password_hash"] if row else _DUMMY_HASH
    try:
        _hasher.verify(stored, password)
    except (VerificationError, InvalidHashError):
        return None
    return _user(row) if row else None


def get_active_user(conn: sqlite3.Connection, user_id: int) -> User | None:
    """Looked up on every request, so a role change or deactivation applies at once."""
    row = conn.execute(
        "SELECT * FROM users WHERE id = ? AND active = 1", (user_id,)
    ).fetchone()
    return _user(row) if row else None


DEMO_PEOPLE = (
    ("Tom", "tom@example.test", "admin"),
    ("Karen", "karen@example.test", "editor"),
    ("Linda", "linda@example.test", "editor"),
)


def seed_demo_users(database: Path, admin_password: str, editor_password: str) -> None:
    """Create Tom (admin), Karen and Linda (editors). Safe to run twice."""
    db.init(database)
    conn = db.connect(database)
    try:
        for name, email, role in DEMO_PEOPLE:
            exists = conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone()
            if not exists:
                password = admin_password if role == "admin" else editor_password
                create_user(conn, name, email, role, password)
        conn.commit()
    finally:
        conn.close()
