# Quickstart: верификация tool `now` (002-now-tool)

**Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Сценарии проверки фичи end-to-end. Контракт — в
[contracts/now-tool.md](./contracts/now-tool.md), сущности — в
[data-model.md](./data-model.md), решения — в [research.md](./research.md).
Реализация — в `tasks.md` (этап `/speckit.tasks`).

## Prerequisites

- Установленный `uv`; окружение каркаса 001 (`uv sync`), `.env` с
  `WEBKNIFE_MCP_AUTH_TOKEN` (для ручных HTTP-проверок).
- Python 3.14 (ставится uv автоматически).

## 1. Зависимость `tzdata` (R3)

```bash
uv add tzdata
uv sync
```

**Ожидаемо**: `tzdata` в `pyproject.toml` ([project.dependencies]) и
`uv.lock`; exit 0.

## 2. Гейты качества (FR-010, конституция III)

```bash
uv run ruff check .
uv run mypy src tests
uv run pytest
```

**Ожидаемо**: все три команды — exit 0; существующие тесты 001 проходят без
модификаций (изоляция: новый модуль + строка реестра).

## 3. Тесты фичи (FR-009)

```bash
uv run pytest tests/unit/test_now.py tests/contract/test_now_tool.py -v
```

**Ожидаемо**: зелёные; покрытие: формат `utc` (regex + `Z`), формат
`local.datetime` (offset), TZ не задана → `local` = `utc`, DST
(`America/New_York`: лето `-04:00` / зима `-05:00`), невалидная `TZ` →
`ValueError`, `isError` без утечки стек-трейса, схема в `tools/list`,
description с тремя пунктами контракта, момент не «заморожен» между
вызовами.

## 4. Ручная проверка: TZ задана (FR-002–FR-004)

In-process вызов без запуска сервера (контрактный клиент, как в тестах) —
далее «тот же скрипт» означает этот же heredoc:

```bash
TZ=Europe/Moscow uv run python - <<'EOF'
import asyncio

from fastmcp import Client, FastMCP

from webknife_mcp.tools import now

mcp = FastMCP("manual-check")
now.register(mcp)


async def main() -> None:
    async with Client(mcp) as client:
        result = await client.call_tool("now", {}, raise_on_error=False)
        print("is_error:", result.is_error)
        print(result.structured_content)


asyncio.run(main())
EOF
```

**Ожидаемо**: `structured_content` вида
`{"utc": "2026-12-24T12:30:00Z", "local": {"datetime": "2026-12-24T15:30:00+03:00", "timezone": "Europe/Moscow"}}`;
`utc` — момент в UTC с `Z`, offset `local.datetime` соответствует зоне
(`Europe/Moscow` = `+03:00`); `utc` и `local` — один и тот же момент.

## 5. Ручная проверка: TZ не задана (FR-005)

```bash
env -u TZ uv run python - <<'EOF'  # тот же скрипт, что в шаге 4, но без TZ
# ... (тот же heredoc; TZ не задаётся)
EOF
```

**Ожидаемо**: `local.datetime` — тот же момент, что `utc`, offset `+00:00`;
`local.timezone` = `UTC`.

## 6. Ручная проверка: невалидная TZ (R2)

```bash
TZ=Not/AZone uv run python - <<'EOF'  # тот же скрипт, что в шаге 4, с невалидной TZ
# ... (тот же heredoc; TZ=Not/AZone)
EOF
```

**Ожидаемо**: результат вызова с `isError: true` и сообщением
«невалидная таймзона сервера (TZ): 'Not/AZone'»; стек-трейс клиенту не
передан; сервер/инструмент остаются работоспособными для следующих вызовов.

## 7. Полный сервер (интеграция с каркасом 001)

```bash
uv run webknife-mcp   # + .env с токеном
```

**Ожидаемо**: сервер стартует как в 001 (auth, `/health`, регистрация
инструментов); в `tools/list` (через MCP-клиент с Bearer-токеном) — оба
инструмента: `reference` и `now`; конфликт имён невозможен (FR-010 001).
Полный handshake покрывается интеграционными тестами 001 без изменений.

## Definition of done фичи

Шаги 1–7 воспроизводимы; гейты (шаг 2) зелёные; все FR спеки
([spec.md](./spec.md)) покрыты тестами (шаг 3) или ручными проверками
(шаги 4–7); YAGNI-границы соблюдены: у инструмента нет параметров, других
инструментов и полей ответа (кроме `utc`/`local`) не добавлено.