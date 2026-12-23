# Implementation Plan: Каркас MCP-приложения (mcp-app-scaffold)

**Branch**: `001-mcp-app-scaffold` (имя фичи; фактическая ветка git — `main`,
отдельная ветка не создавалась: git-хук отсутствует) | **Date**: 2026-12-24 |
**Spec**: [spec.md](./spec.md)

## Summary

Каркас мультитула MCP-сервера: воспроизводимое uv-окружение (Python 3.14),
единая точка входа, запускающая FastMCP 4.x по streamable HTTP; явный реестр
инструментов с гарантией изоляции (добавление/удаление/изменение инструмента
не затрагивает остальные); разделение конфигурации (`config.toml`) и
секретов (`.env` → переменные окружения); Bearer-аутентификация и
Host/Origin-защита средствами фреймворка; служебный `GET /health`.
Бизнес-логики нет — только референс-инструмент-заглушка.

Технические решения и источники — в [research.md](./research.md) (R1–R11);
дизайн-артефакты — [data-model.md](./data-model.md), [contracts/](./contracts/),
[quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Python 3.14 (`.python-version` = `3.14`,
`requires-python = ">=3.14"`)

**Primary Dependencies**: `fastmcp` 4.2.11 (PrefectHQ; требует Python
>=3.11, классификаторы 3.11–3.15 — R1); `pydantic-settings` (прямая
зависимость, секреты — R5); Pydantic (через fastmcp); `tomllib` — stdlib.
Dev-группа: `pytest`, `ruff`, `mypy` (R2).

**Storage**: N/A — персистентности в каркасе нет.

**Testing**: `pytest` через `uv run pytest`; интеграционные тесты —
`fastmcp.Client` по HTTP с Bearer-токеном (R11).

**Target Platform**: локальная разработческая среда / одиночный сервер
(streamable HTTP); macOS и Linux.

**Project Type**: web-service — MCP-сервер, только streamable HTTP
(stdio не поддерживается — конституция I).

**Performance Goals**: N/A для каркаса — спека не задаёт перформанс-требований.

**Constraints**: конституция v1.0.0 — гейты `ruff` + проверка типов (`mypy`)
+ `pytest` только через `uv run`; секреты только через env; pip не
используется; версии фиксируются в `pyproject.toml` + `uv.lock`; Bearer на
MCP-эндпоинте; Host/Origin-валидация; валидация аргументов схемой до
выполнения.

**Scale/Scope**: каркас под «много tools»: реестр-паттерн масштабируется
линейно (один модуль + одна строка на инструмент); в каркасе — один
референсный инструмент.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Принцип / требование | Статус | Как обеспечено |
|---|----------------------|--------|----------------|
| I | MCP-First (NON-NEGOTIABLE) | ✅ PASS | `transport="http"` — только streamable HTTP, stdio отсутствует; `@mcp.tool` автоматически генерирует валидные схемы по спецификации MCP (R1) |
| II | Interface as Contract | ✅ PASS | Pydantic-схемы аргументов + LLM-описания (`@mcp.tool`); исключения инструментов → `isError` на протокольном уровне, подтверждается тестами (R10); ошибки старта — человекочитаемые, ненулевой exit code (FR-007) |
| III | Test-First (NON-NEGOTIABLE) | ✅ PASS | `pytest` + `ruff` + `mypy` только через `uv run`; TDD Red→Green→Refactor enforced в tasks |
| IV | Simplicity (KISS / YAGNI) | ✅ PASS | Явный реестр вместо автообнаружения (R6); `tomllib` без сторонних парсеров (R4); `run()` вместо отдельной ASGI-сборки; бизнес-логика в модулях, транспорт — тонкий адаптер |
| V | Security (NON-NEGOTIABLE) | ✅ PASS | `StaticTokenVerifier` — статический Bearer-токен, схема из конституции (R7); `host_origin_protection=True` + `allowed_hosts` — DNS rebinding MUST (R8); секреты только через env, без дефолтов (R5); аргументы валидируются Pydantic-схемой до выполнения; **исчерпывающий перечень анонимных исключений: `GET /health`** (R9) |
| — | Гейт: `ruff` + проверка типов + `pytest` через `uv run` | ✅ PASS | `ruff`, `mypy` (TODO(TYPE_CHECKER) закрыт — R2), `pytest` в dev-группе `pyproject.toml` |

**Вердикт до Phase 0**: PASS — нарушений, требующих обоснования, нет.

**Оговорка (не нарушение)**: `StaticTokenVerifier` по документации FastMCP
предназначен для разработки/тестов, «never be used in production» (R7).
Конституция V буквально требует статический Bearer-токен, а спека ограничивает
каркас локальной средой; миграция на продакшен-схему (JWT/introspection) —
будущая фича, при смене схемы требуется амандмент конституции.

**Re-check после Phase 1 (дизайн)**: ✅ PASS — решения R1–R11 не противоречат
принципам I–V; контракты фиксируют: 401 без токена на `/mcp`, `GET /health` —
единственное анонимное исключение, строгая валидация конфига, секреты без
дефолтов, ≤2 файла на добавление инструмента.

## Project Structure

### Documentation (this feature)

```text
specs/001-mcp-app-scaffold/
├── plan.md              # Этот файл (/speckit.plan)
├── research.md          # Phase 0 (решения R1–R11)
├── data-model.md        # Phase 1 (сущности и правила валидации)
├── quickstart.md        # Phase 1 (сценарии верификации)
├── contracts/           # Phase 1 (контракты интерфейсов)
│   ├── mcp-endpoint.md
│   ├── config-toml.md
│   ├── secrets-env.md
│   ├── cli-entrypoints.md
│   └── tool-module.md
└── tasks.md             # Phase 2 (/speckit.tasks — не создаётся этой командой)
```

### Source Code (repository root)

```text
pyproject.toml            # uv-проект: зависимости, [project.scripts],
                         # [tool.ruff], [tool.mypy], [tool.pytest.ini_options]
uv.lock                   # коммитится — единственный источник истины по версиям
.python-version           # 3.14 (управляемый uv Python)
config.toml               # не-секретная конфигурация (коммитится; FR-005/FR-006)
.env                      # секреты — уже игнорируется (.gitignore, стр. 153)
.env.example              # шаблон: ключи + плейсхолдеры (FR-006)
src/
└── webknife_mcp/
    ├── __init__.py
    ├── __main__.py       # точка входа: main() — загрузка config+secrets,
    │                     # сборка сервера, запуск; ошибки → понятное сообщение
    ├── config.py         # config.toml: tomllib + Pydantic-модель,
    │                     # строгая валидация (extra="forbid")
    ├── secrets.py        # pydantic-settings: обязательные env-переменные,
    │                     # без дефолтов, отклонение плейсхолдеров
    ├── server.py         # фабрика FastMCP: auth (StaticTokenVerifier),
    │                     # host_origin_protection, GET /health, регистрация
    │                     # инструментов; тонкий транспортный адаптер
    ├── registry.py       # реестр инструментов: упорядоченный список модулей,
    │                     # проверка уникальности имён (FR-010)
    └── tools/
        ├── __init__.py
        └── reference.py  # референс-инструмент-заглушка (FR-004):
                          # register(mcp) + @mcp.tool + Pydantic-схема
tests/
├── unit/                 # config, secrets, registry — без сети
├── integration/          # запуск сервера, HTTP-handshake, 401 без токена,
│                         # GET /health, изоляция (два инструмента-фикстуры)
└── contract/             # схемы инструментов, поведение isError
```

**Structure Decision**: src-layout — исключает случайные импорты из корня
репозитория, стандарт для uv-проектов (устанавливается как editable-пакет
через `[project.scripts]`). Единственный пакет `webknife_mcp` (имя проекта
`webknife-mcp`). Инструменты — изолированные модули в `tools/`, подключаемые
явным реестром (`registry.py`): гарантия FR-003 и бюджет правок ≤2 файла
(SC-002). Точка входа: конс-скрипт `webknife-mcp = webknife_mcp.__main__:main`
+ эквивалент `python -m webknife_mcp`. `tests/` повторяает
юнит/интеграция/контракт-разделение (R11).

## Complexity Tracking

Нарушений Конституционного гейта нет — секция не заполняется
(условие шаблона: «Fill ONLY if Constitution Check has violations»).