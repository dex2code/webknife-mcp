"""Контрактные тесты инструмента (T021, RED).

Референс-инструмент виден в `tools/list` с валидной JSON Schema
(`Tool.input_schema` — Pydantic-модель, `data-model.md §3`) и непустым
LLM-читаемым `Tool.description` (конституция II); вызов с невалидными
аргументами валидируется схемой до выполнения (конституция V);
фикстур-инструмент, бросающий исключение, → результат `tools/call`
с `isError: true`, исключение клиенту не утекает (R10; контракт
`contracts/tool-module.md`, «Ошибки внутри инструмента»).

Проверка — на протокольном уровне MCP через `fastmcp.Client` (in-process).
"""

from __future__ import annotations

import asyncio
from typing import Any

from fastmcp import Client, FastMCP
from mcp_types import CallToolResult, Tool

from webknife_mcp.tools import reference

REFERENCE_NAME = "reference"


def _list_tools(mcp: FastMCP) -> list[Tool]:
    async def _run() -> list[Tool]:
        async with Client(mcp) as client:
            tools: list[Tool] = await client.list_tools()
            return tools

    return asyncio.run(_run())


def _call_tool(mcp: FastMCP, name: str, arguments: dict[str, Any]) -> CallToolResult:
    # raise_on_error=False: isError-результаты возвращаются как есть
    # (клиент по умолчанию поднимает исключение — для контракта нужен
    # сам протокольный результат).
    async def _run() -> CallToolResult:
        async with Client(mcp) as client:
            result: CallToolResult = await client.call_tool(
                name, arguments, raise_on_error=False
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


def _registered_reference_server() -> FastMCP:
    mcp = FastMCP("contract-test")
    reference.register(mcp)
    return mcp


class TestReferenceSchema:
    def test_reference_visible_in_tools_list(self) -> None:
        tools = _list_tools(_registered_reference_server())
        assert REFERENCE_NAME in [tool.name for tool in tools]

    def test_reference_has_valid_input_schema(self) -> None:
        # `Tool.input_schema` — валидная JSON Schema (data-model.md §3):
        # объект с properties; аргументы валидируются до выполнения.
        tools = _list_tools(_registered_reference_server())
        tool = next(t for t in tools if t.name == REFERENCE_NAME)
        schema = tool.input_schema
        assert isinstance(schema, dict)
        assert schema.get("type") == "object"
        properties = schema.get("properties")
        assert isinstance(properties, dict)
        assert properties, "input_schema: properties пусты"

    def test_reference_has_nonempty_llm_description(self) -> None:
        # Конституция II: описание — часть контракта, пишется намеренно.
        tools = _list_tools(_registered_reference_server())
        tool = next(t for t in tools if t.name == REFERENCE_NAME)
        assert tool.description is not None
        assert tool.description.strip()

    def test_reference_call_with_valid_args_succeeds(self) -> None:
        tools = _list_tools(_registered_reference_server())
        tool = next(t for t in tools if t.name == REFERENCE_NAME)
        assert tool.input_schema is not None
        # .Shape аргументов — по схеме референс-инструмента (см. tools/reference.py).
        result = _call_tool(
            _registered_reference_server(),
            REFERENCE_NAME,
            {"args": {"message": "ping"}},
        )
        assert result.is_error is False
        assert "ping" in _result_text(result)

    def test_reference_call_with_invalid_args_rejected_by_schema(self) -> None:
        # Конституция V: аргументы валидируются схемой ДО выполнения —
        # пустое message (min_length=1) → isError, инструмент не выполняется.
        result = _call_tool(
            _registered_reference_server(), REFERENCE_NAME, {"args": {"message": ""}}
        )
        assert result.is_error is True


class TestErrorInsideTool:
    def test_tool_exception_returns_is_error_without_leak(self) -> None:
        # R10 / конституция II: исключение в коде инструмента →
        # MCP-результат с isError: true; стек-трейс клиенту не утекает.
        mcp = FastMCP("contract-test")

        @mcp.tool
        def raising() -> str:
            """Фикстур-инструмент: всегда бросает (проверка isError)."""
            raise RuntimeError("fixture-boom")

        result = _call_tool(mcp, "raising", {})
        assert result.is_error is True
        assert "Traceback" not in _result_text(result)
        assert "Traceback" not in str(result)
