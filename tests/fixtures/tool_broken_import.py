"""Фикстур-модуль: «не загружается» — ошибка импорта (T034, спека «Edge Cases»).

Имитация ошибки импорта модуля инструмента: импорт модуля завершается
`ModuleNotFoundError` — ошибка на старте, а не «тихий» пропуск регистрации.
"""

from nonexistent_webknife_fixture import ghost  # type: ignore[import-not-found] # noqa: F401
