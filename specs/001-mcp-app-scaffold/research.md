# Research: Каркас MCP-приложения (mcp-app-scaffold)

**Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Результаты Phase 0: решения по техническим неизвестным. Формат:
Decision / Rationale / Alternatives considered. Все факты проверены 2026-12-24
(поиск + первичные источники), URL указан для каждого существенного факта.

## R1. FastMCP: версия и поверхность API

**Decision**: `fastmcp` 4.2.11 — актуальный стабильный (релиз 22.12.2026).
Используем: `FastMCP(name, auth=...)`, `@mcp.tool` (схема, валидация и
документация генерируются автоматически из Python-функции/Pydantic-моделей),
`mcp.run(transport="http", host=..., port=..., path=...,
host_origin_protection=..., allowed_hosts=...)`, `@mcp.custom_route` для
служебных эндпоинтов.

**Rationale**: конституция требует самостоятельный пакет `fastmcp` (PrefectHQ),
а не `MCPServer` из официального SDK — 4.x-линия это подтверждает: проект
самостоятельный, «FastMCP 1.0 was incorporated into the official MCP Python
SDK in 2024» (https://pypi.org/project/fastmcp/). Python: `>=3.11`,
классификаторы 3.11–3.15 — поддержка 3.14 есть. HTTP-деплой и кастомные
роуты: https://gofastmcp.com/docs/deployment/http.

**Alternatives considered**: официальный MCP SDK (`MCPServer`) — запрещён
конституцией; FastMCP 2.x/3.x — устаревшие линии (есть гайды миграции на 4.x,
https://gofastmcp.com/getting-started/upgrading/from-fastmcp-3).

## R2. Type checker — закрывает TODO(TYPE_CHECKER) конституции

**Decision**: **mypy** (актуальный стабильный — 2.5.0), запуск `uv run mypy`.
Зафиксируется в `pyproject.toml` при бутстрапе.

**Rationale**:
- Поддержка Python 3.14 с mypy 1.17: «Initial Support for Python 3.14 — Mypy
  is now tested on 3.14» (https://mypy.readthedocs.io/en/stable/changelog.html);
  с mypy 2.0 (май 2026) — параллельная проверка
  (https://pydevtools.com/blog/mypy-2-0-parallel-type-checking/).
- Чистый Python-пакет: ставится и запускается через uv без сторонних
  рантаймов — единственное требование конституции («всё окружение и
  зависимости — через uv»).
- Скорость на масштабе каркаса не критична.

**Alternatives considered**:
- **basedpyright**: ставится из PyPI/uv, Node поставляется через
  `nodejs-wheel-binaries` без системной установки
  (https://docs.basedpyright.com/v1.39.9/benefits-over-pyright/pypi-package-vscode-pinning/);
  строже дефолты, «лучший» по отзывам сообщества. Отклонён: утяжеляет venv
  рантаймом Node.js, быстро развивающийся форк — больше шума на старте (KISS).
- **pyrefly**: Rust, `pip install pyrefly`, 3.14+, очень быстрый
  (https://pyrefly.org/, https://github.com/pyrefly-org/pyrefly). Отклонён:
  статус WIP («Pyrefly is a work in progress» —
  https://news.ycombinator.com/item?id=43831524), меньше обкатан.
- **pyright** (pip-обёртка): «written in TypeScript, requiring node to be
  installed» (https://pypi.org/project/pyright/); использует системный Node
  или качает его в рантайме. Отклонён: худшая воспроизводимость в uv-воркфлоу.

## R3. uv + Python 3.14

**Decision**: `.python-version` = `3.14` (управляемый uv Python),
`requires-python = ">=3.14"` в `pyproject.toml`.

**Rationale**: uv устанавливает и использует управляемые версии 3.14
(https://astral.sh/blog/python-3.14,
https://docs.astral.sh/uv/guides/install-python/). Ruff и uv поддерживали
3.14 в день выхода стабильной версии (октябрь 2025) — вторичный источник:
https://pynions.com/python-linter.

**Alternatives considered**: системный Python 3.14 без uv-менеджмента —
отклонён (воспроизводимость, конституция: всё через uv).

## R4. Чтение config.toml

**Decision**: `tomllib` (стандартная библиотека, Python ≥3.11) + Pydantic-модель
с `extra="forbid"` — строгая валидация, неизвестные ключи/секции отклоняются
с именем ключа.

**Rationale**: нулевая зависимость; Pydantic уже в стеке (схемы инструментов,
конституция II); строгость покрывает edge case «неизвестные ключи» из спеки.

**Alternatives considered**: `pydantic-settings` с TOML-источником (единый
загрузчик) — отклонён: лишняя связанность, KISS; `dynaconf` — лишняя
зависимость.

## R5. Загрузка секретов (.env → переменные окружения)

**Decision**: `pydantic-settings`: `BaseSettings` c `env_file=".env"`,
`env_prefix="WEBKNIFE_MCP_"`; обязательные поля **без дефолтов**; валидатор
«непусто и не равно плейсхолдеру из `.env.example`».

**Rationale**: типизированная валидация с ошибкой, называющей переменную
(FR-007); `.env` уже исключён из git (`.gitignore`, строка 153 — проверено).
Прямая зависимость объявляется явно (не полагаемся на транзитивные — в
доках FastMCP env-конфигурация `FASTMCP_*` сделана в стиле
pydantic-settings, https://gofastmcp.com/docs/deployment/http, но прямой
зависимости fastmcp не проверяли).

**Alternatives considered**: `python-dotenv` (только `load_dotenv`, валидация
вручную) — отклонён: меньше контроля, больше собственного кода.

## R6. Паттерн изоляции инструментов

**Decision**: явный реестр — каждый инструмент: модуль
`src/webknife_mcp/tools/<name>.py` с `register(mcp: FastMCP)`;
`registry.py` содержит упорядоченный список модулей и проверяет
уникальность имён (FR-010).

**Rationale**: добавление инструмента = модуль + одна строка реестра
(≤2 файла — SC-002); отсутствие «магии» — KISS (конституция IV); явные
импорты упрощают тесты изоляции.

**Alternatives considered**: автообнаружение через `pkgutil` — отклонено
(неявные побочные эффекты, сложнее рассуждать об изоляции); глобальные
декораторы-регистрации при импорте — отклонено (связанность порядком
импортов, затрудняет тесты).

## R7. Bearer-аутентификация в каркасе

**Decision**: `StaticTokenVerifier` из `fastmcp.server.auth.providers.jwt`:
`FastMCP(name="webknife-mcp", auth=StaticTokenVerifier(tokens={TOKEN:
{"client_id": ...}}))`; токен — из `WEBKNIFE_MCP_AUTH_TOKEN` (env).
Клиенты шлют `Authorization: Bearer <token>`.

**Rationale**: конституция V (NON-NEGOTIABLE) буквально требует «статический
Bearer-токен» на всех запросах к MCP-эндпоинту — фреймворк-нативная реализация,
минимум кода. (https://gofastmcp.com/docs/servers/auth/token-verification)

**Оговорка**: доки FastMCP предупреждают — статические токены в открытом
виде «never be used in production», «designed exclusively for development
and testing». Спека ограничивает каркас локальной/разработческой средой
(Assumptions); продакшен-схема (JWT/introspection) — будущая фича, смена
схемы потребует амандмента конституции. Это осознанное ограничение, не
нарушение (см. план, Complexity Tracking).

**Alternatives considered**: `DebugTokenVerifier` — отклонён (принимает любой
нетокен, противоречит конституции); JWT/introspection — избыточно для
локального каркаса (YAGNI).

## R8. Host/Origin-валидация (DNS rebinding)

**Decision**: `host_origin_protection=True` + `allowed_hosts` (из конфига:
`server.host`, `localhost`, `127.0.0.1`) — конфигурацией, без своего кода.

**Rationale**: встроенная защита FastMCP: «protects localhost-bound servers
from DNS rebinding attacks… This request guard protects… Host and Origin
headers before requests reach MCP session handling»
(https://gofastmcp.com/docs/deployment/http#host-and-origin-protection).
Закрывает MUST конституции V по спецификации MCP. Дефолт `run()` на loopback —
`"auto"` (защита включена), но задаём явно для определённости.

**Alternatives considered**: свой Starlette-middleware — отклонён (дублирует
готовую функцию, KISS); доверие дефолту `"auto"` без явной настройки —
отклонено (неявное поведение).

## R9. Health check — решение отложено спекой, принято на планировании

**Decision**: включить. `@mcp.custom_route("/health", methods=["GET"])` →
200, JSON `{"status": "healthy", "service": "webknife-mcp"}`.
**Исчерпывающий перечень анонимных служебных эндпоинтов: только `GET /health`.**

**Rationale**: кастомные роуты «never protected by the server's
authentication middleware… by design — the primary use case for custom routes
is unauthenticated operational endpoints like health checks»
(https://gofastmcp.com/docs/deployment/http). Это ровно исключение,
разрешённое конституцией V («явно перечисленные служебные эндпоинты,
например, health check»). Помогает верификации SC-001 («сервер запущен»).

**Alternatives considered**: не включать (анонимных эндпоинтов нет вовсе) —
отклонено: усложняет проверку живости сервера без выигрыша.

## R10. isError и непроваливание исключений

**Decision**: ошибки вызова инструмента возвращаются как MCP-результат с
`isError: true` — это протокольный уровень MCP, который обеспечивает
FastMCP. В каркасе поведение подтверждается контрактовым/интеграционным
тестом на этапе реализации (не принимается на веру).

**Rationale**: транспортная спецификация MCP (https://modelcontextprotocol.io)
определяет error-результаты tools/call; FastMCP реализует протокол (R1).
Ошибки **старта** (конфиг/секреты/порт) — зона нашего кода:
человекочитаемое сообщение + ненулевой код выхода (FR-007).

**Alternatives considered**: не проверять — отклонено (конституция II
требует доказуемости).

## R11. Тестирование

**Decision**: `pytest` через `uv run pytest` (гейт конституции). Юнит-тесты —
config/secrets/registry без сети; интеграционные — запуск сервера и
HTTP-handshake через `fastmcp.Client` с Bearer-токеном; контрактовые — схемы
инструментов и isError.

**Rationale**: гейт конституции III; клиент FastMCP — штатный способ
проверки сервера (https://gofastmcp.com/docs/servers/testing,
https://gofastmcp.com/docs/clients/client).

**Alternatives considered**: только in-process клиент без HTTP — отклонён:
не проверяет транспорт и auth (требования конституции V).