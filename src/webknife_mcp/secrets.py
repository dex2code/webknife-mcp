"""Secrets: переменные окружения (`.env`) — обязательные, без дефолтов (R5, FR-006, FR-007).

`pydantic-settings`: `env_file=".env"`, `env_prefix="WEBKNIFE_MCP_"`.
Ограничения: `data-model.md §2` (`Secrets.WEBKNIFE_MCP_AUTH_TOKEN`);
контракт `contracts/secrets-env.md`.

Запреты (конституция V): секреты никогда не попадают в код, коммиты и логи;
значение токена не включается в сообщения об ошибках — в сообщении только
имя переменной (гарантируется `include_input=False` при форматировании).
"""

from __future__ import annotations

from pydantic import ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_PREFIX = "WEBKNIFE_MCP_"
#: Плейсхолдер из `.env.example` — подстановка запрещена (US3-4).
PLACEHOLDER = "change-me"


class Secrets(BaseSettings):
    """Секреты сервера.

    Поле `auth_token` ↔ переменная `WEBKNIFE_MCP_AUTH_TOKEN` (через
    `env_prefix`); обязательное, БЕЗ дефолта — `data-model.md §2`.
    """

    model_config = SettingsConfigDict(env_file=".env", env_prefix=ENV_PREFIX)

    auth_token: str

    @field_validator("auth_token")
    @classmethod
    def _validate_auth_token(cls, value: str) -> str:
        """Непустое значение, отличное от плейсхолдера шаблона."""
        if not value.strip():
            raise ValueError("пустое значение недопустимо")
        if value == PLACEHOLDER:
            raise ValueError(
                "значение равно плейсхолдеру из .env.example; "
                "подставьте реальный токен (напр. openssl rand -hex 32)"
            )
        return value


class SecretsError(Exception):
    """Ошибка загрузки/валидации секретов (FR-007).

    Сообщение называет имя переменной; значение секрета не включается
    (контракт `contracts/secrets-env.md`, «Запреты»).
    """


def load_secrets() -> Secrets:
    """Загрузить секреты из переменных окружения (`.env`).

    Raises:
        SecretsError: обязательная переменная отсутствует, пуста или равна
            плейсхолдеру — сообщение называет переменную (`WEBKNIFE_MCP_AUTH_TOKEN`).
    """
    try:
        return Secrets()
    except ValidationError as exc:
        raise SecretsError(_format_validation_error(exc)) from exc


def _format_validation_error(exc: ValidationError) -> str:
    """Человекочитаемое сообщение: только имя переменной, никогда — значение.

    `include_input=False` исключает значения из ошибок; для отсутствующей
    переменной сообщается именно имя (дефолты запрещены, US3-4).
    """
    lines = ["Ошибка конфигурации секретов:"]
    for err in exc.errors(include_url=False, include_input=False):
        field = ".".join(str(part) for part in err["loc"]) or "<корень>"
        env_name = ENV_PREFIX + field.upper()
        if err["type"] == "missing":
            lines.append(
                f"  - {env_name}: обязательная переменная не установлена (дефолты запрещены)"
            )
        else:
            # Убираем служебный префикс pydantic — сообщение только по делу.
            msg = str(err["msg"]).removeprefix("Value error, ")
            lines.append(f"  - {env_name}: {msg}")
    return "\n".join(lines)


__all__ = ["ENV_PREFIX", "PLACEHOLDER", "Secrets", "SecretsError", "load_secrets"]
