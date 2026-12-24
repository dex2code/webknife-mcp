"""Смоук-тест (T007): пакет устанавливается и импортируется (src-layout, editable)."""

import webknife_mcp


def test_package_importable() -> None:
    assert webknife_mcp is not None
