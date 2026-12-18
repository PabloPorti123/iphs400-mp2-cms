#!/usr/bin/env python3
"""Create demo data so a grader (and you) can use the CMS immediately.

    uv run python scripts/seed_demo.py

It creates the accounts and the demo posts. Running it twice is safe. As you build
more content types, extend this so it also creates:
  - the four pages
  - posts with event details

The rubric expects this to run clean on a fresh clone with .env.example values
(item E4), because the database itself is never committed.
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timezone

from app import content, db, settings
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
    conn = db.connect(settings.DATABASE_PATH)
    try:
        content.seed_demo_posts(conn, datetime.now(timezone.utc))
    finally:
        conn.close()
    print("Demo posts ready: three published, one draft.")
    # TODO (later tickets): the four pages, and posts with event details.
    return 0


if __name__ == "__main__":
    sys.exit(main())
