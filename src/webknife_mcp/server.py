"""Фабрика сервера: тонкий транспортный адаптер (конституция IV).

Только сборка FastMCP: auth — статический Bearer-токен (R7), Host/Origin-
защита (R8), служебный роут `GET /health` (R9 — единственное анонимное
исключение), регистрация инструментов через реестр (`data-model.md §4–5`).
Специфичной логики инструментов не содержит (контракт
`contracts/mcp-endpoint.md`; структурный тест — `tests/unit/test_tool_isolation.py`).
"""

from __future__ import annotations

from fastmcp import FastMCP
from fastmcp.server.auth.providers.jwt import StaticTokenVerifier
from starlette.requests import Request
from starlette.responses import JSONResponse

from webknife_mcp.config import AppConfig
from webknife_mcp.registry import register_all
from webknife_mcp.secrets import Secrets

SERVER_NAME = "webknife-mcp"
MCP_PATH = "/mcp"
HEALTH_PATH = "/health"
HEALTH_BODY = {"status": "healthy", "service": SERVER_NAME}


def allowed_hosts(config: AppConfig) -> list[str]:
    """Разрешённые Host-заголовки: `server.host`, `localhost`, `127.0.0.1`.

    `data-model.md §1`, §5; R8 (защита от DNS rebinding — MUST по спецификации MCP).
    """
    return [config.server.host, "localhost", "127.0.0.1"]


def build_server(config: AppConfig, secrets: Secrets) -> FastMCP:
    """Собрать MCP-сервер: auth, защита, `/health`, инструменты.

    Args:
        config: не-секретная конфигурация (адрес/порт — для `allowed_hosts`).
        secrets: секреты (Bearer-токен для `StaticTokenVerifier`).

    Returns:
        Собранный экземпляр `FastMCP` (запуск — в точке входа, `__main__.py`).

    Raises:
        ToolNameConflictError: конфликт имён инструментов (FR-010) —
            до занятия порта, сервер не стартует (`data-model.md §5`).
    """
    # R7: статический Bearer-токен (конституция V). Оговорка: схема для
    # разработки/тестов; продакшен-схема (JWT/introspection) — будущая фича
    # (plan.md, Complexity Tracking).
    verifier = StaticTokenVerifier(
        tokens={secrets.auth_token: {"client_id": SERVER_NAME}}
    )
    # on_duplicate="error" — страховка: дубликаты имён не игнорируются молча
    # (основная проверка уникальности — в registry.register_all, FR-010).
    mcp = FastMCP(name=SERVER_NAME, auth=verifier, on_duplicate="error")

    @mcp.custom_route(HEALTH_PATH, methods=["GET"])
    async def health(_: Request) -> JSONResponse:
        """Проверка живости: единственное анонимное исключение (R9, конституция V)."""
        return JSONResponse(HEALTH_BODY)

    register_all(mcp)
    return mcp


__all__ = [
    "HEALTH_BODY",
    "HEALTH_PATH",
    "MCP_PATH",
    "SERVER_NAME",
    "allowed_hosts",
    "build_server",
]
