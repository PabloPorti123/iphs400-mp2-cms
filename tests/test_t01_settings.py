"""T01: settings come from the local environment file, and real variables win."""
from app.settings import load_env_file


def test_settings_load_from_env_file_without_new_dependency(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# a comment\n"
        "\n"
        "CMS_SITE_TITLE=Knox County Historical Society\n"
        'CMS_SECRET_KEY="quoted value"\n'
        "export CMS_BASE_PATH=https://example.test/x/\n"
    )
    environ: dict[str, str] = {}

    load_env_file(env_file, environ)

    assert environ["CMS_SITE_TITLE"] == "Knox County Historical Society"
    assert environ["CMS_SECRET_KEY"] == "quoted value"
    assert environ["CMS_BASE_PATH"] == "https://example.test/x/"


def test_real_environment_variables_beat_the_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("CMS_SITE_TITLE=From the file\nCMS_DATABASE=file.db\n")
    environ = {"CMS_SITE_TITLE": "From the shell"}

    load_env_file(env_file, environ)

    assert environ["CMS_SITE_TITLE"] == "From the shell"
    assert environ["CMS_DATABASE"] == "file.db"


def test_a_missing_env_file_is_not_an_error(tmp_path):
    environ: dict[str, str] = {}
    load_env_file(tmp_path / "nope.env", environ)
    assert environ == {}


def test_session_key_is_random_unless_a_real_one_is_set():
    from app.settings import resolve_secret_key

    real = resolve_secret_key("a-long-random-value-chosen-by-the-owner")
    assert real == "a-long-random-value-chosen-by-the-owner"
    # Unset, empty, or the public placeholder from .env.example must never be used to sign sessions.
    for unsafe in (None, "", "change-me-to-a-long-random-string", "dev-only-not-for-production"):
        key = resolve_secret_key(unsafe)
        assert key not in (unsafe, "")
        assert len(key) >= 32
        assert key != resolve_secret_key(unsafe)  # fresh each time
