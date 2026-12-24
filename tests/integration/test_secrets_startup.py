"""Интеграционные тесты секретов на старте (T027).

US3-2, US3-4, FR-005, FR-007; ограничения: `data-model.md §2`
`Secrets.WEBKNIFE_MCP_AUTH_TOKEN`; контракт `contracts/secrets-env.md`.

Последовательность старта (`data-model.md §5`): load config → load secrets →
build server → run. `ConfigError`/`SecretsError` на этапе загрузки = сервер
не стартует (без частичного запуска). Те же три сценария секрета на уровне
CLI покрыты T017 (`tests/integration/test_cli_errors.py`); здесь проверяются
сами последовательности загрузки и позитивный сценарий «секреты только в .env».
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

from webknife_mcp.config import ConfigError, load_config
from webknife_mcp.secrets import SecretsError, load_secrets

ENV_VAR = "WEBKNIFE_MCP_AUTH_TOKEN"
ENV_FILE_TOKEN = "env-file-startup-token-0123456789abcdef"


@pytest.fixture
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    """Изолированный CWD (нет .env) и удалённая переменная под тестом."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv(ENV_VAR, raising=False)
    return monkeypatch


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port: int = sock.getsockname()[1]
    return port


class TestBadSecretsBlockStartup:
    """US3-4: отсутствие/пустое значение/плейсхолдер → ошибка с именем
    переменной; подстановка дефолта/плейсхолдера невозможна."""

    @pytest.mark.parametrize("value", [None, "", "change-me"])
    def test_load_secrets_rejects_bad_token(
        self, isolated_env: pytest.MonkeyPatch, value: str | None
    ) -> None:
        if value is not None:
            isolated_env.setenv(ENV_VAR, value)
        with pytest.raises(SecretsError) as exc_info:
            load_secrets()
        assert ENV_VAR in str(exc_info.value)


class TestSecretsNotInConfig:
    """US3-2, FR-005: секреты читаются только из env/.env, не из config.toml —
    ключ-секрет в `config.toml` отклоняется строгой схемой."""

    def test_secret_key_in_config_toml_rejected(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        (tmp_path / "config.toml").write_text(
            '[server]\ntoken = "some-secret-value"\n', encoding="utf-8"
        )
        with pytest.raises(ConfigError) as exc_info:
            load_config()
        assert "token" in str(exc_info.value)


class TestEnvFileStartup:
    """US3-2 (позитивный): секреты заданы только в `.env` → сервер стартует."""

    def test_server_starts_with_token_only_in_env_file(self, tmp_path: Path) -> None:
        port = _free_port()
        (tmp_path / "config.toml").write_text(
            f'[server]\nhost = "127.0.0.1"\nport = {port}\n', encoding="utf-8"
        )
        (tmp_path / ".env").write_text(
            f"{ENV_VAR}={ENV_FILE_TOKEN}\n", encoding="utf-8"
        )
        env = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith(("WEBKNIFE_MCP_", "FASTMCP_"))
        }
        process = subprocess.Popen(
            [sys.executable, "-m", "webknife_mcp"],
            cwd=tmp_path,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        url = f"http://127.0.0.1:{port}"
        try:
            _wait_healthy(url, process)
            with urllib.request.urlopen(f"{url}/health", timeout=5) as response:
                assert response.status == 200
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


def _wait_healthy(url: str, process: subprocess.Popen[str]) -> None:
    """Дождаться 200 на /health; при завершении процесса — выбросить с выводом."""
    deadline = time.monotonic() + 20.0
    while time.monotonic() < deadline:
        if process.poll() is not None:
            output = process.stdout.read() if process.stdout else ""
            raise RuntimeError(
                f"Сервер завершился на старте (rc={process.returncode}):\n{output}"
            )
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=2) as response:
                if response.status == 200:
                    return
        except OSError:
            pass
        time.sleep(0.2)
    raise RuntimeError("Сервер не ответил на /health за 20 c")
