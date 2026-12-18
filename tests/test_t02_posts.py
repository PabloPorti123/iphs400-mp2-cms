"""T02: write and publish posts. Each test names the acceptance criterion it covers.

The seam is the application factory, driven through web requests (see the spec).
"""
import re

import pytest
from fastapi.testclient import TestClient


def token(client: TestClient, path: str = "/admin/posts") -> str:
    html = client.get(path).text
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, f"no CSRF token on {path}"
    return match.group(1)


def create_post(client: TestClient, title="Monthly Meeting", body="Agenda to follow.", **extra):
    data = {"title": title, "body": body, "csrf_token": token(client, "/admin/posts/new"), **extra}
    return client.post("/admin/posts", data=data, follow_redirects=False)


def post_id_from(response) -> int:
    return int(re.search(r"/admin/posts/(\d+)", response.headers["location"]).group(1))


def edit(client: TestClient, post_id: int, **fields):
    page = client.get(f"/admin/posts/{post_id}/edit").text
    current = {
        "title": re.search(r'name="title"[^>]*value="([^"]*)"', page).group(1),
        "body": "",
    }
    data = {**current, **fields, "csrf_token": token(client, f"/admin/posts/{post_id}/edit")}
    return client.post(f"/admin/posts/{post_id}", data=data, follow_redirects=False)


def publish(client: TestClient, post_id: int):
    return client.post(f"/admin/posts/{post_id}/publish",
                       data={"csrf_token": token(client, f"/admin/posts/{post_id}/publish")},
                       follow_redirects=False)


def unpublish(client: TestClient, post_id: int):
    return client.post(f"/admin/posts/{post_id}/unpublish",
                       data={"csrf_token": token(client)}, follow_redirects=False)


def row_for(html: str, title: str) -> str:
    """The text of the list row that mentions `title`."""
    for row in re.findall(r"<tr>.*?</tr>", html, flags=re.S):
        if title in row:
            return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", row)).strip()
    raise AssertionError(f"{title!r} is not in the list")


# --- An editor or admin can create a post saved as a draft -----------------

@pytest.mark.parametrize("role,name", [("editor", "Karen"), ("admin", "Tom")])
def test_a_new_post_is_saved_as_a_draft_with_its_author(client_as, role, name):
    client = client_as(role)

    response = create_post(client, title="Spring Meeting")
    assert response.status_code in (302, 303)

    row = row_for(client.get("/admin/posts").text, "Spring Meeting")
    assert name in row
    assert "Draft" in row
    assert "Published" not in row


# --- The list shows every post with its title, author, and status ----------

def test_the_list_shows_every_post_with_title_author_and_status(client_as):
    karen, linda = client_as("editor"), client_as("editor2")
    create_post(karen, title="Karens Notice")
    published = post_id_from(create_post(linda, title="Lindas Exhibit"))
    publish(linda, published)

    html = karen.get("/admin/posts").text
    assert "Karen" in row_for(html, "Karens Notice") and "Draft" in row_for(html, "Karens Notice")
    assert "Linda" in row_for(html, "Lindas Exhibit") and "Published" in row_for(html, "Lindas Exhibit")


# --- Any editor can edit, publish, unpublish another's post; last editor is recorded

def test_another_editor_can_edit_publish_and_unpublish_and_is_recorded_as_last_editor(client_as):
    karen, linda = client_as("editor"), client_as("editor2")
    post_id = post_id_from(create_post(karen, title="Cancelled Meeting Notice"))

    assert edit(linda, post_id, body="Cancelled due to weather.").status_code in (302, 303)
    page = karen.get(f"/admin/posts/{post_id}/edit").text
    assert "Cancelled due to weather." in page
    assert re.search(r"Written by Karen\. Last edited by Linda on Jan 1, 2026, 7:00 AM", page)

    assert publish(linda, post_id).status_code in (302, 303)
    assert "Published" in row_for(karen.get("/admin/posts").text, "Cancelled Meeting Notice")

    assert unpublish(linda, post_id).status_code in (302, 303)
    assert "Draft" in row_for(karen.get("/admin/posts").text, "Cancelled Meeting Notice")


# --- The web address is made from the title --------------------------------

def test_the_web_address_is_made_from_the_title(client_as):
    client = client_as("editor")
    post_id = post_id_from(create_post(client, title="Exhibit Open This Saturday!"))

    assert 'value="exhibit-open-this-saturday"' in client.get(f"/admin/posts/{post_id}/edit").text


def test_a_duplicate_title_gets_a_numbered_web_address(client_as):
    client = client_as("editor")
    first = post_id_from(create_post(client, title="Monthly Meeting"))
    second = post_id_from(create_post(client, title="Monthly Meeting"))
    third = post_id_from(create_post(client, title="Monthly Meeting"))

    addresses = [re.search(r'id="address"[^>]*value="([^"]+)"',
                           client.get(f"/admin/posts/{i}/edit").text).group(1)
                 for i in (first, second, third)]
    assert addresses == ["monthly-meeting", "monthly-meeting-2", "monthly-meeting-3"]


# --- The web address is editable until first publish, then locked ----------

def address_of(client: TestClient, post_id: int) -> str:
    return re.search(r'id="address"[^>]*value="([^"]+)"',
                     client.get(f"/admin/posts/{post_id}/edit").text).group(1)


def test_the_web_address_can_be_changed_until_the_first_publish(client_as):
    client = client_as("editor")
    post_id = post_id_from(create_post(client, title="Awkward Title: A Study"))

    edit(client, post_id, address="Spring Study!")

    assert address_of(client, post_id) == "spring-study"


def test_the_web_address_stays_locked_after_publish_title_change_and_unpublish(client_as):
    client = client_as("editor")
    post_id = post_id_from(create_post(client, title="Founders Day"))
    publish(client, post_id)

    edit(client, post_id, title="Founders Day 2027", address="something-else")
    assert address_of(client, post_id) == "founders-day"
    assert 'name="address"' not in client.get(f"/admin/posts/{post_id}/edit").text  # not editable

    unpublish(client, post_id)
    edit(client, post_id, title="Another New Title", address="yet-another")
    assert address_of(client, post_id) == "founders-day"


# --- Publishing shows a confirmation screen --------------------------------

def test_publishing_shows_a_confirmation_with_the_private_information_reminder_and_address_lock(client_as):
    client = client_as("editor")
    post_id = post_id_from(create_post(client, title="Donor Thank You"))

    page = client.get(f"/admin/posts/{post_id}/publish").text

    assert "private information" in page.lower()
    assert "email addresses, phone numbers, and donation records" in page
    assert "donor-thank-you" in page and "will lock" in page
    # Opening the confirmation publishes nothing.
    assert "Draft" in row_for(client.get("/admin/posts").text, "Donor Thank You")


def test_cancelling_the_confirmation_leaves_the_post_a_draft(client_as):
    client = client_as("editor")
    post_id = post_id_from(create_post(client, title="Not Yet"))
    page = client.get(f"/admin/posts/{post_id}/publish").text

    cancel = re.search(r'<a href="([^"]+)">Cancel</a>', page).group(1)

    assert client.get(cancel).status_code == 200  # back to the edit screen
    assert "Draft" in row_for(client.get("/admin/posts").text, "Not Yet")


# --- Messages and navigation ------------------------------------------------

def test_each_save_publish_and_unpublish_shows_a_success_message(client_as):
    client = client_as("editor")

    created = create_post(client, title="Message Check")
    post_id = post_id_from(created)
    assert "Saved as a draft." in client.get(created.headers["location"]).text

    saved = edit(client, post_id, body="More words")
    assert "Saved." in client.get(saved.headers["location"]).text

    published = publish(client, post_id)
    assert "Published" in client.get(published.headers["location"]).text

    unpublished = unpublish(client, post_id)
    assert "Unpublished" in client.get(unpublished.headers["location"]).text


def test_a_message_is_shown_once(client_as):
    client = client_as("editor")
    created = create_post(client, title="Once Only")

    assert "Saved as a draft." in client.get(created.headers["location"]).text
    assert "Saved as a draft." not in client.get(created.headers["location"]).text


def test_a_post_without_a_title_shows_an_error_and_is_not_saved(client_as):
    client = client_as("editor")

    response = create_post(client, title="   ", body="Text with no title")

    assert response.status_code == 422
    assert 'role="alert"' in response.text and "title" in response.text.lower()
    assert "Text with no title" in response.text  # what was typed is kept
    assert "There are no posts yet." in client.get("/admin/posts").text


def test_saving_an_edit_without_a_title_shows_an_error_and_keeps_the_old_title(client_as):
    client = client_as("editor")
    post_id = post_id_from(create_post(client, title="Keep Me"))

    response = edit(client, post_id, title="")

    assert response.status_code == 422 and 'role="alert"' in response.text
    assert "Keep Me" in row_for(client.get("/admin/posts").text, "Keep Me")


def test_the_console_navigation_is_on_every_post_screen(client_as):
    client = client_as("editor")
    post_id = post_id_from(create_post(client, title="Nav Check"))
    publish_page = f"/admin/posts/{post_id}/publish"

    for path in ("/admin", "/admin/posts", "/admin/posts/new",
                 f"/admin/posts/{post_id}/edit", publish_page):
        html = client.get(path).text
        for link in ("/admin", "/admin/posts", "/admin/posts/new"):
            assert f'href="http://testserver{link}"' in html, (path, link)


def test_a_post_that_does_not_exist_is_a_404(client_as):
    client = client_as("editor")

    for path in ("/admin/posts/999/edit", "/admin/posts/999/publish"):
        assert client.get(path).status_code == 404


# --- Posts persist after a restart ------------------------------------------

def test_posts_persist_after_the_application_restarts(make_app, client_as):
    post_id = post_id_from(create_post(client_as("editor"), title="Still Here"))
    publish(client_as("editor"), post_id)

    restarted = client_as("editor2")  # a brand new application on the same database file

    row = row_for(restarted.get("/admin/posts").text, "Still Here")
    assert "Karen" in row and "Published" in row


# --- Sign-in and CSRF on every post screen ----------------------------------

POST_SCREENS = [
    ("get", "/admin/posts"), ("get", "/admin/posts/new"),
    ("get", "/admin/posts/1/edit"), ("get", "/admin/posts/1/publish"),
    ("post", "/admin/posts"), ("post", "/admin/posts/1"),
    ("post", "/admin/posts/1/publish"), ("post", "/admin/posts/1/unpublish"),
]


@pytest.mark.parametrize("method,path", POST_SCREENS)
def test_someone_not_signed_in_is_redirected_from_every_post_screen(client, method, path):
    response = getattr(client, method)(path, follow_redirects=False)

    assert response.status_code in (302, 303)
    assert response.headers["location"].endswith("/login")


@pytest.mark.parametrize("path", [
    "/admin/posts", "/admin/posts/{id}", "/admin/posts/{id}/publish", "/admin/posts/{id}/unpublish",
])
def test_every_post_form_rejects_a_request_without_a_valid_csrf_token(client_as, path):
    client = client_as("editor")
    post_id = post_id_from(create_post(client, title="Forgery Target"))
    url = path.format(id=post_id)

    for data in ({"title": "Hacked", "body": "x"},
                 {"title": "Hacked", "body": "x", "csrf_token": "forged"}):
        assert client.post(url, data=data, follow_redirects=False).status_code == 403

    row = row_for(client.get("/admin/posts").text, "Forgery Target")
    assert "Draft" in row  # nothing published, retitled, or added
    assert "Hacked" not in client.get("/admin/posts").text


# --- The seed script ----------------------------------------------------------

def test_seed_script_adds_published_posts_and_a_draft_and_can_run_twice(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    database = tmp_path / "seeded.db"
    env = {**os.environ, "CMS_DATABASE": str(database),
           "CMS_ADMIN_PASSWORD": "seed-admin-pw", "CMS_EDITOR_PASSWORD": "seed-editor-pw"}
    for _ in range(2):
        run = subprocess.run([sys.executable, str(root / "scripts" / "seed_demo.py")],
                             env=env, capture_output=True, text=True, cwd=tmp_path)
        assert run.returncode == 0, run.stdout + run.stderr

    from app.main import create_app
    client = TestClient(create_app(database=database, output=tmp_path / "site"))
    client.post("/login", data={"email": "karen@example.test", "password": "seed-editor-pw",
                                "csrf_token": token(client, "/login")})
    html = client.get("/admin/posts").text
    rows = re.findall(r"<tr>.*?</tr>", html, flags=re.S)[1:]  # skip the header row
    statuses = [re.search(r"Published|Draft", row).group(0) for row in rows]
    assert statuses.count("Published") >= 2
    assert statuses.count("Draft") >= 1
    assert len(rows) == len(set(rows)), "running the seed twice duplicated posts"


# --- Found in code review ------------------------------------------------------

def test_a_very_long_title_is_refused_with_a_message(client_as):
    client = client_as("editor")

    response = create_post(client, title="x" * 201)

    assert response.status_code == 422
    assert "200" in response.text and 'role="alert"' in response.text


def test_publishing_a_post_with_the_longest_title_keeps_the_person_signed_in(client_as):
    client = client_as("editor")
    post_id = post_id_from(create_post(client, title="Long " * 39 + "end"))  # under 200 characters

    done = publish(client, post_id)

    assert client.get(done.headers["location"]).status_code == 200  # still signed in
    assert "Published" in row_for(client.get("/admin/posts").text, "Long")


def test_a_long_web_address_is_shortened(client_as):
    client = client_as("editor")
    post_id = post_id_from(create_post(client, title="word " * 39))

    assert len(address_of(client, post_id)) <= 80
    assert not address_of(client, post_id).endswith("-")


def test_a_huge_post_number_is_a_404_not_a_crash(client_as):
    assert client_as("editor").get("/admin/posts/99999999999999999999/edit").status_code == 404


def test_saving_a_published_post_says_the_change_goes_public_at_the_next_site_update(client_as):
    client = client_as("editor")
    post_id = post_id_from(create_post(client, title="Live Post"))
    assert "Save draft" in client.get(f"/admin/posts/{post_id}/edit").text

    publish(client, post_id)
    page = client.get(f"/admin/posts/{post_id}/edit").text

    assert "Save changes" in page and "Save draft" not in page
    assert "next site update" in page
