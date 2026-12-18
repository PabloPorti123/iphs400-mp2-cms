"""Posts: list, write, edit, publish (after a confirmation), unpublish."""
from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

from app import content
from app.accounts import User
from app.content import Post, PostError
from app.web import flash, get_db, render, require_user, verify_csrf

# require_user comes first, so a stranger is sent to sign in before anything else is checked.
router = APIRouter(prefix="/admin/posts", dependencies=[Depends(require_user)])


def _found(conn: sqlite3.Connection, post_id: int) -> Post:
    post = content.get_post(conn, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="That post does not exist.")
    return post


def _go(request: Request, route: str, **params) -> RedirectResponse:
    return RedirectResponse(request.url_for(route, **params), status_code=303)


def _form(request: Request, user: User, post: Post | None, *, error: str | None = None,
          values: dict | None = None, status_code: int = 200):
    return render(request, "admin/post_form.html", status_code=status_code,
                  title="Edit post" if post else "New post", user=user, post=post,
                  error=error, values=values or {})


@router.get("", name="posts_list")
def posts_list(request: Request, user: User = Depends(require_user),
               conn: sqlite3.Connection = Depends(get_db)):
    return render(request, "admin/posts.html", title="Posts", user=user,
                  posts=content.list_posts(conn))


@router.get("/new", name="post_new")
def post_new(request: Request, user: User = Depends(require_user)):
    return _form(request, user, None)


@router.post("", name="post_create", dependencies=[Depends(verify_csrf)])
def post_create(request: Request, title: str = Form(""), body: str = Form(""),
                address: str = Form(""), user: User = Depends(require_user),
                conn: sqlite3.Connection = Depends(get_db)):
    try:
        post = content.create_post(conn, user.id, title, body, address, request.app.state.clock())
    except PostError as problem:
        return _form(request, user, None, error=str(problem), status_code=422,
                     values={"title": title, "body": body, "address": address})
    flash(request, "success", "Saved as a draft.")
    return _go(request, "post_edit", post_id=post.id)


@router.get("/{post_id}/edit", name="post_edit")
def post_edit(request: Request, post_id: int, user: User = Depends(require_user),
              conn: sqlite3.Connection = Depends(get_db)):
    return _form(request, user, _found(conn, post_id))


@router.post("/{post_id}", name="post_save", dependencies=[Depends(verify_csrf)])
def post_save(request: Request, post_id: int, title: str = Form(""), body: str = Form(""),
              address: str = Form(""), user: User = Depends(require_user),
              conn: sqlite3.Connection = Depends(get_db)):
    post = _found(conn, post_id)
    try:
        content.update_post(conn, post, user.id, title, body, address, request.app.state.clock())
    except PostError as problem:
        return _form(request, user, post, error=str(problem), status_code=422,
                     values={"title": title, "body": body, "address": address})
    flash(request, "success", "Saved.")
    return _go(request, "post_edit", post_id=post.id)


@router.get("/{post_id}/publish", name="post_publish_form")
def post_publish_form(request: Request, post_id: int, user: User = Depends(require_user),
                      conn: sqlite3.Connection = Depends(get_db)):
    post = _found(conn, post_id)
    if post.is_published:
        flash(request, "error", "That post is already published.")
        return _go(request, "posts_list")
    return render(request, "admin/post_publish.html", title="Publish post", user=user, post=post)


@router.post("/{post_id}/publish", name="post_publish", dependencies=[Depends(verify_csrf)])
def post_publish(request: Request, post_id: int, conn: sqlite3.Connection = Depends(get_db)):
    post = _found(conn, post_id)
    if post.is_published:
        flash(request, "error", "That post is already published.")
    else:
        content.publish(conn, post, request.app.state.clock())
        flash(request, "success", "Published. Visitors see it after the next site update.")
    return _go(request, "posts_list")


@router.post("/{post_id}/unpublish", name="post_unpublish", dependencies=[Depends(verify_csrf)])
def post_unpublish(request: Request, post_id: int, conn: sqlite3.Connection = Depends(get_db)):
    post = _found(conn, post_id)
    if not post.is_published:
        flash(request, "error", "That post is already a draft.")
    else:
        content.unpublish(conn, post)
        flash(request, "success", "Unpublished. It is a draft again.")
    return _go(request, "posts_list")
