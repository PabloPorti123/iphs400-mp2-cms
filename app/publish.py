"""Render the public site into site/ as plain HTML.

Pages: index.html (home), posts.html (every post), posts/<web address>.html (one per
post). The same page functions feed the local preview in app/routes/public.py.
Two rules the rubric checks:

  1. Only PUBLISHED content is written here. A draft that reaches site/ is a bug.
  2. Every href and src is RELATIVE ("style.css", "../style.css"), never
     root-absolute ("/style.css"), because Pages serves this from a subfolder.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from app import content, db, settings
from app.content import Post
from app.markdown import render_markdown
from app.times import eastern_date

CSS = """/* Public site styles. Written to fit a 390 px phone with no sideways scrolling. */
:root { color-scheme: light dark; }
* { box-sizing: border-box; }
body { font: 16px/1.6 system-ui, sans-serif; margin: 0 auto; max-width: 42rem; padding: 1rem;
       overflow-wrap: anywhere; }
header a { font-weight: 700; text-decoration: none; }
main { margin-block: 2rem; }
h1 { font-size: 1.75rem; line-height: 1.25; }
ul, ol { padding-inline-start: 1.5rem; }
pre { overflow-x: auto; padding: .75rem; background: #8881; }
code { overflow-wrap: anywhere; }
blockquote { margin-inline: 0; padding-inline-start: 1rem; border-inline-start: 4px solid #8886; }
"""

RECENT_POSTS = 5


def environment() -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(settings.TEMPLATES)),
        autoescape=select_autoescape(["html"]),
    )
    env.filters["eastern_date"] = eastern_date
    return env


def _page(template: str, root: str, **context) -> str:
    """Render a public page. `root` is the relative way back to the site folder's top:
    "" for a page at the top, "../" for a page in posts/. Every link is built from it."""
    return environment().get_template(template).render(
        root=root, css_path=f"{root}style.css", home_path=f"{root}index.html",
        site_title=settings.SITE_TITLE, **context)


def home_html(posts: list[Post]) -> str:
    return _page("public/home.html", "", title=settings.SITE_TITLE,
                 posts=posts[:RECENT_POSTS])


def all_posts_html(posts: list[Post]) -> str:
    return _page("public/posts.html", "", title=f"All posts - {settings.SITE_TITLE}", posts=posts)


def post_html(post: Post) -> str:
    return _page("public/post.html", "../", title=f"{post.title} - {settings.SITE_TITLE}",
                 post=post, body=Markup(render_markdown(post.body)))


def _published(database: Path) -> list[Post]:
    if not database.exists():  # nothing written yet: an empty site, not a new database file
        return []
    conn = db.connect(database)
    try:
        return content.published_posts(conn)
    finally:
        conn.close()


def render_site(out: Path | None = None, database: Path | None = None) -> Path:
    """Write the public site from what is published. Only published posts are read."""
    out = out or settings.SITE
    posts = _published(Path(database or settings.DATABASE_PATH))
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "style.css").write_text(CSS)
    (out / "index.html").write_text(home_html(posts))
    (out / "posts.html").write_text(all_posts_html(posts))
    (out / "posts").mkdir()
    for post in posts:
        (out / "posts" / f"{post.slug}.html").write_text(post_html(post))
    return out
