"""Юнит-тесты AppConfig (T009, RED).

Ограничения: `data-model.md §1` `AppConfig.server.host`, `AppConfig.server.port`;
контракт `contracts/config-toml.md` (таблица «Ошибки валидации»).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from webknife_mcp.config import AppConfig, ConfigError, load_config


@pytest.fixture
def workdir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Изолированный CWD: config.toml пишется во временный каталог."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _write(workdir: Path, text: str, name: str = "config.toml") -> Path:
    path = workdir / name
    path.write_text(text, encoding="utf-8")
    return path


class TestDefaults:
    """Дефолты `data-model.md §1`: host="127.0.0.1", port=8000."""

    def test_empty_file_gives_defaults(self, workdir: Path) -> None:
        _write(workdir, "")
        config = load_config()
        assert config.server.host == "127.0.0.1"
        assert config.server.port == 8000

    def test_section_without_keys_gives_defaults(self, workdir: Path) -> None:
        _write(workdir, "[server]\n")
        config = load_config()
        assert config.server.host == "127.0.0.1"
        assert config.server.port == 8000

    def test_model_defaults_without_file(self) -> None:
        config = AppConfig()
        assert config.server.host == "127.0.0.1"
        assert config.server.port == 8000


class TestMissingFile:
    """Контракт config-toml.md: «config.toml не найден» + расположение."""

    def test_missing_file_error_names_file(self, workdir: Path) -> None:
        with pytest.raises(ConfigError) as exc_info:
            load_config()
        message = str(exc_info.value)
        assert "config.toml" in message


class TestInvalidValues:
    """Контракт config-toml.md: имя ключа + ожидаемый тип/диапазон."""

    def test_port_wrong_type_names_key(self, workdir: Path) -> None:
        _write(workdir, '[server]\nport = "not-a-number"\n')
        with pytest.raises(ConfigError) as exc_info:
            load_config()
        message = str(exc_info.value)
        assert "port" in message
        assert "integer" in message.lower()

    def test_host_wrong_type_names_key(self, workdir: Path) -> None:
        _write(workdir, "[server]\nhost = 123\n")
        with pytest.raises(ConfigError) as exc_info:
            load_config()
        message = str(exc_info.value)
        assert "host" in message
        assert "string" in message.lower()

    def test_port_below_range_names_key(self, workdir: Path) -> None:
        _write(workdir, "[server]\nport = 0\n")
        with pytest.raises(ConfigError) as exc_info:
            load_config()
        assert "port" in str(exc_info.value)

    def test_port_above_range_names_key_and_bound(self, workdir: Path) -> None:
        _write(workdir, "[server]\nport = 70000\n")
        with pytest.raises(ConfigError) as exc_info:
            load_config()
        message = str(exc_info.value)
        assert "port" in message
        assert "65535" in message

    def test_empty_host_rejected(self, workdir: Path) -> None:
        _write(workdir, '[server]\nhost = ""\n')
        with pytest.raises(ConfigError) as exc_info:
            load_config()
        assert "host" in str(exc_info.value)


class TestStrictness:
    """Строгость (FR-005, edge cases спеки): неизвестные ключи/секции отклоняются."""

    def test_unknown_key_rejected_with_key_name(self, workdir: Path) -> None:
        _write(workdir, "[server]\nhostx = 1\n")
        with pytest.raises(ConfigError) as exc_info:
            load_config()
        assert "hostx" in str(exc_info.value)

    def test_unknown_section_rejected_with_section_name(self, workdir: Path) -> None:
        _write(workdir, "[unknown]\nkey = 1\n")
        with pytest.raises(ConfigError) as exc_info:
            load_config()
        assert "unknown" in str(exc_info.value)

    def test_invalid_toml_syntax_names_file(self, workdir: Path) -> None:
        _write(workdir, "[server\nhost = ???")
        with pytest.raises(ConfigError) as exc_info:
            load_config()
        assert "config.toml" in str(exc_info.value)


class TestValidConfig:
    def test_explicit_values_used(self, workdir: Path) -> None:
        _write(workdir, '[server]\nhost = "0.0.0.0"\nport = 9000\n')
        config = load_config()
        assert config.server.host == "0.0.0.0"
        assert config.server.port == 9000
