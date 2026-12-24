"""ToolRegistry: явный список модулей инструментов и проверка уникальности имён (R6, FR-003, FR-010).

Добавление инструмента — ровно два изменения (SC-002, контракт
`contracts/tool-module.md`):

1. Модуль `src/webknife_mcp/tools/<name>.py`, экспортирующий
   `register(mcp: FastMCP) -> None` — **чистая регистрация**: без побочных
   эффектов (реестр может регистрировать модуль на инстансе-зонде для
   предварительной проверки имён);
2. Одна строка в `TOOL_MODULES` ниже.

Инвариант изоляции (FR-003): реестр — единственное место, знающее все
инструменты; ядро сервера и остальные инструменты друг о друге не знают.

Ограничения: `data-model.md §3–4`; FR-010 (конфликт имён →
`ToolNameConflictError` на старте, до занятия порта).
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import Protocol

from fastmcp import FastMCP

from webknife_mcp.tools import now, reference


class ToolModule(Protocol):
    """Контракт модуля инструмента: `register(mcp)` + `__name__` для сообщений."""

    __name__: str

    def register(self, mcp: FastMCP) -> None: ...


#: Упорядоченный список модулей инструментов; порядок детерминирован
#: (`data-model.md §4`) = порядок регистрации.
#: Добавление инструмента: импорт модуля + одна строка сюда (SC-002).
TOOL_MODULES: tuple[ToolModule, ...] = (
    reference,  # Референс-заглушка (FR-004) — образец добавления инструмента.
    now,  # Tool `now`: текущие дата и время сервера (002-now-tool, FR-001).
)


class ToolNameConflictError(Exception):
    """Конфликт имён инструментов, обнаруженный на старте (FR-010).

    Сообщение называет конфликтующие имена инструментов.
    """


def register_all(mcp: FastMCP) -> None:
    """Зарегистрировать все инструменты реестра на сервере.

    Последовательность (`data-model.md §4`): сначала предварительная проверка
    уникальности имён (модули регистрируются на инстансе-зонде, боевой сервер
    не затрагивается), затем регистрация в `mcp` в порядке `TOOL_MODULES`.

    Raises:
        ToolNameConflictError: два модуля зарегистрировали инструменты с
            одинаковым именем — сервер не стартует.
    """
    _register_modules(mcp, TOOL_MODULES)


def _register_modules(mcp: FastMCP, modules: Sequence[ToolModule]) -> None:
    owners: dict[str, str] = {}
    for module in modules:
        for name in _module_tool_names(module):
            previous = owners.get(name)
            if previous is not None:
                raise ToolNameConflictError(
                    f"Конфликт имён инструментов: {name!r} — зарегистрирован в модуле "
                    f"{previous} и в модуле {module.__name__}; имена инструментов "
                    "должны быть уникальными в рамках сервера (FR-010)."
                )
            owners[name] = module.__name__
    for module in modules:
        module.register(mcp)


def _module_tool_names(module: ToolModule) -> list[str]:
    """Имена инструментов, которые регистрирует модуль.

    Регистрация — на отдельном инстансе-зонде: боевой сервер при конфликте
    остаётся нетронутым (проверка «до регистрации», `data-model.md §4`).
    """
    probe = FastMCP(name="webknife-mcp")
    module.register(probe)
    tools = asyncio.run(probe.list_tools())
    return [tool.name for tool in tools]


__all__ = ["TOOL_MODULES", "ToolModule", "ToolNameConflictError", "register_all"]
