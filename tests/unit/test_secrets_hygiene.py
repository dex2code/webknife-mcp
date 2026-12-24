"""Тесты гигиены секретов (T028). SC-003, FR-006; контракт
`contracts/secrets-env.md`, «Запреты».

Проверки:
- `.env` не отслеживается git и игнорируется;
- `.env.example` присутствует, не игнорируется, содержит только плейсхолдеры;
- файлы-кандидаты на коммит (отслеживаемые + неотслеживаемые, не игнорируемые)
  не содержат не-плейсхолдерных значений `WEBKNIFE_MCP_AUTH_TOKEN`.

Примечание: статус отслеживания проверяется через `git check-ignore` (правило
работает и для неотслеживаемых файлов) и `git ls-files` (`.env` не отслеживается);
после коммита каркаса те же проверки остаются валидными.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ENV_VAR = "WEBKNIFE_MCP_AUTH_TOKEN"
#: Значение заканчивается на пробел/кавытку/#/\\ (escape в литералах)/обратную
#: кавычку (markdown) — иначе в скан попадают хвостовые escape-последовательности.
ASSIGNMENT_RE = re.compile(r"WEBKNIFE_MCP_AUTH_TOKEN\s*=\s*[\"']?([^\s\"'#\\`]+)")
#: Допустимые значения: пусто, плейсхолдер шаблона, ссылка на переменную окружения.
ALLOWED_VALUES = frozenset({"", "change-me", "$WEBKNIFE_MCP_AUTH_TOKEN"})


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def _candidate_files() -> list[Path]:
    """Отслеживаемые + неотслеживаемые, не игнорируемые (что попадёт в коммит)."""
    result = _git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    rel_paths = [path for path in result.stdout.split("\0") if path]
    return [REPO_ROOT / rel_path for rel_path in rel_paths]


class TestEnvFiles:
    def test_env_file_not_tracked(self) -> None:
        assert _git("ls-files", "--", ".env").stdout.strip() == ""

    def test_env_file_is_ignored(self) -> None:
        # exit 0 = файл попадает под правило игнорирования (.gitignore).
        assert _git("check-ignore", "-q", ".env").returncode == 0

    def test_env_example_exists_and_not_ignored(self) -> None:
        assert (REPO_ROOT / ".env.example").is_file()
        # exit != 0 = не игнорируется (шаблон коммитится).
        assert _git("check-ignore", "-q", ".env.example").returncode != 0

    def test_env_example_contains_only_placeholders(self) -> None:
        content = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
        entries = [
            line.strip()
            for line in content.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        assert entries, ".env.example: шаблон пуст (нет ключей)"
        for entry in entries:
            key, _, value = entry.partition("=")
            assert key.strip() == ENV_VAR
            assert value.strip() == "change-me", (
                ".env.example: значение должно быть плейсхолдером (FR-006)"
            )


class TestNoSecretsInCommitCandidates:
    def test_no_real_token_values_in_candidate_files(self) -> None:
        violations: list[str] = []
        for path in _candidate_files():
            try:
                content = path.read_text(encoding="utf-8")
            except UnicodeDecodeError, OSError:
                continue  # бинарный/нечитаемый файл — текстовый скан не применяется
            for match in ASSIGNMENT_RE.finditer(content):
                if match.group(1) not in ALLOWED_VALUES:
                    rel = path.relative_to(REPO_ROOT)
                    violations.append(f"{rel}: {ENV_VAR} — не-плейсхолдерное значение")
        assert not violations, (
            "Секретоподобные значения в файлах-кандидатах на коммит (SC-003):\n"
            + "\n".join(violations)
        )
