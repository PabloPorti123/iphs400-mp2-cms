"""Turn a post's Markdown into safe HTML. One routine, used everywhere a body is shown
(the public site now, the preview later), so what an editor previews is what visitors get.

Writers may use plain HTML as well as Markdown, so the HTML is cleaned afterwards:
only the tags below survive, scripts and event attributes such as `onerror` are
removed, and images are dropped until photo uploads exist.
"""
from __future__ import annotations

import re

import nh3
from markdown_it import MarkdownIt

_parser = MarkdownIt("commonmark", {"html": True})

TAGS = {"p", "br", "hr", "h1", "h2", "h3", "h4", "h5", "h6", "strong", "em", "code", "pre",
        "blockquote", "ul", "ol", "li", "a"}
ATTRIBUTES = {"a": {"href", "title"}}
URL_SCHEMES = {"http", "https", "mailto"}


def _attribute_filter(tag: str, attribute: str, value: str) -> str | None:
    # The public site uses relative paths only: a link that starts with "/" would point
    # at the wrong place once the site lives in a Pages subfolder, so it is dropped.
    if attribute == "href" and value.lstrip().startswith("/"):
        return None
    return value


def render_markdown(text: str) -> str:
    clean = nh3.clean(_parser.render(text), tags=TAGS, attributes=ATTRIBUTES,
                      url_schemes=URL_SCHEMES, attribute_filter=_attribute_filter)
    return re.sub(r"<p>\s*</p>\n?", "", clean)  # a paragraph that held only an image
