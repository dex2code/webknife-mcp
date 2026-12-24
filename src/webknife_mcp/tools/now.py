"""Tool `now`: текущие дата и время сервера (002-now-tool, FR-001–FR-004).

Первый реальный инструмент мультитула. Добавлен по документированному
паттерну 001 (`contracts/tool-module.md`): модуль + одна строка реестра
(SC-002). Модуль самодостаточен: импорты только stdlib/pydantic/fastmcp
(инвариант изоляции 001, FR-003). Бизнес-логика (`current_time`) — чистая
функция, тестируемая без MCP-слоя (конституция IV).

Ограничения: `data-model.md §1–3`; контракт `contracts/now-tool.md`;
research.md R1–R8.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastmcp import FastMCP
from pydantic import BaseModel, Field

TOOL_NAME = "now"

#: Текст контракта (`contracts/now-tool.md`, «Имя и описание»): UTC —
#: первичный формат; local — время и зона сервера; таймзона не задана →
#: local совпадает с utc (FR-006, SC-005). Пишется намеренно (конституция II).
NOW_DESCRIPTION = (
    "Текущие дата и время на сервере. Не принимает аргументов. "
    "Ответ содержит два поля: utc — текущий момент в UTC, ISO 8601 с "
    "суффиксом Z (пример: 2026-12-24T12:30:00Z) — первичный формат; "
    "local — локальное время сервера: datetime (ISO 8601 с числовым "
    "offset, пример: 2026-12-24T15:30:00+03:00) и timezone (IANA-имя "
    "зоны сервера, пример: Europe/Moscow). Если таймзона сервера не "
    "задана (переменная окружения TZ), local совпадает с utc "
    "(timezone — UTC)."
)


class NowLocal(BaseModel):
    """Локальное время сервера (`data-model.md §2` NowLocal)."""

    datetime: str = Field(
        description="Локальное время в ISO 8601 с числовым offset.",
    )
    timezone: str = Field(
        description="IANA-имя таймзоны сервера.",
    )


class NowResult(BaseModel):
    """Ответ инструмента `now` (`data-model.md §1` NowResult)."""

    utc: str = Field(
        description="Текущий момент в UTC, ISO 8601 с суффиксом Z.",
    )
    local: NowLocal = Field(
        description="Локальное время сервера: datetime и timezone.",
    )


def _resolve_zone(tz_name: str) -> ZoneInfo:
    """Разрешить IANA-зону; невалидное имя → `ValueError` с сообщением контракта.

    Мисконфигурация не должна молча возвращать неверное время
    (research.md R2). Формулировка — точно по контракту
    `contracts/now-tool.md` («Ошибки»); FastMCP преобразует исключение
    в результат `tools/call` с `isError: true` (research.md R7,
    конституция II — стек-трейс клиенту не утекает).

    Raises:
        ValueError: `tz_name` не разрешается в зону (`TZ` задана, но
            невалидна; `data-model.md §3` `ServerTimezone`).
    """
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"невалидная таймзона сервера (TZ): {tz_name!r}") from exc


def current_time(tz_name: str | None, *, moment: datetime | None = None) -> NowResult:
    """Отрендерить текущий момент в UTC и в таймзоне сервера.

    Единый момент на весь ответ (research.md R6): `utc` и
    `local.datetime` — один инстант; точность до секунд (микросекунды
    обнуляются).

    Args:
        tz_name: IANA-имя таймзоны сервера (переменная окружения `TZ`);
            `None` — таймзона не задана: `local` совпадает с `utc`
            (`timezone` = `UTC`; FR-005, `data-model.md §3` `ServerTimezone`).
        moment: момент вызова; по умолчанию — системные часы.

    Returns:
        `NowResult`: `utc` (ISO 8601 + `Z`) и `local` (`datetime` с
        числовым offset + IANA `timezone`).
    """
    instant = moment if moment is not None else datetime.now(UTC)
    instant = instant.astimezone(UTC).replace(microsecond=0)
    zone = _resolve_zone(tz_name) if tz_name is not None else ZoneInfo("UTC")
    local = instant.astimezone(zone)
    return NowResult(
        utc=instant.isoformat().replace("+00:00", "Z"),
        local=NowLocal(
            datetime=local.isoformat(),
            timezone=tz_name if tz_name is not None else "UTC",
        ),
    )


def register(mcp: FastMCP) -> None:
    """Зарегистрировать инструмент `now` на сервере (чистая регистрация, паттерн 001)."""

    @mcp.tool(name=TOOL_NAME, description=NOW_DESCRIPTION)
    def now() -> NowResult:
        """Текущие дата и время на сервере (без аргументов)."""
        # Чтение TZ на каждый вызов (research.md R1); пустая строка
        # приравнена к «не задана» (data-model.md §3).
        return current_time(os.environ.get("TZ") or None)


__all__ = [
    "NOW_DESCRIPTION",
    "TOOL_NAME",
    "NowLocal",
    "NowResult",
    "current_time",
    "register",
]
