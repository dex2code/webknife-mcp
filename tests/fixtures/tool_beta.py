"""Фикстур-модуль: регистрирует инструмент с именем 'beta' (T011, T023)."""

from fastmcp import FastMCP

from tests.fixtures import calls


def register(mcp: FastMCP) -> None:
    calls.ORDER.append("beta")

    @mcp.tool(name="beta")
    def beta() -> str:
        """Фикстур-инструмент 'beta': возвращает маркерную строку (без бизнес-логики)."""
        return "beta-ok"
