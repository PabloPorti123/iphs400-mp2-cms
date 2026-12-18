#!/usr/bin/env python3
"""Create demo data so a grader (and you) can use the CMS immediately.

    uv run python scripts/seed_demo.py

T01 creates the accounts. Running it twice is safe. As you build content types,
extend this so it creates:
  - Tom (admin), Karen and Linda (editors); passwords read from .env, never hard-coded
  - a few posts and pages, at least one draft and one published

The rubric expects this to run clean on a fresh clone with .env.example values
(item E4), because the database itself is never committed.
"""
from __future__ import annotations

import os
import sys

from app import settings
from app.accounts import seed_demo_users


def main() -> int:
    admin_pw = os.environ.get("CMS_ADMIN_PASSWORD")
    editor_pw = os.environ.get("CMS_EDITOR_PASSWORD")
    if not admin_pw or not editor_pw:
        print("Set CMS_ADMIN_PASSWORD and CMS_EDITOR_PASSWORD in .env "
              "(copy .env.example).")
        return 1

    seed_demo_users(settings.DATABASE_PATH, admin_pw, editor_pw)
    print(f"Accounts ready in {settings.DATABASE_PATH}: Tom (admin), Karen and Linda (editors).")
    # TODO (later tickets): the four pages and the demo posts.
    return 0


if __name__ == "__main__":
    sys.exit(main())
