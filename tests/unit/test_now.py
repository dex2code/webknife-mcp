"""Юнит-тесты чистой функции current_time инструмента `now` (T003, RED).

Бизнес-логика тестируется без MCP-слоя (конституция IV).
Ограничения: `data-model.md §1` `NowResult.utc`, `§1` `NowResult.local`,
`§2` `NowLocal.datetime`, `§2` `NowLocal.timezone`; контракт
`contracts/now-tool.md` («Формат ответа», таблица форматов);
research.md R6, R8.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime

import pytest

from webknife_mcp.tools import now

UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
OFFSET_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")

JULY_UTC = datetime(2026, 7, 15, 12, 0, 0, tzinfo=UTC)
WINTER_UTC = datetime(2026, 1, 15, 12, 0, 0, tzinfo=UTC)
MOSCOW_UTC = datetime(2026, 12, 24, 12, 30, 0, tzinfo=UTC)


class TestUtcFormat:
    def test_utc_is_iso8601_with_z_suffix(self) -> None:
        result = now.current_time("Europe/Moscow", moment=MOSCOW_UTC)
        assert UTC_RE.match(result.utc), result.utc
        assert result.utc == "2026-12-24T12:30:00Z"

    def test_microseconds_are_truncated(self) -> None:
        # Точность до секунд (Assumptions спеки; research.md R6).
        moment = datetime(2026, 12, 24, 12, 30, 0, 123456, tzinfo=UTC)
        result = now.current_time("Europe/Moscow", moment=moment)
        assert result.utc == "2026-12-24T12:30:00Z"
        assert OFFSET_RE.match(result.local.datetime), result.local.datetime


class TestLocalFormat:
    def test_local_datetime_has_numeric_offset(self) -> None:
        result = now.current_time("Europe/Moscow", moment=MOSCOW_UTC)
        assert OFFSET_RE.match(result.local.datetime), result.local.datetime
        assert result.local.datetime == "2026-12-24T15:30:00+03:00"

    def test_timezone_is_iana_name(self) -> None:
        result = now.current_time("Europe/Moscow", moment=MOSCOW_UTC)
        assert result.local.timezone == "Europe/Moscow"

    def test_utc_and_local_are_single_moment(self) -> None:
        # Edge case спеки: рассогласование utc/local в пределах одного
        # ответа недопустимо — ОДИН момент (research.md R6).
        result = now.current_time("Europe/Moscow", moment=MOSCOW_UTC)
        utc_dt = datetime.strptime(result.utc, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        assert datetime.fromisoformat(result.local.datetime) == utc_dt


class TestDstOffsets:
    def test_new_york_summer_offset(self) -> None:
        # FR-004: offset — фактическое смещение зоны на момент вызова (DST).
        result = now.current_time("America/New_York", moment=JULY_UTC)
        assert result.local.datetime == "2026-07-15T08:00:00-04:00"

    def test_new_york_winter_offset(self) -> None:
        result = now.current_time("America/New_York", moment=WINTER_UTC)
        assert result.local.datetime == "2026-01-15T07:00:00-05:00"

    def test_moscow_offset(self) -> None:
        result = now.current_time("Europe/Moscow", moment=MOSCOW_UTC)
        assert result.local.datetime == "2026-12-24T15:30:00+03:00"


class TestDefaultMoment:
    def test_default_moment_is_current_time(self) -> None:
        # Без moment — системные часы момента вызова (FR-008).
        before = datetime.now(UTC).replace(microsecond=0)
        result = now.current_time("Europe/Moscow")
        after = datetime.now(UTC).replace(microsecond=0)
        local_dt = datetime.fromisoformat(result.local.datetime)
        assert before <= local_dt.astimezone(UTC) <= after
        assert UTC_RE.match(result.utc), result.utc


class TestTimezoneNotSet:
    """US2 (T008, RED): таймзона сервера не задана → local совпадает с utc.

    Ограничения: `data-model.md §3` `ServerTimezone` (состояние «отсутствует
    или пуста»), `§2` `NowLocal.timezone` (значение `UTC` при незаданной
    `TZ`); контракт `contracts/now-tool.md` («Формат ответа», таблица `TZ`);
    FR-005.
    """

    def test_none_timezone_renders_utc_local(self) -> None:
        result = now.current_time(None, moment=MOSCOW_UTC)
        assert result.utc == "2026-12-24T12:30:00Z"
        # Тот же момент, что и utc, — offset +00:00.
        assert result.local.datetime == "2026-12-24T12:30:00+00:00"
        assert result.local.timezone == "UTC"

    def test_none_timezone_local_is_same_moment_as_utc(self) -> None:
        # US2-1: local == utc — один и тот же инстант.
        result = now.current_time(None, moment=MOSCOW_UTC)
        utc_dt = datetime.strptime(result.utc, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        assert datetime.fromisoformat(result.local.datetime) == utc_dt


class TestInvalidTimezone:
    """US3 (T012, RED): невалидная TZ → ValueError с именем зоны.

    Ограничения: `data-model.md §3` `ServerTimezone` (состояние
    «невалидное значение»); контракт `contracts/now-tool.md` («Ошибки»);
    research.md R2. Падение до T014: пробрасывается
    `ZoneInfoNotFoundError` (subclass `KeyError`, не `ValueError`).
    """

    def test_invalid_timezone_raises_value_error_with_name(self) -> None:
        with pytest.raises(ValueError) as exc_info:
            now.current_time("Not/AZone")
        message = str(exc_info.value)
        assert "невалидная таймзона сервера" in message
        assert "Not/AZone" in message
