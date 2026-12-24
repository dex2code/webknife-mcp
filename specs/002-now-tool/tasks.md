# Tasks: Tool `now` — текущие дата и время сервера

**Input**: Дизайн-документы из `specs/002-now-tool/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R9), data-model.md,
contracts/now-tool.md, quickstart.md

**Tests**: ВКЛЮЧЕНЫ — конституция III (Test-First, NON-NEGOTIABLE):
Red → Green → Refactor; FR-009 спеки явно требует тесты (happy path, формат,
TZ не задана). Тесты пишутся и запускаются (падение фиксируется) до
реализации; все запуски — только через `uv run`.

**Organization**: задачи сгруппированы по пользовательским историям (US1–US3
из spec.md). Все истории инкрементально расширяют один инструмент `now`
(модуль `src/webknife_mcp/tools/now.py`), поэтому фазы US1 → US2 → US3
последовательны (US2/US3 дополняют тест-файлы и модуль US1).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: можно исполнять параллельно (разные файлы, нет незавершённых
  зависимостей)
- **[Story]**: принадлежность пользовательской истории (US1, US2, US3);
  в фазах Setup / Foundational / Polish метка отсутствует
- **[RED]** / **[GREEN]**: фаза TDD — падение / реализация (конституция III)
- Ссылки вида `data-model.md §N` — канонический источник ограничений поля
  (`Entity.field`); интерфейсные требования — в `contracts/now-tool.md`;
  технические решения — в `research.md` (R1–R9)

## Path Conventions

src-layout (наследует 001): `src/webknife_mcp/` (пакет),
`tests/{unit,contract}/`; корень репозитория — `pyproject.toml`, `uv.lock`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: зависимость `tzdata` (R3) и зелёная точка отсчёта перед TDD

- [X] T001 Добавить зависимость `tzdata` командой `uv add tzdata`:
  `pyproject.toml` ([project.dependencies]) + обновлённый `uv.lock`
  (единственный источник истины по версиям; конституция: воспроизводимость);
  затем `uv sync` — exit 0 (research.md R3 — детерминированное разрешение
  IANA-зон на всех платформах; quickstart, шаг 1)
- [X] T002 Базовый прогон гейтов на текущем состоянии: `uv run ruff check .`,
  `uv run mypy src tests`, `uv run pytest` — все exit 0 (конституция III:
  стартуем с зелёного каркаса 001)

**Checkpoint**: окружение с `tzdata`; гейты зелёные до начала TDD.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: блокирующих задач нет — фундамент (реестр инструментов с
проверкой уникальности имён, паттерн модуля инструмента, структура тестов,
фабрика сервера, гейты) заложен каркасом 001 и не изменяется этой фичей
(plan.md, Project Structure; контракт 001 `contracts/tool-module.md`).
Модуль `now.py` создаётся в US1 по TDD (конституция III: реализация — только
после падающего теста), поэтому общего кодового фундамента у историй нет.

**⚠️ CRITICAL**: фаза тривиально завершена — истории стартуют с Phase 3.

---

## Phase 3: User Story 1 - Модель получает текущее время (Priority: P1) 🎯 MVP

**Goal**: LLM-клиент вызывает tool `now` (без параметров) и получает ответ с
двумя полями: `utc` (ISO 8601 + `Z`, первичный формат) и `local`
(`datetime` с числовым offset + IANA-имя зоны); offset соответствует зоне
(включая DST); момент отражает вызов (US1, FR-001–FR-004, FR-006, FR-008,
SC-001/SC-002/SC-005)

**Independent Test**: in-process клиент (`fastmcp.Client`): `tools/list`
показывает `now` с валидной пустой `input_schema` и описанием-контрактом;
вызов `{}` при заданной `TZ` → `structured_content` с обоими полями,
форматы валидны; юнит-тесты `current_time` с зафиксированным моментом —
форматы и DST-оффсеты

**Note (TDD-инкремент)**: в этой фазе инструмент работает при заданной `TZ`;
поведение при незаданной `TZ` добавляется в US2, обработка невалидной `TZ` —
в US3 (каждая история даёт честный red → green).

### Tests for User Story 1 ⚠️ (сначала падают, затем реализация)

- [X] T003 [P] [US1] [RED] Юнит-тесты чистой функции `current_time` —
  `tests/unit/test_now.py`: формат `utc` — regex
  `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$`; формат `local.datetime` — regex
  `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$` (числовой offset);
  DST: зафиксированный летний момент (`2026-07-15T12:00:00Z`) +
  `America/New_York` → offset `-04:00`, зимний момент → `-05:00`;
  `Europe/Moscow` → `+03:00`; единый момент: `utc` и `local.datetime` — один
  и тот же инстант (без микросекунд). Ограничения: `data-model.md §1`
  `NowResult.utc`, `§1` `NowResult.local`, `§2` `NowLocal.datetime`, `§2`
  `NowLocal.timezone`; контракт `contracts/now-tool.md` («Формат ответа»,
  таблица форматов); research.md R6, R8. Падение: модуль не существует
- [X] T004 [P] [US1] [RED] Контрактные тесты инструмента —
  `tests/contract/test_now_tool.py` (образец — `tests/contract/
  test_tool_schema.py`: `fastmcp.Client` in-process, `raise_on_error=False`):
  `now` виден в `tools/list`; `input_schema` = валидный объект без параметров
  (`{"type": "object", "additionalProperties": false, "properties": {}}`);
  `description` непустой и содержит три пункта контракта: `Z`/первичный
  формат, `local` + `timezone` (время и зона сервера), «таймзона не задана →
  `local` совпадает с `utc`» (SC-005; FR-006); вызов `{}` при
  `monkeypatch.setenv("TZ", "Europe/Moscow")` → `is_error` False,
  `structured_content` содержит оба поля, форматы валидны (US1-1–US1-4);
  два вызова с интервалом ~1.1 c → моменты различаются, время не «заморожено»
  (FR-008, US1-5); tool зарегистрирован в боевом реестре:
  `registry.register_all(FastMCP(...))` → `tools/list` содержит `now` (FR-001).
  Ограничения: `data-model.md §4` `Tool.now` (`name`, `description`,
  `input_schema`, `output_schema`, `module`); контракт
  `contracts/now-tool.md` («Имя и описание» — фиксированный текст,
  «Схема аргументов», «Формат ответа»); research.md R4, R5. Падение: модуль
  не существует / не зарегистрирован в реестре

### Implementation for User Story 1

- [X] T005 [US1] [GREEN] Реализовать модуль инструмента —
  `src/webknife_mcp/tools/now.py` (самодостаточный: импорты только
  stdlib/pydantic/fastmcp — инвариант изоляции 001, `data-model.md §4`
  `Tool.now.module`; research.md R8):
  - Pydantic-модели `NowResult` (`utc: str`, `local: NowLocal`) и
    `NowLocal` (`datetime: str`, `timezone: str`) — типы и форматы по
    `data-model.md §1` `NowResult.utc`, `§1` `NowResult.local`, `§2`
    `NowLocal.datetime`, `§2` `NowLocal.timezone` (таблица контракта
    `contracts/now-tool.md`, «Формат ответа»);
  - чистая функция `current_time(tz_name: str, *, moment: datetime | None =
    None) -> NowResult`: ОДИН момент вызова (`moment` или
    `datetime.now(timezone.utc)`), `microsecond=0`; `utc` — `isoformat()` с
    заменой `+00:00` → `Z`; `local.datetime` —
    `moment.astimezone(ZoneInfo(tz_name)).isoformat()`; `local.timezone` =
    `tz_name` (research.md R6; `data-model.md §1–2`);
  - константа `NOW_DESCRIPTION` — фиксированный текст из контракта
    `contracts/now-tool.md` («Имя и описание»);
  - `register(mcp: FastMCP) -> None`: `@mcp.tool(name="now",
    description=NOW_DESCRIPTION)`; функция без параметров; чтение `TZ` на
    каждый вызов: `os.environ.get("TZ") or ""` (research.md R1;
    `data-model.md §3` `ServerTimezone` — чтение без кеша).
    Зависит от T003, T004
- [X] T006 [US1] [GREEN] Зарегистрировать инструмент —
  `src/webknife_mcp/registry.py`: импорт `from webknife_mcp.tools import now`
  + строка `now` в упорядоченный список `TOOL_MODULES`; суммарный бюджет
  правок добавления инструмента ≤ 2 файла исходного кода (SC-002 001;
  контракт 001 `contracts/tool-module.md`, «Паттерн»; `data-model.md §4`
  `Tool.now`) — зависит от T005
- [X] T007 [US1] Гейты фазы: `uv run ruff check .`, `uv run mypy src tests`,
  `uv run pytest` — все exit 0; тесты 001 проходят БЕЗ модификаций
  ( изоляция: структурный тест `tests/unit/test_tool_isolation.py`
  автоматически покрывает новый модуль `now.py`; существующие ассерты
  `tools/list` — инклюзивные) (FR-010; конституция III; SC-002 001) — зависит
  от T006

**Checkpoint**: MVP — tool `now` работает при заданной `TZ`: оба поля,
форматы и DST-оффсеты доказаны тестами, регистрация в реестре ≤ 2 файлов,
гейты зелёные. (Поведение при незаданной `TZ` — US2.)

---

## Phase 4: User Story 2 - Поведение при незаданной таймзоне сервера (Priority: P2)

**Goal**: если `TZ` не задана (отсутствует или пуста), `local` совпадает с
`utc`: тот же момент, offset `+00:00`, `timezone` = `UTC`; поведение
детерминировано; описание инструмента это объясняет (US2, FR-005, SC-003/
SC-005)

**Independent Test**: `monkeypatch.delenv("TZ")` / `env -u TZ` → вызов `now`
→ `is_error` False, `local.datetime` — тот же момент что `utc`, `timezone` =
`UTC`; юнит-тест `current_time(None, moment=...)`

### Tests for User Story 2 ⚠️ (сначала падают, затем реализация)

- [X] T008 [P] [US2] [RED] Юнит-тесты `current_time` при незаданной зоне —
  дополнить `tests/unit/test_now.py`: `current_time(None, moment=
  <фиксированный момент>)` → `local.datetime` = тот же момент с offset
  `+00:00`, `local.timezone` = `"UTC"`, `utc` не меняется (US2-1; FR-005).
  Ограничения: `data-model.md §3` `ServerTimezone` (состояние «отсутствует
  или пуста»), `§2` `NowLocal.timezone` (значение `UTC` при незаданной
  `TZ`); контракт `contracts/now-tool.md` («Формат ответа», таблица `TZ`).
  Падение: сигнатура `current_time(tz_name: str)` не принимает `None`
- [X] T009 [P] [US2] [RED] Контрактные тесты при незаданной `TZ` —
  дополнить `tests/contract/test_now_tool.py`: `monkeypatch.delenv("TZ",
  raising=False)` → вызов `{}` → `is_error` False; `structured_content`:
  `local.datetime` — тот же момент что `utc` (offset `+00:00`),
  `local.timezone` = `"UTC"` (US2-1, FR-005); `description` содержит пункт
  «если таймзона сервера не задана … `local` совпадает с `utc`» (US2-2,
  FR-006, SC-005). Ограничения: `data-model.md §3` `ServerTimezone`, `§4`
  `Tool.now.description`; контракт `contracts/now-tool.md` («Формат ответа»,
  «Имя и описание»). Падение: при незаданной `TZ` инструмент возвращает
  ошибку (инкремент US1) — не `local` = `utc`

### Implementation for User Story 2

- [X] T010 [US2] [GREEN] Расширить ветку «зона не задана» —
  `src/webknife_mcp/tools/now.py`: сигнатура `current_time(tz_name: str |
  None, ...)`; `None` → зона `UTC` (`local.datetime` с offset `+00:00`,
  `local.timezone` = `"UTC"` — `data-model.md §3` `ServerTimezone`, состояние
  «отсутствует или пуста»); в `register`: `tz_name = os.environ.get("TZ") or
  None` (пустая строка приравнена к «не задана»; research.md R1). Существующие
  тесты US1 не затрагиваются — зависит от T008, T009
- [X] T011 [US2] Гейты фазы + ручная верификация: `uv run ruff check .`,
  `uv run mypy src tests`, `uv run pytest` — exit 0 (все тесты US1–US2
  зелёные); quickstart, шаг 5 (`env -u TZ` + скрипт вызова): `local` = `utc`,
  `timezone` = `UTC` (SC-003) — зависит от T010

**Checkpoint**: US1 + US2 работают независимо: при заданной `TZ` — локальное
время с корректным offset; при незаданной — детерминированный `local` = `utc`.

---

## Phase 5: User Story 3 - Ошибки не утекают клиенту (Priority: P2)

**Goal**: невалидная `TZ` и любые внутренние сбои инструмента возвращаются
клиенту через `isError` с понятным сообщением; стек-трейс не утекает;
сервер остаётся работоспособным для последующих вызовов (US3, FR-007;
конституция II)

**Independent Test**: `monkeypatch.setenv("TZ", "Not/AZone")` → вызов →
`isError` True, сообщение называет невалидную зону, «Traceback» в ответе
нет; затем валидная `TZ` → вызов успешен

### Tests for User Story 3 ⚠️ (сначала падают, затем реализация)

- [X] T012 [P] [US3] [RED] Юнит-тест невалидной зоны — дополнить
  `tests/unit/test_now.py`: `current_time("Not/AZone")` → `ValueError` с
  сообщением «невалидная таймзона сервера (TZ): 'Not/AZone'» (имя зоны в
  сообщении); НЕ `ZoneInfoNotFoundError` (US3-1; FR-007; research.md R2).
  Ограничения: `data-model.md §3` `ServerTimezone` (состояние «невалидное
  значение»); контракт `contracts/now-tool.md` («Ошибки»). Падение: сейчас
  пробрасывается `ZoneInfoNotFoundError` (subclass `KeyError`, не
  `ValueError`)
- [X] T013 [P] [US3] [RED] Контрактные тесты isError — дополнить
  `tests/contract/test_now_tool.py`: `monkeypatch.setenv("TZ", "Not/AZone")`
  → вызов `{}` (`raise_on_error=False`) → `is_error` True; текст ответа
  содержит сообщение про невалидную таймзону и значение зоны; «Traceback» не
  в тексте и не в строке результата (US3-1, FR-007; конституция II); затем
  `monkeypatch.setenv("TZ", "Europe/Moscow")` → повторный вызов →
  `is_error` False, корректный ответ — сбой не «сломал» инструмент (US3-2).
  Ограничения: `data-model.md §3` `ServerTimezone`; контракт
  `contracts/now-tool.md` («Ошибки»); research.md R7. Падение: сообщение
  FastMCP не содержит формулировку контракта

### Implementation for User Story 3

- [X] T014 [US3] [GREEN] Обработать невалидную зону —
  `src/webknife_mcp/tools/now.py`: разрешение зоны в `current_time` —
  `try ZoneInfo(tz_name) except ZoneInfoNotFoundError` → `ValueError` с
  сообщением «невалидная таймзона сервера (TZ): '<значение>'» (точно по
  контракту `contracts/now-tool.md`, «Ошибки»; `data-model.md §3`
  `ServerTimezone`, состояние «невалидное значение»; research.md R2).
  Прочие исключения инструмента преобразует в `isError` FastMCP (research.md
  R7) — дополнительный try/except в инструменте НЕ добавляется (конституция
  IV) — зависит от T012, T013
- [X] T015 [US3] Гейты фазы + ручная верификация: `uv run ruff check .`,
  `uv run mypy src tests`, `uv run pytest` — exit 0 (все тесты US1–US3
  зелёные); quickstart, шаг 6 (`TZ=Not/AZone` + скрипт вызова): `isError` с
  сообщением, сервер работоспособен — зависит от T014

**Checkpoint**: все три истории работают: happy path, TZ не задана, ошибки
через `isError` без утечек; поведение невалидной `TZ` детерминировано и
понятно.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: документация, YAGNI-границы, финальное качество

- [X] T016 [P] Документация — `README.md`: раздел «Инструменты» (`reference`
  — заглушка каркаса; `now` — текущие дата/время: `utc` + `local`, без
  параметров); строка про таймзону сервера: переменная окружения `TZ`
  (IANA-имя), не задана → `local` = `utc` (спека, FR-005/FR-006;
  `contracts/now-tool.md`)
- [X] T017 [P] Ревизия YAGNI-границ и чистоты (конституция IV; спека,
  «Вне объёма»): у tool `now` нет параметров (кроме отсутствия), в ответе нет
  Unix timestamp и лишних полей, других инструментов не добавлено; докстринги
  `src/webknife_mcp/tools/now.py` и `NOW_DESCRIPTION` согласованы с
  `contracts/now-tool.md`; нет неиспользуемого кода
- [X] T018 Финальные гейты: `uv run ruff check .`, `uv run mypy src tests`,
  `uv run pytest` — все exit 0 (FR-010; конституция III: изменение не
  завершено, пока гейт не зелёный) — зависит от T016, T017
- [X] T019 Полная верификация quickstart (`specs/002-now-tool/quickstart.md`):
  шаги 1–7 + «Definition of done фичи»: ручные сценарии TZ задана / не
  задана / невалидна (шаги 4–6); полный сервер `uv run webknife-mcp` —
  стартует, `tools/list` содержит `reference` и `now` (шаг 7); все FR
  покрыты тестами или проверками — зависит от T018

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: без зависимостей — старт сразу
- **Foundational (Phase 2)**: задач нет (фундамент — каркас 001); тривиально
  завершена
- **US1 (Phase 3)**: после Setup (T002 — зелёная точка отсчёта)
- **US2 (Phase 4)**: после US1 (T007) — дополняет те же модуль и тест-файлы
- **US3 (Phase 5)**: после US2 (T011) — дополняет тот же модуль и тест-файлы
- **Polish (Phase 6)**: после US3 (T015)

### User Story Dependencies

- **US1 (P1)**: стартует после Setup — зависимостей от других историй нет;
  создаёт модуль `now.py` и регистрацию в реестре
- **US2 (P2)**: зависит от US1 (тестирует поведение того же инструмента при
  незаданной `TZ`); тестируется независимо от US3
- **US3 (P2)**: зависит от US2 (расширяет обработку ошибок над готовой
  логикой зон); независимо от US2-тестов

Последовательность US1 → US2 → US3 продиктована TDD (каждая история даёт
честный red → green на своих сценариях) и общностью файлов
(`tools/now.py`, `tests/unit/test_now.py`, `tests/contract/test_now_tool.py`)
— параллельная работа историй над одними файлами исключена.

### Within Each User Story

- Тесты (RED) пишутся и ДОЛЖНЫ упасть до реализации (GREEN) — конституция III
- [P]-тесты внутри истории (разные файлы: unit vs contract) исполняются
  параллельно
- Реализация → гейты фазы (+ ручная верификация quickstart в US2/US3)

### Parallel Opportunities

- US1: T003 ∥ T004 (разные тест-файлы); US2: T008 ∥ T009; US3: T012 ∥ T013
- Polish: T016 (README) ∥ T017 (ревью) — после завершения US3
- Межисторийный параллелизм невозможен (общие файлы) — последовательная
  доставка US1 → US2 → US3

---

## Parallel Example: User Story 1

```bash
# RED-тесты US1 запускаются вместе (разные файлы):
Task: "Юнит-тесты current_time в tests/unit/test_now.py"
Task: "Контрактные тесты инструмента в tests/contract/test_now_tool.py"

# затем последовательно (TDD):
Реализация: tools/now.py → строка реестра (registry.py) → гейты фазы
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup — `tzdata`, зелёная точка отсчёта
2. Phase 3: US1 — tool `now` отвечает при заданной `TZ` (форматы, DST,
   регистрация ≤ 2 файлов)
3. **STOP и ВАЛИДИРОВАТЬ**: `uv run pytest tests/unit/test_now.py
   tests/contract/test_now_tool.py` + quickstart, шаг 4
4. Demo: вызов `now` с `TZ=Europe/Moscow` → `utc` + `local` с offset `+03:00`

### Incremental Delivery

1. Setup → зависимость `tzdata`, гейты зелёные
2. + US1 → инструмент возвращает время (MVP) → демо
3. + US2 → детерминированное поведение при незаданной `TZ` → демо
   (quickstart, шаг 5)
4. + US3 → понятные ошибки через `isError` (quickstart, шаг 6) → демо
5. Polish → документация, YAGNI-ревью, финальные гейты, полный quickstart

### Parallel Team Strategy

При нескольких исполнителях: фазы US1 → US2 → US3 выполняются одним
исполнителем последовательно (общие файлы); параллельно допустимы
RED-тесты внутри истории (unit ∥ contract) и T016 ∥ T017 в Polish.

---

## Notes

- [P] = разные файлы, нет незавершённых зависимостей
- [Story] привязывает задачу к истории для трассируемости (FR/SC/US из
  spec.md)
- RED-тесты обязательно фиксируют падение до реализации (конституция III);
  падение фиксируется запуском `uv run pytest` (импорт отсутствующего модуля
  / ассерт поведения)
- Ограничения полей не дублируются: канон — `data-model.md`, ссылки вида
  `Entity.field` в задачах указывают на него
- Фиксированный текст `NOW_DESCRIPTION` берётся из контракта
  `contracts/now-tool.md` («Имя и описание») дословно
- Секреты не затрагиваются: `TZ` — не секрет (research.md R1); auth/Host-
  Origin-защита сервера не изменяются (конституция V)
- Коммиты — по явной команде пользователя (AGENTS.md), в задачах не
  планируются
- Остановка на любом checkpoint допустима для независимой верификации

---

## Phase 7: Convergence

**Purpose**: остаточные разрывы между артефактами фичи и текущим состоянием
кода по итогам `/speckit.converge` (2026-12-24). Задачи добавляются только в
конец файла; существующие фазы и задачи не изменяются. Поведение всех
FR/SC/US удовлетворяет (22 тест-задачи фичи + гейты `ruff`/`mypy`/`pytest` —
87 passed; ручная верификация quickstart, шаги 4–7, выполнена 2026-12-24);
находки — тестовое покрытие (обе LOW).

- [X] T020 Добавить контрактовый тест edge case «клиент передал параметры,
  не предусмотренные схемой»: вызов `now` с неожиданными аргументами (напр.
  `{"unexpected": "arg"}`) → ответ `isError: true` с сообщением валидации
  pydantic («Unexpected keyword argument»), сервер остаётся работоспособным
  (последующий вызов `{}` успешен) per spec.md, «Edge Cases»
  (неожиданные аргументы); конституция III (поведение не считается
  завершённым без теста), V (валидация аргументов схемой); поведение
  проверено экспериментально 2026-12-24 (FastMCP 4.2.11,
  `additionalProperties: false`) — тест фиксирует его как регрессионную
  гарантию (missing)
- [X] T021 Расширить HTTP-тест handshake
  (`tests/integration/test_server_http.py`,
  `test_handshake_with_token_lists_tools`) ассертом, что `tools/list`
  содержит `now` — сквозная проверка на HTTP-пути (CLI → config → secrets →
  `build_server` → `register_all` → `tools/list`) по образцу задачи T036
  фичи 001; US1-1, quickstart, шаг 7 (вручную проверено 2026-12-24:
  `tools: ['now', 'reference']`), конституция III (missing)