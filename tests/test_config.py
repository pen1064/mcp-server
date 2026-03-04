import pytest

from src.app.config import load_config


def test_load_config_defaults(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("PG_STATEMENT_TIMEOUT_MS", raising=False)
    cfg = load_config()
    assert cfg.github_api_base == "https://api.github.com"
    assert cfg.pg_statement_timeout_ms == 15000


def test_load_config_reads_environment(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", " token ")
    monkeypatch.setenv("PG_STATEMENT_TIMEOUT_MS", "123")
    monkeypatch.setenv("PG_MAX_ROWS", "456")
    cfg = load_config()
    assert cfg.github_token == "token"
    assert cfg.pg_statement_timeout_ms == 123
    assert cfg.pg_max_rows == 456


def test_load_config_loads_dotenv_file(monkeypatch):
    called = {}

    def fake_load_dotenv(*, dotenv_path, override):
        called["dotenv_path"] = str(dotenv_path)
        called["override"] = override
        return True

    monkeypatch.setattr("src.app.config.load_dotenv", fake_load_dotenv)
    monkeypatch.setattr("pathlib.Path.exists", lambda _: True)

    load_config()

    assert called["dotenv_path"].endswith(".env")
    assert called["override"] is False


def test_load_config_rejects_invalid_int(monkeypatch):
    monkeypatch.setenv("PG_MAX_ROWS", "abc")
    with pytest.raises(ValueError, match="PG_MAX_ROWS"):
        load_config()
