"""Фикстур-модуль: регистрирует инструмент с именем 'alpha' (T011, T023)."""

from fastmcp import FastMCP

from tests.fixtures import calls


def register(mcp: FastMCP) -> None:
    calls.ORDER.append("alpha")

    @mcp.tool(name="alpha")
    def alpha() -> str:
        """Фикстур-инструмент 'alpha': возвращает маркерную строку (без бизнес-логики)."""
        return "alpha-ok"
