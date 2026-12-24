"""Юнит-тесты Secrets (T010, RED).

Ограничения: `data-model.md §2` `Secrets.WEBKNIFE_MCP_AUTH_TOKEN`;
контракт `contracts/secrets-env.md` («Загрузка», «Запреты»).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from webknife_mcp.secrets import SecretsError, load_secrets

ENV_VAR = "WEBKNIFE_MCP_AUTH_TOKEN"


@pytest.fixture
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    """Изолированный CWD (нет .env) и удалённая переменная под тестом."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv(ENV_VAR, raising=False)
    return monkeypatch


def test_missing_token_error_names_variable(isolated_env: pytest.MonkeyPatch) -> None:
    with pytest.raises(SecretsError) as exc_info:
        load_secrets()
    assert ENV_VAR in str(exc_info.value)


def test_empty_token_rejected(isolated_env: pytest.MonkeyPatch) -> None:
    isolated_env.setenv(ENV_VAR, "")
    with pytest.raises(SecretsError) as exc_info:
        load_secrets()
    assert ENV_VAR in str(exc_info.value)


def test_placeholder_token_rejected(isolated_env: pytest.MonkeyPatch) -> None:
    isolated_env.setenv(ENV_VAR, "change-me")
    with pytest.raises(SecretsError) as exc_info:
        load_secrets()
    message = str(exc_info.value)
    assert ENV_VAR in message
    # Контракт secrets-env.md «Запреты»: в сообщении только имя переменной,
    # значение (входные данные) не включается.
    assert "change-me" not in message


def test_error_message_never_contains_token_value(
    isolated_env: pytest.MonkeyPatch,
) -> None:
    # Плейсхолдер — единственное «секретоподобное» падающее значение, доступное
    # для проверки: сообщение не должно содержать само значение.
    isolated_env.setenv(ENV_VAR, "change-me")
    with pytest.raises(SecretsError) as exc_info:
        load_secrets()
    assert "change-me" not in str(exc_info.value)


def test_valid_token_ok(isolated_env: pytest.MonkeyPatch) -> None:
    token = "a" * 32
    isolated_env.setenv(ENV_VAR, token)
    secrets = load_secrets()
    assert secrets.auth_token == token


def test_env_file_is_read(isolated_env: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # R5: секреты читаются из переменных окружения; .env загружается
    # pydantic-settings (контракт secrets-env.md, «Загрузка»).
    (tmp_path / ".env").write_text(f"{ENV_VAR}=from-env-file\n", encoding="utf-8")
    secrets = load_secrets()
    assert secrets.auth_token == "from-env-file"
