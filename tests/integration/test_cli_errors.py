"""Тесты ошибок запуска CLI (T017, RED).

Для каждой строки таблицы `contracts/cli-entrypoints.md` («Ошибки запуска»):
exit-код ≠ 0, сообщение называет причину, сервер не занимает порт (без
частичного запуска — `data-model.md §5` `Server`, FR-007), стек-трейс
пользователю не показывается.

Запуск — через точку входа (`python -m webknife_mcp`, subprocess) с
изолированным CWD (config.toml/.env под тестом) и очищенным окружением.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
from pathlib import Path

VALID_TOKEN = "cli-error-test-token-0123456789abcdef"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port: int = sock.getsockname()[1]
    return port


def _run_cli(
    cwd: Path, *, token: str | None = None
) -> subprocess.CompletedProcess[str]:
    """Запустить CLI в изолированном окружении; дождаться завершения."""
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("WEBKNIFE_MCP_", "FASTMCP_"))
    }
    if token is not None:
        env["WEBKNIFE_MCP_AUTH_TOKEN"] = token
    return subprocess.run(
        [sys.executable, "-m", "webknife_mcp"],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def _output(result: subprocess.CompletedProcess[str]) -> str:
    return result.stdout + result.stderr


def _write_config(cwd: Path, port: int, *, extra_keys: str = "") -> None:
    (cwd / "config.toml").write_text(
        f'[server]\nhost = "127.0.0.1"\nport = {port}\n{extra_keys}',
        encoding="utf-8",
    )


def _assert_startup_failure(
    result: subprocess.CompletedProcess[str], *, cause: str
) -> None:
    """Общие инварианты любой ошибки запуска (контракт cli-entrypoints.md)."""
    assert result.returncode != 0
    output = _output(result)
    assert cause in output, f"сообщение не называет причину {cause!r}:\n{output}"
    assert "Traceback" not in output, f"стек-трейс показан пользователю:\n{output}"


def _port_is_free(port: int) -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False


class TestConfigErrors:
    """Строки 1–2 таблицы ошибок: config.toml отсутствует / невалидный ключ."""

    def test_missing_config_names_file(self, tmp_path: Path) -> None:
        result = _run_cli(tmp_path, token=VALID_TOKEN)
        _assert_startup_failure(result, cause="config.toml")

    def test_unknown_key_names_key(self, tmp_path: Path) -> None:
        port = _free_port()
        _write_config(tmp_path, port, extra_keys="hostx = 1\n")
        result = _run_cli(tmp_path, token=VALID_TOKEN)
        _assert_startup_failure(result, cause="hostx")
        # Сервер не занимает порт (без частичного запуска).
        assert _port_is_free(port)

    def test_invalid_port_names_key_and_range(self, tmp_path: Path) -> None:
        _write_config(tmp_path, 0)
        result = _run_cli(tmp_path, token=VALID_TOKEN)
        _assert_startup_failure(result, cause="port")


class TestSecretErrors:
    """Строка 3 таблицы: секрет отсутствует/пуст/плейсхолдер."""

    def test_missing_token_names_variable(self, tmp_path: Path) -> None:
        port = _free_port()
        _write_config(tmp_path, port)
        # .env отсутствует, переменная окружения не установлена.
        result = _run_cli(tmp_path, token=None)
        _assert_startup_failure(result, cause="WEBKNIFE_MCP_AUTH_TOKEN")
        assert _port_is_free(port)

    def test_empty_token_names_variable(self, tmp_path: Path) -> None:
        _write_config(tmp_path, _free_port())
        (tmp_path / ".env").write_text("WEBKNIFE_MCP_AUTH_TOKEN=\n", encoding="utf-8")
        result = _run_cli(tmp_path, token=None)
        _assert_startup_failure(result, cause="WEBKNIFE_MCP_AUTH_TOKEN")

    def test_placeholder_token_names_variable_and_hides_value(
        self, tmp_path: Path
    ) -> None:
        _write_config(tmp_path, _free_port())
        (tmp_path / ".env").write_text(
            "WEBKNIFE_MCP_AUTH_TOKEN=change-me\n", encoding="utf-8"
        )
        result = _run_cli(tmp_path, token=None)
        _assert_startup_failure(result, cause="WEBKNIFE_MCP_AUTH_TOKEN")
        # Значение (плейсхолдер) не включается в сообщение — только имя переменной.
        assert "change-me" not in _output(result)


class TestPortInUse:
    """Строка 5 таблицы: порт занят → понятная ошибка про адрес/порт."""

    def test_busy_port_fails_with_address(self, tmp_path: Path) -> None:
        port = _free_port()
        holder = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        holder.bind(("127.0.0.1", port))
        holder.listen(1)
        try:
            _write_config(tmp_path, port)
            result = _run_cli(tmp_path, token=VALID_TOKEN)
            _assert_startup_failure(result, cause=str(port))
            # Порт остаётся за занявшим его процессом — наш сервер его не занял.
            assert not _port_is_free(port)
        finally:
            holder.close()
