from __future__ import annotations

import os

from fnd import config
from fnd.config import Settings, load_dotenv


def test_dotenv_loads_values_without_overriding_environment(tmp_path, monkeypatch):
    monkeypatch.delenv("FND_DISABLE_DOTENV", raising=False)
    monkeypatch.delenv("FND_PORT", raising=False)
    monkeypatch.delenv("FND_DOTENV_FLAG", raising=False)
    monkeypatch.setenv("FND_EXISTING_VALUE", "from-env")
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# comment\n"
        "FND_PORT=6123\n"
        "export FND_DOTENV_FLAG='yes'\n"
        "FND_EXISTING_VALUE=from-file\n"
        "not a valid line\n",
        encoding="utf-8",
    )
    loaded = load_dotenv(env_file)
    assert loaded["FND_PORT"] == "6123"
    assert loaded["FND_DOTENV_FLAG"] == "yes"
    assert "FND_EXISTING_VALUE" not in loaded
    assert os.environ["FND_EXISTING_VALUE"] == "from-env"
    os.environ.pop("FND_PORT", None)
    os.environ.pop("FND_DOTENV_FLAG", None)


def test_settings_from_env_reads_dotenv_file(tmp_path, monkeypatch):
    monkeypatch.delenv("FND_DISABLE_DOTENV", raising=False)
    monkeypatch.delenv("FND_PORT", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("FND_PORT=6124\n", encoding="utf-8")
    monkeypatch.setattr(config, "DOTENV_PATH", env_file)
    try:
        settings = Settings.from_env()
        assert settings.port == 6124
    finally:
        os.environ.pop("FND_PORT", None)


def test_dotenv_can_be_disabled(tmp_path, monkeypatch):
    monkeypatch.setenv("FND_DISABLE_DOTENV", "1")
    env_file = tmp_path / ".env"
    env_file.write_text("FND_DOTENV_DISABLED_KEY=1\n", encoding="utf-8")
    assert load_dotenv(env_file) == {}
    assert "FND_DOTENV_DISABLED_KEY" not in os.environ
