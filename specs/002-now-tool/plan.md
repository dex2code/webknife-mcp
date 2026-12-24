# Implementation Plan: Tool `now` — текущие дата и время сервера

**Branch**: `002-now-tool` (хук не создавал ветку; работа в `main`, см. Completion Report) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

## Summary

Добавить первый реальный инструмент MCP-сервера — tool `now` (без параметров),
возвращающий текущий момент в двух представлениях: `utc` (ISO 8601 с суффиксом
`Z`, первичный формат) и `local` (`datetime` с числовым offset + IANA-имя зоны
сервера). Таймзона сервера — переменная окружения `TZ`; если не задана,
`local` совпадает с `utc`. Ошибки — через `isError` (FastMCP обеспечивает
протокольный уровень; невалидная `TZ` преобразуется в ошибку инструмента).

Технический подход (детали — [research.md](./research.md)): модуль
`src/webknife_mcp/tools/now.py` по задокументированному паттерну каркаса
(001, `contracts/tool-module.md`): Pydantic-модели ответа `NowResult`/
`NowLocal` (FastMCP 4.2.11 генерирует по ним `output_schema` и
`structuredContent` — проверено экспериментально), чистая функция
`current_time(tz_name, *, moment=None)` — бизнес-логика без MCP-слоя
(конституция IV), `register(mcp)` — тонкая обвязка. Добавление = 2 файла
(модуль + строка реестра), ядро сервера и остальные инструменты не
изменяются. Новая зависимость: `tzdata` (детерминированное разрешение IANA-
зон на всех платформах).

## Technical Context

**Language/Version**: Python 3.14 (`.python-version`, `requires-python` —
как в каркасе 001).

**Primary Dependencies**: `fastmcp==4.2.11` (закреплён в `pyproject.toml`);
`pydantic` (схемы ответа инструмента — транзитивная зависимость fastmcp,
используется через `@mcp.tool`); стандартная библиотека `datetime`,
`zoneinfo`, `os`. **Новая прямая зависимость**: `tzdata` (research.md R3 —
детерминированное разрешение IANA-зон, включая контейнеры без системной
базы часовых поясов).

**Storage**: N/A — состояние не персистится; ответ вычисляется из системных
часов при каждом вызове.

**Testing**: `pytest` через `uv run pytest` (конституция III); юнит-тесты
чистой функции (`tests/unit/test_now.py`), контрактовые тесты через
`fastmcp.Client` in-process (`tests/contract/test_now_tool.py`) — по образцу
`tests/contract/test_tool_schema.py`. TDD: red → green → refactor.

**Target Platform**: MCP-сервер (streamable HTTP), локальная/разработческая
среда — как в каркасе 001; транспорт, auth и защита не изменяются.

**Performance Goals**: не нормируются (вызов — чтение системных часов и
форматирование; микросекунды). Ограничение по сути: каждый ответ отражает
момент своего вызова (FR-008 — без кэширования).

**Constraints**: конституция — MCP-валидные схемы (I), описание и `isError` —
часть контракта (II), TDD и `uv run` (III), YAGNI: без параметра таймзоны,
без Unix timestamp, без других инструментов (IV); Bearer-auth на
`/mcp` сохраняется как есть (V). Гейт: `ruff` + `mypy` (strict) + `pytest`.

**Scale/Scope**: один инструмент, два поля ответа; бюджет правок ≤ 2 файла
исходного кода (SC-002 каркаса 001) + тесты.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Принцип | Статус | Обоснование |
|---------|--------|-------------|
| I. MCP-First (NON-NEGOTIABLE) | ✅ | Tool публикуется через `@mcp.tool` с валидной схемой: input_schema без параметров подтверждена экспериментально (`{"type":"object","additionalProperties":false,"properties":{}}`, FastMCP 4.2.11); транспорт (streamable HTTP) не изменяется. |
| II. Interface as Contract | ✅ | Pydantic-схемы аргументов (пустые) и ответа (`NowResult`/`NowLocal` → `output_schema` + `structuredContent`); description фиксирует контракт (текст зафиксирован в `contracts/now-tool.md`); ошибки — через `isError`: FastMCP преобразует исключения инструмента в `isError`-результат (проверено), невалидная `TZ` → `ValueError` с понятным сообщением; стек-трейсы клиенту не утекают. |
| III. Test-First (NON-NEGOTIABLE) | ✅ | План реализации — TDD (сначала падающие тесты: формат, DST, TZ не задана, isError); запуск гейта только через `uv run` (`ruff check`, `mypy`, `pytest`). |
| IV. Simplicity (KISS/YAGNI) | ✅ | Ровно один tool без параметров; без Unix timestamp и параметра зоны (явный YAGNI спеки); бизнес-логика (`current_time`) — чистая функция, тестируемая без MCP-слоя; модуль самодостаточен (структурный тест импортов 001 проходит автоматически). |
| V. Security (NON-NEGOTIABLE) | ✅ | Новых эндпоинтов нет; `now` доступен только за существующим Bearer-auth на `/mcp` (реестр → `build_server`); анонимных исключений не добавляется (перечень 001 исчерпывающий: только `GET /health`); секретов и токенов в фиче нет; `TZ` — не секрет. |

**Итог: нарушения отсутствуют** — Complexity Tracking не требуется.

## Project Structure

### Documentation (this feature)

```text
specs/002-now-tool/
├── plan.md              # Этот файл (/speckit.plan)
├── research.md          # Phase 0: решения R1–R9
├── data-model.md        # Phase 1: сущности ответа и таймзоны
├── quickstart.md        # Phase 1: сценарии верификации
├── contracts/
│   └── now-tool.md      # Контракт инструмента: схема, описание, ошибки
├── checklists/
│   └── requirements.md  # Чек-лист качества спеки (этап specify)
└── tasks.md             # Phase 2 (/speckit.tasks — НЕ создаётся сейчас)
```

### Source Code (repository root)

```text
src/webknife_mcp/
├── tools/
│   ├── reference.py     # без изменений (референс 001)
│   └── now.py           # НОВЫЙ: tool `now` — модели, current_time, register
├── registry.py          # +2 строки: импорт now, строка в TOOL_MODULES
├── server.py            # без изменений (ядро не знает об инструментах)
└── ...                  # config/secrets/__main__ без изменений

tests/
├── unit/
│   └── test_now.py      # НОВЫЙ: чистая current_time — формат, DST, TZ не задана, невалидная TZ
├── contract/
│   └── test_now_tool.py # НОВЫЙ: tools/list (схема, описание), вызов, isError
└── ...                  # существующие тесты проходят без модификаций (SC-002 001)

pyproject.toml           # + tzdata в [project.dependencies]
uv.lock                  # обновится через `uv add tzdata`
```

**Structure Decision**: структура каркаса 001 сохраняется без изменений —
tool добавляется по документированному паттерну (`contracts/tool-module.md`
001): новый самодостаточный модуль в `tools/` + одна запись в `TOOL_MODULES`.
Ядро сервера (`server.py`) и конфигурация (`config.toml`/`config.py`) не
затрагиваются: таймзона — переменная окружения `TZ`, не ключ конфигурации
(research.md R1). Структурные тесты изоляции (`tests/unit/test_tool_isolation.py`)
покрывают новый модуль автоматически (AST-анализ всех модулей `tools/`).

## Complexity Tracking

Нарушений конституции нет — раздел не заполняется.

## Phase 0 → Research

Решения зафиксированы в [research.md](./research.md): источник таймзоны
(`TZ`), поведение при невалидной `TZ`, зависимость `tzdata`, форма ответа
(Pydantic → `structuredContent`), единый момент на ответ, точность до
секунд, чтение `TZ` на каждый вызов, `isError`-семантика, стратегия тестов.
Все неизвестные Technical Context закрыты; NEEDS CLARIFICATION отсутствуют.

## Phase 1 → Design & Contracts

- [data-model.md](./data-model.md) — сущности `NowResult`, `NowLocal`,
  `ServerTimezone` (TZ), правила валидации и переходов состояний зоны.
- [contracts/now-tool.md](./contracts/now-tool.md) — контракт инструмента:
  имя, схема без параметров, JSON-схема ответа (подтверждена экспериментом),
  фиксированный текст description, семантика `TZ`, ошибки через `isError`.
- [quickstart.md](./quickstart.md) — верификация end-to-end: гейты, тесты,
  ручные сценарии TZ (задана/не задана/невалидна, DST).

**Constitution Check (post-design)**: повторная проверка по артефактам Phase
1 — нарушений нет: контракты сохраняют MCP-валидные схемы (I), описание и
ошибки — часть контракта (II), тесты спроектированы до реализации (III),
дизайн минимален — один модуль, две модели, одна функция (IV), новых
поверхностей атаки нет (V).