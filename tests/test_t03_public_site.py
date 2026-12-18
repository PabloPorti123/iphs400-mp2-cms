"""T03: put published posts on the public website. Each test names the acceptance
criterion it covers.

Seams (agreed in the spec): the application factory driven through web requests, and
`render_site`, the entry point behind the terminal publish command.
"""
import re
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.publish import render_site
from test_t02_posts import create_post, post_id_from, publish, unpublish

UTC = timezone.utc


class Clock:
    """A clock the test can move, so posts get different publication times."""

    def __init__(self):
        self.now = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def make_app(database, tmp_path, clock):  # replaces the fixed-clock one in conftest
    def _make():
        return create_app(database=database, output=tmp_path / "site", clock=clock,
                          sender=lambda site: None)
    return _make


@pytest.fixture
def build(database, tmp_path):
    """Run the terminal publish: returns the folder it wrote."""
    def _build():
        return render_site(tmp_path / "built", database=database)
    return _build


def publish_post(client, clock, title, body="Some words.", at=None):
    """Create and publish a post through the console; returns its id."""
    if at:
        clock.now = at
    post_id = post_id_from(create_post(client, title=title, body=body))
    publish(client, post_id)
    return post_id


def text_of(path) -> str:
    return path.read_text()


# --- Home page --------------------------------------------------------------

def test_home_page_shows_the_society_name_and_the_five_newest_posts_newest_first(
        client_as, clock, build):
    client = client_as("editor")
    start = datetime(2026, 3, 1, 15, 0, tzinfo=UTC)
    for number in range(1, 7):
        publish_post(client, clock, f"Notice Number {number}", at=start + timedelta(days=number))

    home = text_of(build() / "index.html")

    assert "Knox County Historical Society" in home
    shown = re.findall(r"Notice Number \d", home)
    assert shown == ["Notice Number 6", "Notice Number 5", "Notice Number 4",
                     "Notice Number 3", "Notice Number 2"]
    assert "Notice Number 1" not in home
    assert 'href="posts.html"' in home


# --- All posts and one page per post -----------------------------------------

def test_publish_writes_a_home_page_an_all_posts_page_and_one_page_per_post(
        client_as, clock, build):
    client = client_as("editor")
    publish_post(client, clock, "Monthly Meeting")
    publish_post(client, clock, "Monthly Meeting")  # same title, second web address
    publish_post(client, clock, "Spring Exhibit")

    site = build()

    assert (site / "index.html").is_file() and (site / "posts.html").is_file()
    assert sorted(p.name for p in (site / "posts").iterdir()) == [
        "monthly-meeting-2.html", "monthly-meeting.html", "spring-exhibit.html"]
    all_posts = text_of(site / "posts.html")
    assert all_posts.count("Monthly Meeting") == 2 and "Spring Exhibit" in all_posts
    assert 'href="posts/spring-exhibit.html"' in all_posts


def test_all_posts_page_lists_every_published_post_not_just_five(client_as, clock, build):
    client = client_as("editor")
    for number in range(1, 8):
        publish_post(client, clock, f"Older Notice {number}",
                     at=datetime(2026, 2, number, 15, 0, tzinfo=UTC))

    all_posts = text_of(build() / "posts.html")

    assert re.findall(r"Older Notice \d", all_posts) == [f"Older Notice {n}" for n in range(7, 0, -1)]


# --- A post page -------------------------------------------------------------

def test_a_post_page_shows_its_title_body_and_publication_date(client_as, clock, build):
    client = client_as("editor")
    publish_post(client, clock, "Founders Day", body="We gather at **noon**.",
                 at=datetime(2026, 5, 9, 16, 0, tzinfo=UTC))

    page = text_of(build() / "posts" / "founders-day.html")

    assert "<h1>Founders Day</h1>" in page
    assert "<strong>noon</strong>" in page
    assert "May 9, 2026" in page


def test_the_publication_date_is_in_eastern_time_for_a_post_published_late_in_the_evening(
        client_as, clock, build):
    client = client_as("editor")
    # 02:30 UTC on July 5 is 10:30 PM on July 4 in New York.
    publish_post(client, clock, "Fireworks Night", at=datetime(2026, 7, 5, 2, 30, tzinfo=UTC))
    # 04:30 UTC on Dec 1 is 11:30 PM on Nov 30 (winter time, not summer time).
    publish_post(client, clock, "Winter Social", at=datetime(2026, 12, 1, 4, 30, tzinfo=UTC))

    site = build()

    assert "July 4, 2026" in text_of(site / "posts" / "fireworks-night.html")
    assert "July 5, 2026" not in text_of(site / "posts" / "fireworks-night.html")
    assert "November 30, 2026" in text_of(site / "posts" / "winter-social.html")


def test_the_date_shown_is_the_first_publication_date_even_after_a_republish(
        client_as, clock, build):
    client = client_as("editor")
    post_id = publish_post(client, clock, "Stable Date", at=datetime(2026, 3, 2, 15, 0, tzinfo=UTC))
    unpublish(client, post_id)
    clock.now = datetime(2026, 9, 9, 15, 0, tzinfo=UTC)
    publish(client, post_id)

    assert "March 2, 2026" in text_of(build() / "posts" / "stable-date.html")


def test_nothing_nobody_asked_for_appears_no_author_category_or_comments(
        client_as, clock, build):
    client = client_as("editor")
    publish_post(client, clock, "Plain Post", body="Just words.")

    site = build()

    for page in (site / "posts" / "plain-post.html", site / "index.html", site / "posts.html"):
        html = text_of(page).lower()
        for unwanted in ("karen", "written by", "by ", "category", "uncategorized",
                         "comment", "tag", "admin", "iphs", "mini-project", "<footer"):
            assert unwanted not in html, (page.name, unwanted)


# --- Drafts never appear ------------------------------------------------------

def every_file_text(site) -> str:
    return "\n".join(p.read_text() for p in sorted(site.rglob("*")) if p.is_file())


def test_a_drafts_title_body_and_web_address_appear_nowhere_in_the_generated_files(
        client_as, clock, build):
    client = client_as("editor")
    publish_post(client, clock, "Public Notice", body="Everyone may read this.")
    post_id_from(create_post(client, title="Secret Plans Draft",
                             body="Hidden agenda about the vault."))

    site = build()
    everything = every_file_text(site)

    assert "Public Notice" in everything
    for hidden in ("Secret Plans Draft", "Hidden agenda", "secret-plans-draft"):
        assert hidden not in everything
    assert not any("secret" in str(p) for p in site.rglob("*"))


def test_unpublishing_a_post_removes_it_from_the_next_build(client_as, clock, build):
    client = client_as("editor")
    post_id = publish_post(client, clock, "Short Lived", body="Here today.")
    assert (build() / "posts" / "short-lived.html").exists()

    unpublish(client, post_id)
    site = build()

    assert not (site / "posts" / "short-lived.html").exists()
    everything = every_file_text(site)
    assert "Short Lived" not in everything and "short-lived" not in everything


def test_editing_a_published_post_without_publishing_again_still_shows_the_saved_text(
        client_as, clock, build):
    # One version per item (ADR-003): a saved edit goes out with the next build.
    from test_t02_posts import edit
    client = client_as("editor")
    post_id = publish_post(client, clock, "Changing Notice", body="Old words.")

    edit(client, post_id, body="New words.")

    page = text_of(build() / "posts" / "changing-notice.html")
    assert "New words." in page and "Old words." not in page


# --- Sanitizing -----------------------------------------------------------------

DANGEROUS = (
    "Hello <script>alert('xss')</script> world.\n\n"
    '<img src="x" onerror="alert(1)">\n\n'
    '<a href="https://example.org" onclick="steal()">a link</a>\n\n'
    "[bad link](javascript:alert(2))\n\n"
    "![a photo](https://example.org/photo.png)\n\n"
    '<p onmouseover="evil()">hover</p>'
)


def test_a_script_tag_and_an_onerror_attribute_are_published_with_neither_and_images_are_removed(
        client_as, clock, build):
    client = client_as("editor")
    publish_post(client, clock, "Risky Post", body=DANGEROUS)

    page = text_of(build() / "posts" / "risky-post.html")
    lowered = page.lower()

    assert "<script" not in lowered and "alert('xss')" not in lowered and "alert(1)" not in lowered
    assert "onerror" not in lowered and "onclick" not in lowered and "onmouseover" not in lowered
    assert "<img" not in lowered and "photo.png" not in lowered
    assert 'href="javascript' not in lowered  # the bad link is plain text, never a link
    assert "<p></p>" not in page  # the removed image leaves no empty paragraph
    assert "Hello" in page and "world." in page and "a link" in page  # the safe text stays


def test_ordinary_markdown_formatting_survives_sanitizing(client_as, clock, build):
    client = client_as("editor")
    publish_post(client, clock, "Formatted", body=(
        "## Agenda\n\n- Minutes\n- *Treasurer's* report\n\n"
        "1. One\n2. Two\n\n> A quote\n\n[the society](https://example.org/about)"))

    page = text_of(build() / "posts" / "formatted.html")

    for expected in ("<h2>Agenda</h2>", "<ul>", "<li>Minutes</li>", "<em>Treasurer", "<ol>",
                     "<blockquote>", 'href="https://example.org/about"'):
        assert expected in page, expected


def test_a_link_written_with_a_root_absolute_address_is_not_published(client_as, clock, build):
    client = client_as("editor")
    publish_post(client, clock, "Root Link", body="[home](/index.html) and [site](//example.org)")

    page = text_of(build() / "posts" / "root-link.html")

    assert 'href="/' not in page


# --- Relative paths ---------------------------------------------------------------

def test_every_link_and_stylesheet_is_relative_and_resolves_from_every_page(
        client_as, clock, build):
    client = client_as("editor")
    publish_post(client, clock, "First Notice", body="[external](https://example.org/x)")
    publish_post(client, clock, "Second Notice")

    site = build()
    pages = sorted(site.rglob("*.html"))
    assert len(pages) == 4  # home, all posts, two posts

    for page in pages:
        for target in re.findall(r'(?:href|src)="([^"]*)"', text_of(page)):
            if target.startswith("https://example.org"):  # written by the author, not ours
                continue
            assert not target.startswith(("/", "http:", "https:", "//")), (page.name, target)
            assert (page.parent / target).resolve().is_file(), (page.name, target)


# --- The local public preview -------------------------------------------------------

def test_the_local_preview_serves_the_same_published_content_and_no_drafts(
        client_as, clock, build, make_app):
    editor = client_as("editor")
    publish_post(editor, clock, "Open To All", body="Come along.")
    post_id_from(create_post(editor, title="Not Ready Draft", body="Unfinished."))
    site = build()
    visitor = TestClient(make_app())  # nobody signed in

    for url, file in (("/", "index.html"), ("/index.html", "index.html"),
                      ("/posts.html", "posts.html"),
                      ("/posts/open-to-all.html", "posts/open-to-all.html"),
                      ("/style.css", "style.css")):
        response = visitor.get(url)
        assert response.status_code == 200, url
        assert response.text == text_of(site / file), url

    assert "Not Ready Draft" not in visitor.get("/").text
    assert visitor.get("/posts/not-ready-draft.html").status_code == 404
    assert visitor.get("/posts/never-existed.html").status_code == 404


def test_the_preview_follows_unpublishing_straight_away(client_as, clock, make_app):
    editor = client_as("editor")
    post_id = publish_post(editor, clock, "Briefly Public")
    visitor = TestClient(make_app())
    assert visitor.get("/posts/briefly-public.html").status_code == 200

    unpublish(editor, post_id)

    assert visitor.get("/posts/briefly-public.html").status_code == 404
    assert "Briefly Public" not in visitor.get("/").text


# --- The terminal publish command -----------------------------------------------------

def test_the_terminal_publish_command_writes_the_site_from_the_database(
        client_as, clock, database, tmp_path, monkeypatch, capsys):
    from app import cli, settings
    publish_post(client_as("editor"), clock, "Via Terminal")
    post_id_from(create_post(client_as("editor"), title="Terminal Draft"))
    monkeypatch.setattr(settings, "DATABASE_PATH", database)
    monkeypatch.setattr(settings, "SITE", tmp_path / "terminal-site")

    assert cli.main(["publish"]) == 0

    site = tmp_path / "terminal-site"
    assert (site / "index.html").is_file() and (site / "posts.html").is_file()
    assert (site / "posts" / "via-terminal.html").is_file()
    assert not (site / "posts" / "terminal-draft.html").exists()


def test_publishing_with_no_database_yet_writes_an_empty_site_and_creates_no_database(tmp_path):
    missing = tmp_path / "never-made.db"

    site = render_site(tmp_path / "site", database=missing)

    assert "Nothing published yet." in text_of(site / "index.html")
    assert not missing.exists()
