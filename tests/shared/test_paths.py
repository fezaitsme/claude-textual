from __future__ import annotations

from pathlib import Path

from claude_textual.shared import paths


def test_user_claude_dir_defaults_to_home_dot_claude(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert paths.user_claude_dir() == tmp_path / ".claude"


def test_project_claude_dir_walks_up_until_dot_claude_found(tmp_path: Path):
    (tmp_path / ".claude").mkdir()
    nested = tmp_path / "a" / "b" / "c"
    nested.mkdir(parents=True)
    assert paths.project_claude_dir(nested) == tmp_path / ".claude"


def test_project_claude_dir_returns_none_if_not_found(tmp_path: Path):
    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    assert paths.project_claude_dir(nested) is None


def test_claude_json_path_lives_in_home(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert paths.claude_json_path() == tmp_path / ".claude.json"


def test_installed_plugins_json_lives_under_user_claude(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert paths.installed_plugins_json() == (
        tmp_path / ".claude" / "plugins" / "installed_plugins.json"
    )


def test_project_mcp_json_returns_path_when_present(tmp_path: Path):
    (tmp_path / ".mcp.json").write_text("{}")
    assert paths.project_mcp_json(tmp_path) == tmp_path / ".mcp.json"


def test_project_mcp_json_returns_none_when_absent(tmp_path: Path):
    assert paths.project_mcp_json(tmp_path) is None
