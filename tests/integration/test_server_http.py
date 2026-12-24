"""Интеграционные тесты HTTP-/end-поверхности (T016, RED).

Проверяет (`data-model.md §5` `Server`; контракт `contracts/mcp-endpoint.md`):
сервер слушает host:port из `config.toml`; `GET /health` → 200 + JSON;
`POST /mcp` без токена и с неверным токеном → 401 (R7); недопустимый Host →
421, недопустимый Origin → 403 (R8; исправленная редакция
`contracts/mcp-endpoint.md`); успешный MCP-handshake через `fastmcp.Client`
с Bearer-токеном (`tools/list` содержит референс-инструмент).

Запуск сервера — через точку входа (`python -m webknife_mcp`, subprocess):
тестируется фактический CLI-путь (config → secrets → сборка → run).
"""

from __future__ import annotations

import asyncio
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from fastmcp import Client

#: Токен тестового сервера (не плейсхолдер; только для интеграционных тестов).
TOKEN = "integration-test-token-0123456789abcdef"

HEALTH_JSON = {"status": "healthy", "service": "webknife-mcp"}

STARTUP_TIMEOUT_S = 20.0


@dataclass(frozen=True)
class _Server:
    """Запущенный тестовый сервер: URL, порт, токен."""

    url: str
    port: int
    token: str


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port: int = sock.getsockname()[1]
    return port


def _clean_env() -> dict[str, str]:
    """Окружение без WEBKNIFE_MCP_*/FASTMCP_* — изоляция от хост-машины."""
    return {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("WEBKNIFE_MCP_", "FASTMCP_"))
    }


@pytest.fixture(scope="module")
def server(tmp_path_factory: pytest.TempPathFactory) -> Iterator[_Server]:
    """Поднять сервер через CLI на свободном порту (модульная фикстура)."""
    tmp = tmp_path_factory.mktemp("server-http")
    port = _free_port()
    (tmp / "config.toml").write_text(
        f'[server]\nhost = "127.0.0.1"\nport = {port}\n', encoding="utf-8"
    )
    env = _clean_env()
    env["WEBKNIFE_MCP_AUTH_TOKEN"] = TOKEN
    process = subprocess.Popen(
        [sys.executable, "-m", "webknife_mcp"],
        cwd=tmp,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        _wait_healthy(url, process)
        yield _Server(url=url, port=port, token=TOKEN)
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def _wait_healthy(url: str, process: subprocess.Popen[str]) -> None:
    """Дождаться 200 на /health; при таймауте — выбросить с выводом процесса."""
    deadline = time.monotonic() + STARTUP_TIMEOUT_S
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
    raise RuntimeError(f"Сервер не ответил на /health за {STARTUP_TIMEOUT_S} c")


def _raw_status(
    server: _Server,
    *,
    host_header: str | None,
    token: str | None,
    origin: str | None = None,
) -> int:
    """HTTP-запрос через сокет (полный контроль заголовков: Host, Origin, Authorization)."""
    headers = [f"Host: {host_header or f'127.0.0.1:{server.port}'}"]
    if origin is not None:
        headers.append(f"Origin: {origin}")
    if token is not None:
        headers.append(f"Authorization: Bearer {token}")
    request = (
        "POST /mcp HTTP/1.1\r\n"
        + "\r\n".join(headers)
        + "\r\nContent-Type: application/json\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{}"
    )
    with socket.create_connection(("127.0.0.1", server.port), timeout=5) as sock:
        sock.sendall(request.encode())
        data = sock.recv(4096)
    status_line = data.split(b"\r\n", 1)[0]
    return int(status_line.split(b" ", 2)[1])


class TestHealth:
    def test_health_returns_200_with_json(self, server: _Server) -> None:
        with urllib.request.urlopen(f"{server.url}/health", timeout=5) as response:
            assert response.status == 200
            assert json.loads(response.read()) == HEALTH_JSON


class TestMcpAuth:
    def test_mcp_without_token_returns_401(self, server: _Server) -> None:
        assert _raw_status(server, host_header=None, token=None) == 401

    def test_mcp_with_wrong_token_returns_401(self, server: _Server) -> None:
        assert _raw_status(server, host_header=None, token="wrong-token") == 401

    def test_mcp_with_valid_token_is_not_401(self, server: _Server) -> None:
        # quickstart, шаг 5: с валидным токеном — не 401 (аутентификация пройдена).
        assert _raw_status(server, host_header=None, token=server.token) != 401


class TestHostOriginProtection:
    """R8 (конституция V, DNS rebinding): страж FastMCP, `fastmcp/server/http.py`."""

    def test_bad_host_returns_421(self, server: _Server) -> None:
        # Host вне разрешённых (server.host, localhost, 127.0.0.1) →
        # 421 Misdirected Request (страж: fastmcp/server/http.py:300);
        # валидный токен — чтобы 401 не маскировал отказ защиты.
        assert (
            _raw_status(server, host_header="evil.example.com", token=server.token)
            == 421
        )

    def test_bad_origin_returns_403(self, server: _Server) -> None:
        # Origin вне разрешённых → 403 Forbidden Origin
        # (страж: fastmcp/server/http.py:319); Host валидный.
        assert (
            _raw_status(
                server,
                host_header=None,
                token=server.token,
                origin="https://evil.example.com",
            )
            == 403
        )


class TestMcpHandshake:
    def test_handshake_with_token_lists_tools(self, server: _Server) -> None:
        # R11: штатный клиент FastMCP по HTTP с Bearer-токеном.
        # Сквозная проверка по контракту contracts/mcp-endpoint.md
        # («Верификация») и quickstart, шаг 5: tools/list содержит
        # референс-инструмент (CLI → config → secrets → сборка → HTTP).
        # 002-now-tool (T021): tools/list содержит также `now` — сквозная
        # проверка регистрации по HTTP-пути (US1-1).
        async def _list_tool_names() -> list[str]:
            async with Client(f"{server.url}/mcp", auth=server.token) as client:
                tools = await client.list_tools()
            return [tool.name for tool in tools]

        names = asyncio.run(_list_tool_names())
        assert "reference" in names
        assert "now" in names
