"""Фикстур-модуль: «изменённая» версия инструмента 'alpha' (T023, US2-3).

Имя инструмента то же ('alpha'), поведение другое — для демонстрации
локализации изменений: изменение одного инструмента не затрагивает другие.
"""

from fastmcp import FastMCP

from tests.fixtures import calls


def register(mcp: FastMCP) -> None:
    calls.ORDER.append("alpha_v2")

    @mcp.tool(name="alpha")
    def alpha_v2() -> str:
        """Фикстур-инструмент 'alpha' (версия 2): возвращает изменённый маркер."""
        return "alpha-v2-ok"
