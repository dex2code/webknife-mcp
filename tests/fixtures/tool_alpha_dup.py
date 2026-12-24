"""Фикстур-модуль: конфликт имён — регистрирует инструмент с именем 'alpha' (T011, T023).

Использовать только в тестах конфликта (FR-010): имя 'alpha' уже
занято модулем tool_alpha.
"""

from fastmcp import FastMCP

from tests.fixtures import calls


def register(mcp: FastMCP) -> None:
    calls.ORDER.append("alpha_dup")

    @mcp.tool(name="alpha")
    def alpha_dup() -> str:
        """Фикстур-инструмент-дубликат 'alpha': для теста конфликта имён."""
        return "alpha-dup-ok"
