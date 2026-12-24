"""Точка входа: загрузка config → secrets → сборка сервера → запуск.

Последовательность старта — `data-model.md §5`; транспорт — streamable HTTP
(конституция I, R1). Ошибки любого шага → человекочитаемое сообщение +
exit-код ≠ 0, без частичного запуска (FR-007; контракт
`contracts/cli-entrypoints.md`); стек-трейс пользователю не показывается.

CLI-аргументы не предоставляются (YAGNI): конфигурация — только `config.toml`,
секреты — только окружение. Эквивалентные запуски: `uv run webknife-mcp`
(конс-скрипт) и `uv run python -m webknife_mcp`.
"""

from __future__ import annotations

import sys

from webknife_mcp.config import ConfigError, load_config
from webknife_mcp.registry import ToolNameConflictError
from webknife_mcp.secrets import SecretsError, load_secrets
from webknife_mcp.server import MCP_PATH, allowed_hosts, build_server


def main() -> None:
    """Запустить MCP-сервер; при ошибке старта — SystemExit(1) с сообщением."""
    try:
        config = load_config()
        secrets = load_secrets()
        server = build_server(config, secrets)
    except (ConfigError, SecretsError, ToolNameConflictError) as exc:
        # Ошибки валидации/сборки: сообщение уже человекочитаемое
        # и называет причину (файл/ключ/переменная/имена инструментов).
        sys.exit(f"Ошибка запуска: {exc}")

    host = config.server.host
    port = config.server.port
    try:
        server.run(
            transport="http",
            host=host,
            port=port,
            path=MCP_PATH,
            host_origin_protection=True,
            allowed_hosts=allowed_hosts(config),
        )
    except OSError as exc:
        # Порт занят и подобные (строка 5 таблицы ошибок запуска):
        # сообщение называет адрес/порт и причину.
        reason = exc.strerror or str(exc)
        sys.exit(f"Ошибка запуска: не удалось занять адрес {host}:{port}: {reason}")
    except KeyboardInterrupt:
        # Штатная остановка (Ctrl+C) — код выхода 0.
        pass


if __name__ == "__main__":
    main()
