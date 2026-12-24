"""Структурный тест импортов (T022, RED).

Ни один модуль `src/webknife_mcp/tools/` не импортирует другие модули
`tools/` (`Tool.module` — самодостаточен, `data-model.md §3`; AST-анализ);
`src/webknife_mcp/server.py` не содержит имён/логики конкретных
инструментов (контракт `contracts/tool-module.md`, «Инварианты изоляции»).
"""

from __future__ import annotations

import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = REPO_ROOT / "src" / "webknife_mcp" / "tools"
SERVER_FILE = REPO_ROOT / "src" / "webknife_mcp" / "server.py"

TOOLS_PACKAGE = "webknife_mcp.tools"


def _tool_module_files() -> list[Path]:
    return sorted(path for path in TOOLS_DIR.glob("*.py") if path.name != "__init__.py")


def _sibling_import_violations(tree: ast.AST, self_stem: str) -> list[str]:
    """Импорты, затрагивающие другие модули tools/ (абсолютные и относительные)."""
    own_module = f"{TOOLS_PACKAGE}.{self_stem}"
    violations: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith(TOOLS_PACKAGE) and alias.name != own_module:
                    violations.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                # Относительный: from . import x / from .x import y (внутри tools/).
                if node.module and node.module != self_stem:
                    violations.append(node.module)
                if node.module is None:
                    violations.extend(
                        alias.name for alias in node.names if alias.name != self_stem
                    )
            elif node.module == TOOLS_PACKAGE:
                # from webknife_mcp.tools import <sibling>
                violations.extend(
                    alias.name for alias in node.names if alias.name != self_stem
                )
            elif (
                node.module
                and node.module.startswith(TOOLS_PACKAGE)
                and node.module != own_module
            ):
                violations.append(node.module)
    return violations


class TestToolModulesAreSelfContained:
    def test_reference_module_exists(self) -> None:
        # FR-004: каркас MUST включать референс-инструмент (модуль в tools/).
        assert (TOOLS_DIR / "reference.py").is_file(), (
            "Отсутствует референс-модуль src/webknife_mcp/tools/reference.py (FR-004)"
        )

    def test_tool_modules_do_not_import_each_other(self) -> None:
        files = _tool_module_files()
        assert files, "В tools/ нет модулей инструментов (FR-004)"
        for module_file in files:
            tree = ast.parse(
                module_file.read_text(encoding="utf-8"), filename=str(module_file)
            )
            violations = _sibling_import_violations(tree, module_file.stem)
            assert not violations, (
                f"{module_file.name} импортирует {violations} — модули инструментов "
                "должны быть самодостаточны (FR-003, data-model.md §3 Tool.module)"
            )


class TestServerCoreIsToolAgnostic:
    def test_server_does_not_import_tool_modules(self) -> None:
        # Ядро сервера знает об инструментах только через реестр
        # (контракт tool-module.md, «Инварианты изоляции»; конституция IV).
        tree = ast.parse(
            SERVER_FILE.read_text(encoding="utf-8"), filename=str(SERVER_FILE)
        )
        for node in ast.walk(tree):
            module = None
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith(TOOLS_PACKAGE), (
                        f"server.py импортирует {alias.name!r} — ядро не должно "
                        "знать конкретные инструменты"
                    )
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                assert not module.startswith(TOOLS_PACKAGE), (
                    f"server.py импортирует {module!r} — ядро не должно "
                    "знать конкретные инструменты"
                )
