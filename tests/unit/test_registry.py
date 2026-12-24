"""Юнит-тесты ToolRegistry (T011, RED).

Ограничения: `data-model.md §4` `ToolRegistry`, §3 `Tool.name`; FR-010;
контракт `contracts/tool-module.md` («Имена и конфликты»).
"""

from __future__ import annotations

import asyncio

import pytest
from fastmcp import FastMCP

from tests.fixtures import calls, tool_alpha, tool_alpha_dup, tool_beta
from webknife_mcp import registry
from webknife_mcp.registry import ToolNameConflictError


@pytest.fixture(autouse=True)
def _clear_order() -> None:
    calls.ORDER.clear()


def _tool_names(mcp: FastMCP) -> list[str]:
    return [tool.name for tool in asyncio.run(mcp.list_tools())]


def _unique_in_order(values: list[str]) -> list[str]:
    """Порядок первого появления (реестр регистрирует модуль дважды: зонд + сервер)."""
    return list(dict.fromkeys(values))


def test_register_all_registers_tools_with_unique_names(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(registry, "TOOL_MODULES", (tool_alpha, tool_beta))
    mcp = FastMCP("test")
    registry.register_all(mcp)
    assert _tool_names(mcp) == ["alpha", "beta"]


def test_registration_order_follows_registry_list(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # data-model.md §4: «упорядоченный список (порядок детерминирован)».
    # Каждый модуль регистрируется дважды (зонд проверки имён + боевой
    # сервер), поэтому сравниваем порядок первого появления.
    monkeypatch.setattr(registry, "TOOL_MODULES", (tool_alpha, tool_beta))
    registry.register_all(FastMCP("test-1"))
    assert _unique_in_order(calls.ORDER) == ["alpha", "beta"]

    calls.ORDER.clear()
    monkeypatch.setattr(registry, "TOOL_MODULES", (tool_beta, tool_alpha))
    registry.register_all(FastMCP("test-2"))
    assert _unique_in_order(calls.ORDER) == ["beta", "alpha"]


def test_duplicate_name_raises_conflict_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(registry, "TOOL_MODULES", (tool_alpha, tool_alpha_dup))
    with pytest.raises(ToolNameConflictError) as exc_info:
        registry.register_all(FastMCP("test"))
    # FR-010: сообщение называет конфликтующие имена.
    assert "alpha" in str(exc_info.value)


def test_conflict_detected_before_registration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # data-model.md §4: проверка уникальности имён ДО регистрации —
    # при конфликте боевой сервер остаётся нетронутым (сервер не стартует).
    monkeypatch.setattr(registry, "TOOL_MODULES", (tool_alpha, tool_alpha_dup))
    mcp = FastMCP("test")
    with pytest.raises(ToolNameConflictError):
        registry.register_all(mcp)
    assert _tool_names(mcp) == []


def test_empty_registry_is_valid(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(registry, "TOOL_MODULES", ())
    mcp = FastMCP("test")
    registry.register_all(mcp)
    assert _tool_names(mcp) == []
