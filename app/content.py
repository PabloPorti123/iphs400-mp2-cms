"""Content rules for posts: web addresses, drafts, publishing.

Everything here takes an open connection and the current time, so it is the same
code whether a request or the seed script calls it.
"""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime


MAX_TITLE = 200
MAX_ADDRESS = 80  # keeps the file name written for the public site well under filesystem limits


class PostError(ValueError):
    """A problem the person can fix, worded for them."""


@dataclass(frozen=True)
class Post:
    id: int
    title: str
    slug: str
    body: str
    status: str
    author_id: int
    author_name: str
    last_edited_by_name: str
    created_at: str
    updated_at: str
    first_published_at: str | None

    @property
    def is_published(self) -> bool:
        return self.status == "published"

    @property
    def address_locked(self) -> bool:
        """Locked from the first publish onwards, even when unpublished."""
        return self.first_published_at is not None


_SELECT = """
    SELECT p.*, a.display_name AS author_name, e.display_name AS last_edited_by_name
    FROM posts p
    JOIN users a ON a.id = p.author_id
    JOIN users e ON e.id = p.last_edited_by
"""


def _post(row: sqlite3.Row) -> Post:
    return Post(row["id"], row["title"], row["slug"], row["body"], row["status"],
                row["author_id"], row["author_name"], row["last_edited_by_name"],
                row["created_at"], row["updated_at"], row["first_published_at"])


def _stamp(now: datetime) -> str:
    return now.isoformat(timespec="seconds")


def slugify(text: str) -> str:
    """Lowercase, punctuation removed, spaces become hyphens."""
    words = re.sub(r"[^a-z0-9\s-]", "", text.lower())
    return re.sub(r"[\s-]+", "-", words).strip("-")[:MAX_ADDRESS].rstrip("-")


def _unique_slug(conn: sqlite3.Connection, wanted: str, own_id: int | None = None) -> str:
    candidate, number = wanted, 1
    while conn.execute("SELECT 1 FROM posts WHERE slug = ? AND id IS NOT ?",
                       (candidate, own_id)).fetchone():
        number += 1
        candidate = f"{wanted}-{number}"
    return candidate


def _clean_title(title: str) -> str:
    title = title.strip()
    if not title:
        raise PostError("Please give the post a title.")
    if len(title) > MAX_TITLE:
        raise PostError(f"Please shorten the title to {MAX_TITLE} characters or fewer.")
    return title


def list_posts(conn: sqlite3.Connection) -> list[Post]:
    rows = conn.execute(_SELECT + " ORDER BY p.updated_at DESC, p.id DESC").fetchall()
    return [_post(r) for r in rows]


def published_posts(conn: sqlite3.Connection) -> list[Post]:
    """What visitors may see: published posts, newest first by first publication."""
    rows = conn.execute(_SELECT + " WHERE p.status = 'published'"
                        " ORDER BY p.first_published_at DESC, p.id DESC").fetchall()
    return [_post(r) for r in rows]


def get_post(conn: sqlite3.Connection, post_id: int) -> Post | None:
    try:
        row = conn.execute(_SELECT + " WHERE p.id = ?", (post_id,)).fetchone()
    except OverflowError:  # a number too big for SQLite cannot be a post
        return None
    return _post(row) if row else None


def create_post(conn: sqlite3.Connection, author_id: int, title: str, body: str,
                address: str, now: datetime) -> Post:
    title = _clean_title(title)
    wanted = slugify(address) or slugify(title) or "post"
    while True:
        try:
            cursor = conn.execute(
                "INSERT INTO posts (title, slug, body, author_id, last_edited_by, created_at,"
                " updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (title, _unique_slug(conn, wanted), body, author_id, author_id,
                 _stamp(now), _stamp(now)),
            )
            break
        except sqlite3.IntegrityError:  # someone took that address a moment ago: pick again
            continue
    conn.commit()
    return get_post(conn, cursor.lastrowid)


def update_post(conn: sqlite3.Connection, post: Post, editor_id: int, title: str,
                body: str, address: str, now: datetime) -> Post:
    title = _clean_title(title)
    slug = post.slug
    if not post.address_locked:  # after first publish the address is never touched
        slug = _unique_slug(conn, slugify(address) or slugify(title) or "post", post.id)
    conn.execute(
        "UPDATE posts SET title = ?, body = ?, last_edited_by = ?, updated_at = ?,"
        " slug = CASE WHEN first_published_at IS NULL THEN ? ELSE slug END"
        " WHERE id = ?",
        (title, body, editor_id, _stamp(now), slug, post.id),
    )
    conn.commit()
    return get_post(conn, post.id)


def publish(conn: sqlite3.Connection, post: Post, now: datetime) -> None:
    conn.execute(
        "UPDATE posts SET status = 'published',"
        " first_published_at = COALESCE(first_published_at, ?) WHERE id = ?",
        (_stamp(now), post.id),
    )
    conn.commit()


def unpublish(conn: sqlite3.Connection, post: Post) -> None:
    conn.execute("UPDATE posts SET status = 'draft' WHERE id = ?", (post.id,))
    conn.commit()


DEMO_POSTS = (
    # (author email, title, body, published?)
    ("karen@example.test", "Monthly Meeting",
     "Our next meeting is in the reading room.\n\n- Minutes\n- Treasurer's report\n- Spring exhibit",
     True),
    ("linda@example.test", "Spring Exhibit: Knox County in Photographs",
     "Photographs from the society's collection are on display.", True),
    ("tom@example.test", "The Mill on Cedar Creek",
     "A longer research piece on the mill and the families who worked it.", True),
    ("linda@example.test", "Volunteer Day Reminder",
     "Draft: still deciding on the date.", False),
)


def seed_demo_posts(conn: sqlite3.Connection, now: datetime) -> None:
    """Add the demo posts. Safe to run twice: a post whose title already exists is skipped."""
    for email, title, body, published in DEMO_POSTS:
        if conn.execute("SELECT 1 FROM posts WHERE title = ?", (title,)).fetchone():
            continue
        author = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        post = create_post(conn, author["id"], title, body, "", now)
        if published:
            publish(conn, post, now)
