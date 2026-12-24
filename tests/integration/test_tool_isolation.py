"""Тесты изоляции и конфликтов инструментов (T023, RED).

- Два инструмента-фикстура в реестре: изменение одного не меняет поведение
  второго (US2-3);
- Два инструмента с одинаковым `Tool.name` (`data-model.md §3`) →
  `ToolNameConflictError` на старте, сервер не стартует (US2-4, FR-010);
- Удаление референс-инструмента (модуль + строка реестра) → сервер
  остаётся работоспособным (US2-2, SC-005).

Сборка сервера — через фабрику `build_server` (реестр подменяется фикстурами
через monkeypatch; транспорт in-process через `fastmcp.Client`).
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from fastmcp import Client, FastMCP
from mcp_types import CallToolResult, Tool

from tests.fixtures import tool_alpha, tool_alpha_dup, tool_alpha_v2, tool_beta
from webknife_mcp import registry
from webknife_mcp.config import AppConfig
from webknife_mcp.registry import ToolNameConflictError
from webknife_mcp.secrets import Secrets
from webknife_mcp.server import build_server
from webknife_mcp.tools import reference

TEST_TOKEN = "isolation-test-token-0123456789abcdef"


def _build(modules: tuple[Any, ...]) -> FastMCP:
    """Собрать сервер с указанным набором инструментов (через фабрику US1)."""
    original = registry.TOOL_MODULES
    registry.TOOL_MODULES = modules
    try:
        return build_server(AppConfig(), Secrets(auth_token=TEST_TOKEN))
    finally:
        registry.TOOL_MODULES = original


def _list_tools(mcp: FastMCP) -> list[Tool]:
    async def _run() -> list[Tool]:
        async with Client(mcp) as client:
            tools: list[Tool] = await client.list_tools()
            return tools

    return asyncio.run(_run())


def _call_tool(mcp: FastMCP, name: str, arguments: dict[str, Any]) -> CallToolResult:
    async def _run() -> CallToolResult:
        async with Client(mcp) as client:
            result: CallToolResult = await client.call_tool(name, arguments)
            return result

    return asyncio.run(_run())


def _result_text(result: CallToolResult) -> str:
    parts: list[str] = []
    for block in result.content:
        text = getattr(block, "text", None)
        if isinstance(text, str):
            parts.append(text)
    return "\n".join(parts)


class TestFixtureIsolation:
    def test_two_fixtures_coexist_and_answer_independently(self) -> None:
        # US2-3 (базовая часть): два фикстура-инструмента в реестре —
        # вызываются независимо, поведение каждого не зависит от другого.
        mcp = _build((tool_alpha, tool_beta))
        names = [tool.name for tool in _list_tools(mcp)]
        assert "alpha" in names
        assert "beta" in names
        assert _result_text(_call_tool(mcp, "alpha", {})) == "alpha-ok"
        assert _result_text(_call_tool(mcp, "beta", {})) == "beta-ok"

    def test_changing_one_tool_does_not_affect_another(self) -> None:
        # US2-3: «изменение» одного фикстура (alpha → версия 2) не меняет
        # поведение второго (beta) — его результат тот же без модификаций.
        server_v1 = _build((tool_alpha, tool_beta))
        server_v2 = _build((tool_alpha_v2, tool_beta))

        assert _result_text(_call_tool(server_v1, "beta", {})) == "beta-ok"
        assert _result_text(_call_tool(server_v2, "beta", {})) == "beta-ok"
        # Изменение локализовано: сам alpha-инструмент отвечает новым значением.
        assert _result_text(_call_tool(server_v2, "alpha", {})) == "alpha-v2-ok"


class TestNameConflict:
    def test_duplicate_name_blocks_server_start(self) -> None:
        # US2-4, FR-010: два инструмента с одинаковым именем →
        # ToolNameConflictError при сборке, сервер не стартует.
        with pytest.raises(ToolNameConflictError) as exc_info:
            _build((tool_alpha, tool_alpha_dup))
        message = str(exc_info.value)
        assert "alpha" in message


class TestReferenceRemoval:
    def test_removing_reference_tool_keeps_server_workable(self) -> None:
        # US2-2, SC-005: удаление инструмента = модуль + строка реестра;
        # сервер остаётся работоспособным. Симуляция удаления: реестр
        # без reference-модуля.
        without_reference = tuple(
            module for module in registry.TOOL_MODULES if module is not reference
        )
        mcp = _build(without_reference)
        names = [tool.name for tool in _list_tools(mcp)]
        assert "reference" not in names
        # Работоспособность: handshake и tools/list отвечают (без исключений).


class TestReferenceRegistration:
    def test_reference_registered_in_real_registry(self) -> None:
        # T025: референс-инструмент — в упорядоченном списке реестра
        # (ровно одна строка) и виден через полную сборку сервера.
        assert reference in registry.TOOL_MODULES
        mcp = build_server(AppConfig(), Secrets(auth_token=TEST_TOKEN))
        names = [tool.name for tool in _list_tools(mcp)]
        assert "reference" in names
