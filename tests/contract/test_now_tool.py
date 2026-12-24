"""Контрактные тесты инструмента `now` (T004, RED).

Инструмент виден в `tools/list` с валидной пустой `input_schema` (R5)
и описанием-контрактом (FR-006, SC-005); вызов `{}` возвращает
`structuredContent` с обоими полями в валидных форматах (FR-002–FR-004);
момент не «заморожен» между вызовами (FR-008); инструмент зарегистрирован
в боевом реестре (FR-001).

Ограничения: `data-model.md §4` `Tool.now` (`name`, `description`,
`input_schema`, `output_schema`, `module`); контракт `contracts/now-tool.md`;
research.md R4, R5. Образец — `tests/contract/test_tool_schema.py`
(`fastmcp.Client` in-process, `raise_on_error=False`).
"""

from __future__ import annotations

import asyncio
import re
import time
from datetime import UTC, datetime
from typing import Any

import pytest
from fastmcp import Client, FastMCP
from mcp_types import CallToolResult, Tool

from webknife_mcp import registry
from webknife_mcp.tools import now

NOW_NAME = "now"
TZ_MOSCOW = "Europe/Moscow"

UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
OFFSET_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")


def _registered_server() -> FastMCP:
    mcp = FastMCP("contract-test-now")
    now.register(mcp)
    return mcp


def _list_tools(mcp: FastMCP) -> list[Tool]:
    async def _run() -> list[Tool]:
        async with Client(mcp) as client:
            tools: list[Tool] = await client.list_tools()
            return tools

    return asyncio.run(_run())


def _call_tool(mcp: FastMCP, arguments: dict[str, Any]) -> CallToolResult:
    # raise_on_error=False: isError-результаты возвращаются как есть
    # (клиент по умолчанию поднимает исключение — для контракта нужен
    # сам протокольный результат).
    async def _run() -> CallToolResult:
        async with Client(mcp) as client:
            result: CallToolResult = await client.call_tool(
                NOW_NAME, arguments, raise_on_error=False
            )
            return result

    return asyncio.run(_run())


def _result_text(result: CallToolResult) -> str:
    parts: list[str] = []
    for block in result.content:
        text = getattr(block, "text", None)
        if isinstance(text, str):
            parts.append(text)
    return "\n".join(parts)


def _find_tool(mcp: FastMCP) -> Tool:
    return next(tool for tool in _list_tools(mcp) if tool.name == NOW_NAME)


class TestNowSchema:
    def test_now_visible_in_tools_list(self) -> None:
        tools = _list_tools(_registered_server())
        assert NOW_NAME in [tool.name for tool in tools]

    def test_now_input_schema_has_no_parameters(self) -> None:
        # R5 (проверено экспериментально на FastMCP 4.2.11): валидная пустая
        # схема для инструмента без параметров.
        schema = _find_tool(_registered_server()).input_schema
        assert isinstance(schema, dict)
        assert schema.get("type") == "object"
        assert schema.get("properties") == {}

    def test_now_description_reflects_contract(self) -> None:
        # FR-006 / SC-005: три пункта контракта в описании:
        # UTC — первичный формат; local — время и зона сервера;
        # таймзона не задана → local совпадает с utc.
        description = _find_tool(_registered_server()).description
        assert description is not None
        assert description.strip()
        assert "utc" in description
        assert "Z" in description
        assert "первичный формат" in description
        assert "local" in description
        assert "datetime" in description
        assert "timezone" in description
        assert "Europe/Moscow" in description
        assert "не задана" in description
        assert "совпадает с utc" in description


class TestNowCall:
    def test_call_with_tz_set_returns_both_fields(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # US1-1–US1-4: оба поля, валидные форматы, offset соответствует зоне.
        monkeypatch.setenv("TZ", TZ_MOSCOW)
        result = _call_tool(_registered_server(), {})
        assert result.is_error is False
        structured = result.structured_content
        assert isinstance(structured, dict)
        assert set(structured) == {"utc", "local"}
        utc_value: str = structured["utc"]
        local_value: dict[str, Any] = structured["local"]
        assert UTC_RE.match(utc_value), utc_value
        local_datetime: str = local_value["datetime"]
        assert OFFSET_RE.match(local_datetime), local_datetime
        # FR-004: Europe/Moscow — +03:00 (без DST).
        assert local_datetime.endswith("+03:00")
        assert local_value["timezone"] == TZ_MOSCOW
        # Единый момент в пределах одного ответа (edge case спеки).
        utc_dt = datetime.strptime(utc_value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        assert datetime.fromisoformat(local_datetime) == utc_dt

    def test_call_moments_are_not_frozen(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # FR-008 / US1-5: значения отражают момент каждого вызова.
        monkeypatch.setenv("TZ", TZ_MOSCOW)
        mcp = _registered_server()
        first = _call_tool(mcp, {})
        time.sleep(1.1)
        second = _call_tool(mcp, {})
        assert first.structured_content is not None
        assert second.structured_content is not None
        first_utc = first.structured_content["utc"]
        second_utc = second.structured_content["utc"]
        assert isinstance(first_utc, str)
        assert isinstance(second_utc, str)
        assert first_utc != second_utc


class TestNowCallWithoutTimezone:
    """US2 (T009, RED): вызов при незаданной TZ → local == utc.

    Ограничения: `data-model.md §3` `ServerTimezone` (состояние «отсутствует
    или пуста»), `§4` `Tool.now.description`; контракт `contracts/now-tool.md`
    («Формат ответа», таблица `TZ`); FR-005. Пункт контракта в description
    («таймзона не задана → local совпадает с utc») ассертится в
    `TestNowSchema.test_now_description_reflects_contract` (T004 — текст
    фиксирован, дублировать ассерты незачем).
    """

    def test_call_without_tz_returns_local_equal_utc(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("TZ", raising=False)
        result = _call_tool(_registered_server(), {})
        assert result.is_error is False
        structured = result.structured_content
        assert isinstance(structured, dict)
        assert set(structured) == {"utc", "local"}
        utc_value: str = structured["utc"]
        local_value: dict[str, Any] = structured["local"]
        assert local_value["timezone"] == "UTC"
        local_datetime: str = local_value["datetime"]
        assert OFFSET_RE.match(local_datetime), local_datetime
        # US2-1 / FR-005: тот же момент, что и utc (offset +00:00).
        utc_dt = datetime.strptime(utc_value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        assert datetime.fromisoformat(local_datetime) == utc_dt

    def test_call_with_empty_tz_treated_as_not_set(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # data-model.md §3: пустая строка приравнена к «не задана»
        # (register: `os.environ.get("TZ") or None`).
        monkeypatch.setenv("TZ", "")
        result = _call_tool(_registered_server(), {})
        assert result.is_error is False
        structured = result.structured_content
        assert isinstance(structured, dict)
        local_value: dict[str, Any] = structured["local"]
        assert local_value["timezone"] == "UTC"


class TestInvalidTimezoneIsError:
    """US3 (T013, RED): невалидная TZ → isError с сообщением контракта.

    Ограничения: `data-model.md §3` `ServerTimezone`; контракт
    `contracts/now-tool.md` («Ошибки»); research.md R7; FR-007;
    конституция II (исключение клиенту не утекает). Падение до T014:
    сообщение FastMCP не содержит формулировку контракта.
    """

    def test_invalid_tz_returns_is_error_with_message(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("TZ", "Not/AZone")
        result = _call_tool(_registered_server(), {})
        assert result.is_error is True
        text = _result_text(result)
        assert "невалидная таймзона сервера" in text
        assert "Not/AZone" in text
        # Конституция II: стек-трейс клиенту не утекает.
        assert "Traceback" not in text
        assert "Traceback" not in str(result)

    def test_server_workable_after_invalid_tz(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # US3-2: после сбоя инструмент остаётся работоспособным.
        monkeypatch.setenv("TZ", "Not/AZone")
        mcp = _registered_server()
        failed = _call_tool(mcp, {})
        assert failed.is_error is True
        monkeypatch.setenv("TZ", "Europe/Moscow")
        ok = _call_tool(mcp, {})
        assert ok.is_error is False
        structured = ok.structured_content
        assert isinstance(structured, dict)
        local_value: dict[str, Any] = structured["local"]
        assert local_value["timezone"] == "Europe/Moscow"


class TestNowInRealRegistry:
    def test_now_registered_in_real_registry(self) -> None:
        # FR-001: инструмент присутствует в tools/list боевого сервера
        # (registry.register_all → TOOL_MODULES содержит now).
        assert now in registry.TOOL_MODULES
        mcp = FastMCP("contract-test-registry")
        registry.register_all(mcp)
        names = [tool.name for tool in _list_tools(mcp)]
        assert NOW_NAME in names


class TestUnexpectedArguments:
    """Edge case спеки (T020): клиент передал параметры, не предусмотренные схемой.

    Схема `now` — без параметров (`additionalProperties: false`, R5);
    поведение определяется валидацией схемы MCP и не приводит к падению
    сервера — ошибки возвращаются через `isError` (конституция V:
    аргументы валидируются схемой до выполнения). Поведение проверено
    экспериментально 2026-12-24 (FastMCP 4.2.11); тест фиксирует его как
    регрессионную гарантию.
    """

    def test_unexpected_argument_returns_is_error_without_leak(self) -> None:
        # Валидация схемы — ДО выполнения инструмента; TZ не требуется.
        result = _call_tool(_registered_server(), {"unexpected": "arg"})
        assert result.is_error is True
        text = _result_text(result)
        # Сообщение валидации pydantic (FastMCP 4.2.11).
        assert "Unexpected keyword argument" in text
        # Конституция II: стек-трейс клиенту не утекает.
        assert "Traceback" not in text

    def test_server_workable_after_unexpected_argument(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Сервер не «сломался»: последующий вызов {} успешен.
        monkeypatch.setenv("TZ", TZ_MOSCOW)
        mcp = _registered_server()
        bad = _call_tool(mcp, {"unexpected": "arg"})
        assert bad.is_error is True
        ok = _call_tool(mcp, {})
        assert ok.is_error is False
        structured = ok.structured_content
        assert isinstance(structured, dict)
        assert set(structured) == {"utc", "local"}
