# webknife-mcp
MCP server that gives AI agents extra web tools.

## Быстрый старт

Две команды из свежеклонированного репозитория (SC-001):

```bash
uv sync                  # окружение: зависимости строго из uv.lock
uv run webknife-mcp      # запуск MCP-сервера (streamable HTTP, http://127.0.0.1:8000/mcp)
```

Эквивалент запуска: `uv run python -m webknife_mcp`.

## Конфигурация и секреты

Разделение (FR-005/FR-006; конституция V):

| Где | Что содержит | Коммитится в git |
|-----|--------------|------------------|
| `config.toml` | не-секретные настройки (`[server]`: `host`, `port`) | да |
| `.env` | секреты (пока только `WEBKNIFE_MCP_AUTH_TOKEN`) | **нет** (исключён `.gitignore`) |
| `.env.example` | шаблон: ключи + плейсхолдеры | да |

Настройка секретов:

```bash
cp .env.example .env
# подставьте реальный токен (минимум 32 случайных символа):
# openssl rand -hex 32
```

Без `.env` (или с плейсхолдером `change-me`) сервер не стартует — ошибка
называет переменную `WEBKNIFE_MCP_AUTH_TOKEN`. Секреты никогда не логируются
и не включаются в сообщения об ошибках.

CLI-аргументы не предоставляются (YAGNI): конфигурация — только через
`config.toml`, секреты — только через переменные окружения; этот раздел
заменяет справкой `--help`.

## Структура проекта (FR-008)

```text
src/webknife_mcp/
├── __main__.py    # точка входа сервера (main): config → secrets → запуск
├── server.py      # фабрика FastMCP: Bearer-auth, Host/Origin-защита, GET /health
├── config.py      # загрузка config.toml (строгая валидация, tomllib + Pydantic)
├── secrets.py     # загрузка секретов (переменные окружения, без дефолтов)
├── registry.py    # реестр инструментов (уникальность имён; добавление — 1 строка)
└── tools/         # модули инструментов (изолированные; reference.py, now.py)
```

## Эндпоинты

- `POST /mcp` — MCP-эндпоинт (streamable HTTP); требуется заголовок
  `Authorization: Bearer <WEBKNIFE_MCP_AUTH_TOKEN>` (иначе 401).
- `GET /health` — проверка живости: `200 {"status": "healthy",
  "service": "webknife-mcp"}`; единственное анонимное исключение.

## Инструменты

| Tool | Назначение | Параметры |
|------|------------|-----------|
| `reference` | заглушка каркаса: подтверждение получения сообщения | `message` — текст (непустой) |
| `now` | текущие дата и время сервера: `utc` (ISO 8601, суффикс `Z`, первичный формат) + `local` (`datetime` с числовым offset + IANA `timezone`) | нет |

Таймзона сервера для `now` задаётся переменной окружения `TZ` (IANA-имя,
например `Europe/Moscow`); если не задана — `local` совпадает с `utc`
(`timezone` = `UTC`). Невалидная `TZ` → ответ инструмента с ошибкой
(`isError`), сервер остаётся работоспособным.

## Гейты качества

```bash
uv run ruff check .   # линтинг
uv run mypy src tests # проверка типов
uv run pytest         # тесты
```