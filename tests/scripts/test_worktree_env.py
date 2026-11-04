import pytest
from docker_gc import read_project_name
from worktree_env import main

from aegir_hotel.core.config import Settings

ARGS = [
    "--port",
    "14508",
    "--db-port",
    "17622",
    "--smtp-port",
    "18103",
    "--mail-ui-port",
    "19254",
    "--db-name",
    "feat_x_1ab",
]


@pytest.fixture
def env_file(tmp_path, monkeypatch):
    for name in (
        "JWT_SECRET",
        "AUTH_ORIGIN",
        "AUTH_ALLOW_LOCAL_HTTP",
        "DATABASE_URL",
        "PORT",
        "SMTP_PORT",
    ):
        monkeypatch.delenv(name, raising=False)
    return tmp_path / ".env"


def test_generated_env_is_accepted_by_settings(env_file):
    main([*ARGS, "--output", str(env_file)])
    settings = Settings(_env_file=env_file)
    assert settings.port == 14508
    assert settings.auth_origin == "http://localhost:14508"
    assert settings.database_url.hosts()[0]["port"] == 17622
    assert settings.smtp_port == 18103
    assert "MAILPIT_UI_PORT=19254" in env_file.read_text()
    assert settings.database_url.path == "/feat_x_1ab"
    assert len(settings.jwt_secret.get_secret_value()) >= 32
    assert read_project_name(env_file.read_text()) == "aegir-wt-feat_x_1ab"
    assert env_file.stat().st_mode & 0o777 == 0o600


def test_secrets_differ_per_worktree(tmp_path, env_file):
    other = tmp_path / "other.env"
    main([*ARGS, "--output", str(env_file)])
    main([*ARGS, "--output", str(other)])
    first, second = Settings(_env_file=env_file), Settings(_env_file=other)
    assert first.jwt_secret != second.jwt_secret
    passwords = {s.database_url.hosts()[0]["password"] for s in (first, second)}
    assert len(passwords) == 2


def test_existing_env_is_preserved(env_file):
    env_file.write_text("JWT_SECRET=manual\n")
    main([*ARGS, "--output", str(env_file)])
    assert env_file.read_text() == "JWT_SECRET=manual\n"
