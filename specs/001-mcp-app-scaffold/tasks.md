# Tasks: Каркас MCP-приложения (mcp-app-scaffold)

**Input**: Дизайн-документы из `specs/001-mcp-app-scaffold/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R11), data-model.md,
contracts/, quickstart.md

**Tests**: ВКЛЮЧЕНЫ — конституция III (Test-First, NON-NEGOTIABLE):
Red → Green → Refactor. Тесты пишутся и запускаются (падение фиксируется) до
реализации; все запуски — только через `uv run`.

**Organization**: задачи сгруппированы по пользовательским историям (US1–US3
из spec.md) для независимой реализации и тестирования.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: можно исполнять параллельно (разные файлы, нет незавершённых
  зависимостей)
- **[Story]**: принадлежность пользовательской истории (US1, US2, US3);
  в фазах Setup / Foundational / Polish метка отсутствует
- Ссылки вида `data-model.md §N` — канонический источник ограничений поля
  (`Entity.field`); интерфейсные требования — в `contracts/*.md`

## Path Conventions

src-layout (решение структуры — plan.md): `src/webknife_mcp/` (пакет),
`tests/{unit,integration,contract}/`, корень репозитория — `pyproject.toml`,
`config.toml`, `.env.example`, `.python-version`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: инициализация uv-проекта и каталогов; воспроизводимое окружение
(FR-001, SC-001)

- [X] T001 Создать `pyproject.toml`: uv-проект `webknife-mcp`,
  `requires-python = ">=3.14"`; зависимости `fastmcp==4.2.11` (R1) и
  `pydantic-settings` (R5); dev-группа `pytest`, `ruff`, `mypy` (R2; mypy —
  закрытие TODO(TYPE_CHECKER)); `[project.scripts]`
  `webknife-mcp = "webknife_mcp.__main__:main"`; секции `[tool.ruff]`,
  `[tool.mypy]`, `[tool.pytest.ini_options]` — по plan.md (Technical Context,
  Project Structure)
- [X] T002 [P] Создать `.python-version` со значением `3.14` (R3;
  управляемый uv Python)
- [X] T003 [P] Создать каталог-скелет: `src/webknife_mcp/__init__.py`,
  `src/webknife_mcp/tools/__init__.py`, `tests/unit/`,
  `tests/integration/`, `tests/contract/`, `tests/conftest.py` (пустой) —
  по plan.md (Project Structure)
- [X] T004 [P] Создать `.env.example` (коммитится): только ключи +
  плейсхолдеры, без реальных значений — `WEBKNIFE_MCP_AUTH_TOKEN=change-me`
  и комментарий про `openssl rand -hex 32` (контракт
  `contracts/secrets-env.md`, раздел «Файлы»; FR-006)
- [X] T005 [P] Создать `config.toml` (коммитится, только не-секретные
  значения): `[server]` с `host = "127.0.0.1"`, `port = 8000` (контракт
  `contracts/config-toml.md`, раздел «Схема»; FR-005)
- [X] T006 Выполнить `uv sync`: создан `.venv`, сгенерирован `uv.lock`
  (коммитится — единственный источник истины по версиям), Python 3.14
  подхвачен uv автоматически, exit 0, без ручных правок (FR-001, SC-001;
  quickstart, шаг 1)
- [X] T007 [P] Создать смоук-тест `tests/unit/test_imports.py`:
  `import webknife_mcp` успешен после установки пакета (проверка
  editable-установки и src-layout)
- [X] T008 Базовый прогон гейтов: `uv run ruff check .`,
  `uv run mypy src tests`, `uv run pytest` — все exit 0 на скелете (FR-009;
  конституция III)

**Checkpoint**: окружение воспроизводимо (`uv sync`), гейты зелёные на пустом
скелете.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: слой конфигурации/секретов/реестра инструментов — общий
фундамент для всех историй. TDD: тесты (T009–T011) падают до реализации
(T012–T014).

**⚠️ CRITICAL**: ни одна пользовательская история не начинается раньше
завершения фазы

- [X] T009 [P] [RED] Юнит-тесты AppConfig — `tests/unit/test_config.py`:
  дефолты (`host = "127.0.0.1"`, `port = 8000`); файл отсутствует → ошибка
  с именем файла; неверный тип → имя ключа + ожидаемый тип; `port` вне
  1–65535 → имя ключа + диапазон; неизвестный ключ/секция → отклонён с
  именем ключа. Ограничения: `data-model.md §1` `AppConfig.server.host`,
  `AppConfig.server.port`; контракт `contracts/config-toml.md`
- [X] T010 [P] [RED] Юнит-тесты Secrets — `tests/unit/test_secrets.py`:
  `WEBKNIFE_MCP_AUTH_TOKEN` отсутствует → ошибка, называющая переменную;
  пустое значение → ошибка; значение = плейсхолдер `change-me` → ошибка;
  валидное значение → ок; в сообщении об ошибке только имя переменной, не
  значение токена. Ограничения: `data-model.md §2`
  `Secrets.WEBKNIFE_MCP_AUTH_TOKEN`; контракт `contracts/secrets-env.md`
- [X] T011 [P] [RED] Юнит-тесты ToolRegistry — `tests/unit/test_registry.py`:
  `register_all(mcp)` регистрирует инструменты с уникальными именами;
  дубликат имени → `ToolNameConflictError` с именами конфликтующих
  инструментов, до регистрации (FR-010); порядок детерминирован.
  Ограничения: `data-model.md §4` `ToolRegistry`, §3 `Tool.name`
- [X] T012 [P] [GREEN] Реализовать AppConfig + загрузчик в
  `src/webknife_mcp/config.py`: `tomllib` + Pydantic-модель
  `extra="forbid"`; поля — `AppConfig.server.host` (str, непустой, дефолт
  `"127.0.0.1"`) и `AppConfig.server.port` (int, 1–65535, дефолт 8000) по
  `data-model.md §1`; ошибки — по таблице контракта
  `contracts/config-toml.md` (файл отсутствует → имя файла + расположение;
  невалидное значение → имя ключа + тип/диапазон)
- [X] T013 [P] [GREEN] Реализовать Secrets в `src/webknife_mcp/secrets.py`:
  `pydantic-settings` `BaseSettings` с `env_file=".env"`,
  `env_prefix="WEBKNIFE_MCP_"` (R5); `Secrets.WEBKNIFE_MCP_AUTH_TOKEN`
  (`data-model.md §2`) — обязательное поле БЕЗ дефолта, валидатор «непусто и
  ≠ плейсхолдеру `change-me`»; токен никогда не логируется и не включается в
  сообщения об ошибках (`contracts/secrets-env.md`, «Запреты»)
- [X] T014 [P] [GREEN] Реализовать ToolRegistry + `ToolNameConflictError` в
  `src/webknife_mcp/registry.py`: упорядоченный (детерминированный) список
  модулей инструментов; `register_all(mcp)` проверяет уникальность
  `Tool.name` (`data-model.md §3–4`) ДО регистрации; при конфликте —
  сообщение с именами конфликтующих инструментов (FR-010; контракт
  `contracts/tool-module.md`, «Имена и конфликты»)
- [X] T015 Гейты после фазы: `uv run ruff check .`, `uv run mypy src tests`,
  `uv run pytest` (src/, tests/) — все exit 0 (конституция III)

**Checkpoint**: фундамент готов — историями можно заниматься параллельно
(после US1; см. Dependencies)

---

## Phase 3: User Story 1 - Воспроизводимое окружение и запуск сервера (Priority: P1) 🎯 MVP

**Goal**: `uv sync` → `uv run webknife-mcp` → сервер слушает адрес из
`config.toml`; `GET /health` → 200; `/mcp` — 401 без токена; ошибки старта —
понятные (US1, FR-001/FR-002/FR-007)

**Independent Test**: клонирование → команда установки → команда запуска →
процесс MCP-сервера запущен и принимает соединения по настроенному адресу;
тестируется без инструментов и бизнес-логики

### Tests for User Story 1 ⚠️ (сначала падают, затем реализация)

- [X] T016 [P] [US1] [RED] Интеграционные тесты HTTP-/end-поверхности —
  `tests/integration/test_server_http.py`: сервер слушает host:port из
  `config.toml` (US1-2); `GET /health` → 200 + JSON
  `{"status": "healthy", "service": "webknife-mcp"}` (R9); `POST /mcp` без
  токена и с неверным токеном → 401 (R7); запрос с недопустимым Host → 403
  (R8); успешный MCP-handshake через `fastmcp.Client` с Bearer-токеном
  (`tools/list`). Ограничения: `data-model.md §5` `Server`; контракт
  `contracts/mcp-endpoint.md`
- [X] T017 [P] [US1] [RED] Тесты ошибок запуска CLI —
  `tests/integration/test_cli_errors.py`: для каждой строки таблицы
  `contracts/cli-entrypoints.md` («Ошибки запуска») — `config.toml`
  отсутствует; невалидный/неизвестный ключ; токен отсутствует/пуст/плейсхолдер;
  порт занят → exit-код ≠ 0, сообщение называет причину, сервер не занимает
  порт (без частичного запуска — `data-model.md §5` `Server`, FR-007), стек-
  трейс пользователю не показывается

### Implementation for User Story 1

- [X] T018 [US1] [GREEN] Реализовать фабрику сервера в
  `src/webknife_mcp/server.py`: `FastMCP(name="webknife-mcp",
  auth=StaticTokenVerifier(tokens={...}))` из `Secrets` (R7;
  `fastmcp.server.auth.providers.jwt`); `host_origin_protection=True` +
  `allowed_hosts` = [`AppConfig.server.host`, `"localhost"`, `"127.0.0.1"`]
  (`data-model.md §1`, §5; R8); кастомный роут `@mcp.custom_route("/health",
  methods=["GET"])` → 200 + JSON (R9); вызов
  `ToolRegistry.register_all(mcp)` (`data-model.md §4–5`); тонкий транспортный
  адаптер, без специфичной логики инструментов (конституция IV; контракт
  `contracts/mcp-endpoint.md`) — зависит от T016
- [X] T019 [US1] [GREEN] Реализовать точку входа в
  `src/webknife_mcp/__main__.py`: `main()` — загрузка config → secrets →
  сборка сервера → `mcp.run(transport="http", host=..., port=...,
  host_origin_protection=..., allowed_hosts=...)` (последовательность старта —
  `data-model.md §5`; R1); ошибки любого шага → человекочитаемое сообщение +
  exit-код ≠ 0, без частичного запуска (FR-007; контракт
  `contracts/cli-entrypoints.md`); эквивалентный запуск
  `uv run python -m webknife_mcp` — зависит от T018
- [X] T020 [US1] Ручная верификация quickstart, шаги 1–5 (`specs/001-
  mcp-app-scaffold/quickstart.md`): `uv sync`; `cp .env.example .env` +
  случайный токен; `uv run webknife-mcp` (и `uv run python -m webknife_mcp`);
  `curl -i http://127.0.0.1:8000/health` → 200; `POST /mcp` без токена → 401,
  с токеном → не 401 (SC-001) — зависит от T019

**Checkpoint**: MVP — сервер запускается одной командой, слушает адрес из
конфига, `/health` жив, `/mcp` защищён, ошибки старта понятны.

---

## Phase 4: User Story 2 - Изолированные инструменты (Priority: P1)

**Goal**: референс-инструмент-заглушка по документированному паттерну;
добавление/удаление/изменение инструмента не затрагивает остальные; конфликт
имён обнаружен на старте (US2, FR-003/FR-004/FR-010, SC-002/SC-005)

**Independent Test**: добавление инструмента требует правок только его модуля
и регистрации; автоматические проверки проходят без изменений в других
модулях; после удаления инструмента сервер работоспособен

**Note**: интеграционные тесты используют фабрику сервера из US1 (T018) —
фаза начинается после T018/T019; от US1-CLI-обвязки не зависит.

### Tests for User Story 2 ⚠️ (сначала падают, затем реализация)

- [X] T021 [P] [US2] [RED] Контрактные тесты инструмента —
  `tests/contract/test_tool_schema.py`: референс-инструмент виден в
  `tools/list` с валидной JSON Schema (`Tool.input_schema` — Pydantic-модель)
  и непустым LLM-читаемым `Tool.description` (`data-model.md §3`;
  конституция II); фикстур-инструмент, бросающий исключение, → результат
  `tools/call` с `isError: true`, исключение клиенту не утекает (R10;
  контракт `contracts/tool-module.md`, «Ошибки внутри инструмента»)
- [X] T022 [P] [US2] [RED] Структурный тест импортов —
  `tests/unit/test_tool_isolation.py`: ни один модуль `src/webknife_mcp/tools/`
  не импортирует другие модули `tools/` (`Tool.module` — самодостаточен,
  `data-model.md §3`; AST-анализ); `src/webknife_mcp/server.py` не содержит
  имён/логики конкретных инструментов (контракт `contracts/tool-module.md`,
  «Инварианты изоляции»)
- [X] T023 [P] [US2] [RED] Тесты изоляции и конфликтов —
  `tests/integration/test_tool_isolation.py`: два инструмента-фикстура в
  реестре — изменение одного не меняет поведение второго (его тесты проходят
  без модификаций, US2-3); два инструмента с одинаковым `Tool.name`
  (`data-model.md §3`) → `ToolNameConflictError` на старте, сервер не
  стартует (US2-4, FR-010); удаление референс-инструмента (модуль + строка
  реестра) → сервер остаётся работоспособным (US2-2, SC-005)

### Implementation for User Story 2

- [X] T024 [US2] [GREEN] Реализовать референс-заглушку в
  `src/webknife_mcp/tools/reference.py` (FR-004): `register(mcp: FastMCP) ->
  None` + `@mcp.tool` с Pydantic-схемой аргументов
  (`Tool.input_schema`, `data-model.md §3`) и намеренно написанным
  LLM-описанием (`Tool.description`); без бизнес-логики; копируемый
  минимальный образец (контракт `contracts/tool-module.md`, «Паттерн») —
  зависит от T021
- [X] T025 [US2] [GREEN] Добавить `tools/reference` в упорядоченный список
  `src/webknife_mcp/registry.py` — ровно одна строка; суммарный бюджет правок
  добавления инструмента ≤ 2 файла (SC-002; контракт
  `contracts/tool-module.md`) — зависит от T024
- [X] T026 [US2] Верификация бюджета и сценариев изоляции — quickstart, шаг
  7 (`specs/001-mcp-app-scaffold/quickstart.md`): создать временный
  тест-инструмент (модуль `src/webknife_mcp/tools/<test-tool>.py` + одна
  строка в `registry.py`) → `git diff --stat` показывает ≤ 2 файла,
  `uv run pytest` зелёный без модификаций чужих тестов (SC-002); конфликт
  имён → ошибка старта с именами (FR-010); удалить временный инструмент →
  сервер стартует, гейты проходят (SC-005) — зависит от T025

**Checkpoint**: изоляция инструментов доказана тестами; конфликт имён
блокирует старт; удаление инструмента безопасно.

---

## Phase 5: User Story 3 - Разделение конфигурации и секретов (Priority: P2)

**Goal**: не-секретные настройки — в `config.toml`, секреты — только в
переменных окружения (`.env`); шаблон `.env.example` (создан в T004)
позволяет новому разработчику создать свой файл; отсутствующая переменная →
понятная ошибка (US3, FR-005/FR-006/FR-007, SC-003/SC-004)

**Independent Test**: сервер стартует с конфигурацией из файла и секретами из
переменных окружения; проверка отслеживаемых файлов не находит реальных
секретов; отсутствующая обязательная переменная даёт понятную ошибку при
запуске

**Note**: модели AppConfig/Secrets реализованы в Foundational (T012/T013);
фаза добавляет интеграционную верификацию поведения на старте, гигиену
секретов и документацию.

### Tests for User Story 3 ⚠️ (сначала падают, затем реализация)

- [X] T027 [P] [US3] [RED] Интеграционные тесты секретов на старте —
  `tests/integration/test_secrets_startup.py`: сервер не стартует при
  отсутствии / пустом значении / плейсхолдере `change-me`
  `WEBKNIFE_MCP_AUTH_TOKEN` (`data-model.md §2`
  `Secrets.WEBKNIFE_MCP_AUTH_TOKEN`) — ошибка называет переменную, подстановка
  дефолта/плейсхолдера невозможна (US3-4, FR-007); секреты читаются только из
  env/`.env`, не из `config.toml` (US3-2, FR-005; контракт
  `contracts/secrets-env.md`)
- [X] T028 [P] [US3] [RED] Тесты гигиены секретов —
  `tests/unit/test_secrets_hygiene.py` (SC-003): `.env` не отслеживается git
  (`git ls-files` / `git check-ignore`); `.env.example` отслеживается и
  содержит только плейсхолдеры; отслеживаемые файлы (`git ls-files`, включая
  `config.toml`) не содержат значений, похожих на секреты (FR-006;
  `contracts/secrets-env.md`, «Запреты»)

### Implementation for User Story 3

- [X] T029 [P] [US3] Документация — `README.md`: раздел «Конфигурация и
  секреты» — `config.toml` (не-секреты, коммитится) vs `.env` (секреты,
  игнорируется); `cp .env.example .env` + `openssl rand -hex 32`; две команды
  установки/запуска (`uv sync`, `uv run webknife-mcp`) — SC-001, FR-008;
  справочная информация вместо `--help` (`contracts/cli-entrypoints.md`)
- [X] T030 [US3] Ручная верификация — quickstart, шаги 2 и 8
  (`specs/001-mcp-app-scaffold/quickstart.md`): без `.env` / пустой `.env` /
  токен = `change-me` → ошибка старта с именем переменной; `.env` не виден в
  `git status` (US3-3) — зависит от T027, T028

**Checkpoint**: разделение конфигурации и секретов работает end-to-end и
проверяется автоматически; секреты не утекают в git.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: финальное качество и сквозная верификация фичи

- [X] T031 [P] Чистовой проход: согласованность нейминга (модули, тесты,
  описания инструментов), отсутствие неиспользуемого кода и остатков в
  `src/webknife_mcp/` и `tests/` (конституция IV)
- [X] T032 Финальные гейты: `uv run ruff check .`, `uv run mypy src tests`,
  `uv run pytest` — все exit 0 (FR-009; конституция III: изменение не
  завершено, пока гейт не зелёный)
- [X] T033 Полная верификация quickstart (`specs/001-mcp-app-scaffold/
  quickstart.md`): шаги 1–8 + «Definition of done каркаса» — все FR покрыты
  тестами или проверками

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: без зависимостей — старт сразу
- **Foundational (Phase 2)**: зависит от Setup (T006 — окружение) —
  БЛОКИРУЕТ все пользовательские истории
- **US1 (Phase 3)**: после Foundational (T015)
- **US2 (Phase 4)**: после Foundational + T018/T019 (интеграционные тесты
  используют фабрику сервера); от остального UI-скелета US1 не зависит
- **US3 (Phase 5)**: после Foundational + T019 (тесты запуска через точку
  входа); параллельна US2 (разные файлы тестов)
- **Polish (Phase 6)**: после завершения всех историй

### User Story Dependencies

- **US1 (P1)**: стартует после Foundational — зависимостей от других историй
  нет
- **US2 (P1)**: использует фабрику сервера US1 (T018); тестируется независимо
  (фикстуры инструментов), MCP-логика US1 не затрагивается
- **US3 (P2)**: использует точку входа US1 (T019); независимо от US2

### Within Each User Story

- Тесты (RED) пишутся и ДОЛЖНЫ упасть до реализации (GREEN) — конституция III
- [P]-тесты внутри истории исполняются параллельно
- Реализация → ручная верификация (quickstart)

### Parallel Opportunities

- Setup: T002–T005 параллельно (разные файлы)
- Foundational: T009–T011 (RED) параллельно; затем T012–T014 (GREEN)
  параллельно (разные модули)
- US2 и US3 параллельны после US1 (разные файлы тестов)
- T021–T023 параллельно; T027–T029 параллельно

---

## Parallel Example: User Story 2

```bash
# RED-тесты US2 запускаются вместе (разные файлы):
Task: "Контрактные тесты инструмента в tests/contract/test_tool_schema.py"
Task: "Структурный тест импортов в tests/unit/test_tool_isolation.py"
Task: "Тесты изоляции и конфликтов в tests/integration/test_tool_isolation.py"

# затем последовательно (TDD):
Реализация: tools/reference.py → строка реестра → верификация шага 7
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup — окружение и гейты на скелете
2. Phase 2: Foundational — config/secrets/registry (БЛОКИРУЕТ всё)
3. Phase 3: US1 — сервер запускается, слушает, `/health` + 401 на `/mcp`
4. **STOP и ВАЛИДИРОВАТЬ**: quickstart, шаги 1–5
5. Demo: `uv run webknife-mcp` + `curl /health`

### Incremental Delivery

1. Setup + Foundational → фундамент готов
2. + US1 → рабочий сервер-каркас (MVP) → демо
3. + US2 → изолированные инструменты + референс-паттерн → демо
4. + US3 → гигиена секретов end-to-end + документация → демо
5. Polish → финальные гейты и полная верификация

### Parallel Team Strategy

При нескольких исполнителях: после T019 (US1) — один исполнитель US2
(tools/), другой US3 (секреты/доки); тестовые файлы не пересекаются.

---

## Notes

- [P] = разные файлы, нет незавершённых зависимостей
- [Story] привязывает задачу к истории для трассируемости (FR/SC/US из
  spec.md)
- RED-тесты обязательно фиксируют падение до реализации (конституция III)
- Ограничения полей не дублируются: канон — `data-model.md`, ссылки вида
  `Entity.field` в задачах указывают на него
- Секреты не попадают в код, коммиты и логи (конституция V); `.env` уже в
  `.gitignore` (строка 153)
- Коммиты — по явной команде пользователя (AGENTS.md), в задачах не
  планируются
- Остановка на любом checkpoint допустима для независимой верификации

---

## Phase 7: Convergence

**Purpose**: остаточные разрывы между артефактами фичи и текущим состоянием
кода по итогам `/speckit.converge` (2026-12-24). Задачи добавляются только в
конец файла; существующие фазы и задачи не изменяются. Поведение всех FR/SC
удовлетворяет; находки — тестовое/документационное покрытие (все LOW).

- [X] T034 [RED→GREEN] Добавить автотест edge case «модуль инструмента не
  загружается»: фикстур-модуль с битым импортом (или модуль, чей `register()`
  бросает) → сборка сервера/CLI-запуск завершается ошибкой (ненулевой код
  выхода), порт не занят, «тихий» пропуск регистрации исключён (спека,
  «Edge Cases»; конституция III: поведение не считается завершённым без
  теста) (missing)
- [X] T035 Актуализировать устаревшие комментарии в
  `tests/integration/test_server_http.py`: докстринг «недопустимым Host →
  403» → 421 (исправленный контракт `contracts/mcp-endpoint.md`; тест
  `test_bad_host_returns_421` уже ассертит 421); «На этапе US1 реестр пуст»
  → в реестре зарегистрирован `reference` (контракт
  `contracts/mcp-endpoint.md`) (partial)
- [X] T036 В HTTP-тесте handshake
  (`tests/integration/test_server_http.py::test_handshake_with_token_lists_tools`)
  ассертить, что `tools/list` содержит `reference` — сквозная проверка на
  HTTP-пути (CLI → config → secrets → сборка → `tools/list`) по контракту
  `contracts/mcp-endpoint.md` («Верификация») и quickstart, шаг 5; сейчас
  наличие `reference` проверено только in-process
  (`tests/integration/test_tool_isolation.py`) (partial)
