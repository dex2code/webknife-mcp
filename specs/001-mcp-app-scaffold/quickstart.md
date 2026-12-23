# Quickstart: верификация каркаса (001-mcp-app-scaffold)

**Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Сценарии проверки фичи end-to-end. Контракты — в [contracts/](./contracts/),
сущности — в [data-model.md](./data-model.md), решения — в
[research.md](./research.md). Реализация — в `tasks.md` (этап `/speckit.tasks`).

## Prerequisites

- Установленный `uv` (любой актуальный способ установки; Python 3.14 uv
  поставит сам — `.python-version`, R3).
- `curl` для HTTP-проверок.

## 1. Установка окружения (FR-001, SC-001)

```bash
uv sync
```

**Ожидаемо**: `.venv` создан, зависимости установлены строго по `uv.lock`,
Python 3.14 подхвачен uv автоматически, exit 0, без ручных правок.

## 2. Секреты (FR-005, FR-006)

```bash
cp .env.example .env
# отредактировать .env: подставить случайный WEBKNIFE_MCP_AUTH_TOKEN
# (например: openssl rand -hex 32)
```

**Ожидаемо**: без `.env` (или без токена) сервер не стартует — ошибка
называет `WEBKNIFE_MCP_AUTH_TOKEN` (контракт:
[secrets-env.md](./contracts/secrets-env.md)). `.env` не виден в
`git status` (исключён из версий).

## 3. Запуск сервера (FR-002, SC-001)

```bash
uv run webknife-mcp
```

**Ожидаемо**: процесс стартовал, слушает `http://127.0.0.1:8000`
(значения из `config.toml`), в логах — сообщение об успешном запуске.
Эквивалент: `uv run python -m webknife_mcp`.

## 4. Health check (R9)

```bash
curl -i http://127.0.0.1:8000/health
```

**Ожидаемо**: HTTP 200, JSON `{"status": "healthy", "service": "webknife-mcp"}`.

## 5. MCP-эндпоинт: аутентификация (конституция V)

```bash
# без токена:
curl -i -X POST http://127.0.0.1:8000/mcp \
  -H 'Content-Type: application/json' -d '{}'

# с токеном (из .env):
curl -i -X POST http://127.0.0.1:8000/mcp \
  -H "Authorization: Bearer $WEBKNIFE_MCP_AUTH_TOKEN" \
  -H 'Content-Type: application/json' -d '{}'
```

**Ожидаемо**: без токена — **401**; с валидным токеном — **не 401**
(ответ протокольного уровня: JSON-RPC ошибка/успех — аутентификация пройдена,
эндпоинт жив). Полный MCP-handshake (`tools/list` содержит
`reference`-инструмент) — интеграционный тест:

```bash
uv run pytest tests/integration
```

## 6. Гейты качества (FR-009, конституция III)

```bash
uv run ruff check .
uv run mypy src tests
uv run pytest
```

**Ожидаемо**: все три команды — exit 0, без нарушений и ошибок типов.

## 7. Изоляция инструментов (US2, SC-002, SC-005)

- **Добавление**: создать `src/webknife_mcp/tools/<test-tool>.py` + одна
  строка в `registry.py` → правки ≤2 файлов; `uv run pytest` — зелёный без
  модификаций чужих тестов (контракт:
  [tool-module.md](./contracts/tool-module.md)).
- **Конфликт имён**: зарегистрировать два инструмента с одинаковым именем →
  сервер не стартует, ошибка называет конфликт (FR-010).
- **Удаление**: убрать референс-инструмент (модуль + строка реестра) →
  сервер стартует, гейты проходят (SC-005).

## 8. Ошибочные сценарии (FR-007, edge cases)

| Воздействие | Ожидаемо |
|-------------|----------|
| Удалить/испортить `config.toml` | ошибка с именем файла/ключа, exit ≠ 0, порт не занят |
| Неизвестный ключ в `config.toml` | ошибка с именем ключа |
| Пустой `.env` / токен = `change-me` | ошибка с именем переменной, сервер не стартует |
| Занятый порт (второй запуск) | понятная ошибка про адрес/порт |

## Definition of done каркаса

Все шаги 1–8 воспроизводимы; гейты (шаг 6) зелёные; спека
([spec.md](./spec.md)) — все FR покрыты тестами или проверками выше.