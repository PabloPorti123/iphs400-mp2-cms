"""Configuration, read from the environment (never hard-code secrets).

The local `.env` file is loaded when this module is imported. A variable that is
already set in the real environment always wins over the file.
"""
from __future__ import annotations

import os
import secrets
from collections.abc import MutableMapping
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_env_file(path: Path, environ: MutableMapping[str, str] = os.environ) -> None:
    """Copy KEY=VALUE lines from `path` into `environ`, keeping existing values."""
    try:
        lines = path.read_text().splitlines()
    except FileNotFoundError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        line = line.removeprefix("export ").strip()
        key, sep, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not sep or not key:
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        environ.setdefault(key, value)


load_env_file(ROOT / ".env")

TEMPLATES = ROOT / "templates"
SITE = ROOT / "site"



def resolve_secret_key(value: str | None) -> str:
    """The key that signs session cookies. A missing or placeholder key would let anyone
    who has read the repo forge a session, so those get a random key for this run instead
    (people are signed out whenever the console restarts)."""
    if not value or value.startswith("change-me") or value == "dev-only-not-for-production":
        return secrets.token_urlsafe(48)
    return value


SECRET_KEY = resolve_secret_key(os.environ.get("CMS_SECRET_KEY"))
DATABASE_PATH = ROOT / (os.environ.get("CMS_DATABASE") or "cms.db")  # absolute paths stay as given
SITE_TITLE = os.environ.get("CMS_SITE_TITLE", "Knox County Historical Society")
# Set this to your Pages URL once you deploy, e.g.
# https://yourname.github.io/iphs400-mp2-cms/
BASE_PATH = os.environ.get("CMS_BASE_PATH", "")
