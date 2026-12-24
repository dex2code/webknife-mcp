"""AppConfig: config.toml → строгая валидация (R4, FR-005, FR-007).

Чтение — `tomllib` (стандартная библиотека); валидация — Pydantic-модель с
`extra="forbid"`: неизвестные ключи и секции отклоняются с указанием имени.
Ограничения: `data-model.md §1`; контракт `contracts/config-toml.md`.
Секреты в `config.toml` запрещены (FR-006) — их проверка не кодовая
(ревью/секрет-скан, SC-003).
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

CONFIG_FILENAME = "config.toml"


class ServerConfig(BaseModel):
    """Секция `[server]`: адрес и порт MCP-сервера.

    Поля — `data-model.md §1`: `AppConfig.server.host` (str, непустой,
    дефолт "127.0.0.1"), `AppConfig.server.port` (int, 1–65535, дефолт 8000).
    """

    model_config = ConfigDict(extra="forbid")

    host: str = Field(
        default="127.0.0.1",
        min_length=1,
        description="Хост сервера (используется в allowed_hosts).",
    )
    port: int = Field(
        default=8000,
        ge=1,
        le=65535,
        description="Порт MCP-сервера (1–65535).",
    )


class AppConfig(BaseModel):
    """Конфигурация приложения (`config.toml`), строгая: неизвестные ключи отклоняются."""

    model_config = ConfigDict(extra="forbid")

    server: ServerConfig = Field(default_factory=ServerConfig)


class ConfigError(Exception):
    """Ошибка загрузки/валидации `config.toml` (FR-007).

    Сообщение человекочитаемое, называет файл/ключ; стек-трейс пользователю
    не показывается (контракт `contracts/cli-entrypoints.md`).
    """


def load_config(path: Path | None = None) -> AppConfig:
    """Загрузить и провалидировать `config.toml`.

    Args:
        path: путь к файлу; по умолчанию — `config.toml` в текущем каталоге
            (корень репозитория при запуске из корня).

    Raises:
        ConfigError: файл отсутствует, невалидный TOML или невалидное
            значение (сообщение называет файл/ключ и тип/диапазон).
    """
    config_path = path if path is not None else Path(CONFIG_FILENAME)
    if not config_path.is_file():
        raise ConfigError(f"{CONFIG_FILENAME} не найден: {config_path.resolve()}")
    try:
        raw = tomllib.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"{config_path}: невалидный TOML: {exc}") from exc
    try:
        return AppConfig.model_validate(raw)
    except ValidationError as exc:
        raise ConfigError(_format_validation_error(config_path, exc)) from exc


def _format_validation_error(path: Path, exc: ValidationError) -> str:
    """Человекочитаемое сообщение: имя ключа (путь) + ожидаемый тип/диапазон.

    Значения (`input`) не включаются — сообщение не должно раскрывать
    содержимое конфига сверх имён ключей.
    """
    lines = [f"{path}: невалидная конфигурация:"]
    for err in exc.errors(include_url=False, include_input=False):
        loc = ".".join(str(part) for part in err["loc"]) or "<корень>"
        lines.append(f"  - {loc}: {err['msg']}")
    return "\n".join(lines)


__all__ = ["AppConfig", "ConfigError", "ServerConfig", "load_config"]
