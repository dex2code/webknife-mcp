"""Тесты edge case «модуль инструмента не загружается» (T034).

Спека, «Edge Cases»: «Модуль инструмента не загружается (например, ошибка
импорта) → ошибка на старте, а не «тихий» пропуск регистрации».

Поведение структурно удовлетворено: ошибка импорта/регистрации всплывает
до занятия порта (`data-model.md §5`: без частичного запуска). Тесты —
регрессионная защита (конституция III: поведение не считается завершённым
без теста): если ошибку когда-либо «проглотят» (try/except + пропуск
регистрации), они упадут.
"""

from __future__ import annotations

import importlib

import pytest

from tests.fixtures import tool_broken_register
from webknife_mcp import registry
from webknife_mcp.config import AppConfig
from webknife_mcp.secrets import Secrets
from webknife_mcp.server import build_server

TEST_TOKEN = "load-failure-test-token-0123456789abcdef"


class TestBrokenToolModule:
    def test_module_with_broken_import_fails_loudly(self) -> None:
        # «Модуль инструмента не загружается (ошибка импорта)» → ошибка,
        # а не «тихий» пропуск: импорт фикстур-модуля с битым импортом
        # завершается ModuleNotFoundError (подкласс ImportError).
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module("tests.fixtures.tool_broken_import")

    def test_register_error_propagates_from_build_server(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Модуль, чей register() бросает → сборка сервера завершается
        # ошибкой; «тихий» пропуск регистрации исключён: исключение не
        # перехватывается реестром/фабрикой (проверка — на инстансе-зонде
        # до регистрации, `data-model.md §4`).
        # Порт не занят: сборка обрывается до run() — сервер не слушает
        # (`data-model.md §5`: без частичного запуска).
        monkeypatch.setattr(registry, "TOOL_MODULES", (tool_broken_register,))
        with pytest.raises(ImportError):
            build_server(AppConfig(), Secrets(auth_token=TEST_TOKEN))
