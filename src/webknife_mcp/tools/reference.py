"""Референс-инструмент-заглушка (FR-004): минимальный образец добавления инструмента.

Паттерн (контракт `contracts/tool-module.md`, «Паттерн»; SC-002 — добавление
инструмента ровно два изменения):

1. Этот модуль экспортирует `register(mcp: FastMCP) -> None` — **чистая
   регистрация** (без побочных эффектов: реестр может регистрировать модуль
   на инстансе-зонде для предварительной проверки уникальности имён,
   `src/webknife_mcp/registry.py`);
2. Одна строка в `TOOL_MODULES` в `src/webknife_mcp/registry.py`.

Копируйте этот модуль как образец при добавлении нового инструмента:
переименуйте модуль, имя инструмента и схему аргументов; описание
перепишите намеренно (конституция II — описание есть часть контракта).

Без бизнес-логики (спека 001-mcp-app-scaffold: «логику будем делать позже»).
"""

from __future__ import annotations

from fastmcp import FastMCP
from pydantic import BaseModel, Field

TOOL_NAME = "reference"

REFERENCE_DESCRIPTION = (
    "Референс-инструмент-заглушка каркаса сервера webknife-mcp. "
    "Принимает текстовое сообщение и возвращает подтверждение получения. "
    "Бизнес-действий не выполняет: предназначен для проверки работоспособности "
    "сервера, связности и схемы аргументов. "
    "См. также образец добавления инструментов: src/webknife_mcp/tools/reference.py."
)


class ReferenceInput(BaseModel):
    """Схема аргументов референс-инструмента (`Tool.input_schema`, `data-model.md §3`).

    Pydantic-модель → валидная JSON Schema в `tools/list`; аргументы
    валидируются до выполнения (конституция I/II/V).
    """

    message: str = Field(
        min_length=1,
        description="Текстовое сообщение для подтверждения получения (непустое).",
    )


def register(mcp: FastMCP) -> None:
    """Зарегистрировать референс-инструмент на сервере (чистая регистрация)."""

    @mcp.tool(name=TOOL_NAME, description=REFERENCE_DESCRIPTION)
    def reference(args: ReferenceInput) -> str:
        """Подтвердить получение сообщения (заглушка, без бизнес-логики)."""
        return f"reference: эхо: {args.message}"
