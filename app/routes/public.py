"""The local public preview: the same pages `cms publish` writes, from what is published now.

It reads the same published posts and uses the same page functions as the build, so what
it shows is what visitors will see after the next site update. Nothing here needs sign-in.
"""
from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse, Response

from app import content, publish
from app.web import get_db

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
@router.get("/index.html", response_class=HTMLResponse, include_in_schema=False)
def home(conn: sqlite3.Connection = Depends(get_db)):
    return publish.home_html(content.published_posts(conn))


@router.get("/posts.html", response_class=HTMLResponse)
def all_posts(conn: sqlite3.Connection = Depends(get_db)):
    return publish.all_posts_html(content.published_posts(conn))


@router.get("/posts/{slug}.html", response_class=HTMLResponse)
def post_page(slug: str, conn: sqlite3.Connection = Depends(get_db)):
    for post in content.published_posts(conn):
        if post.slug == slug:
            return publish.post_html(post)
    raise HTTPException(status_code=404, detail="There is no such post.")


@router.get("/style.css")
def stylesheet():
    return Response(publish.CSS, media_type="text/css")
