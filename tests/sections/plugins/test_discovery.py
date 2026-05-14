from __future__ import annotations

import json
from pathlib import Path

from claude_textual.sections.plugins.discovery import load_plugins
from claude_textual.sections.plugins.model import Plugin
from claude_textual.shared.section import ErrorItem


def _write_plugin(install_path: Path, name: str, version: str) -> None:
    install_path.mkdir(parents=True, exist_ok=True)
    (install_path / "package.json").write_text(json.dumps({"name": name, "version": version}))
    (install_path / "skills").mkdir(exist_ok=True)
    (install_path / "skills" / "x").mkdir(exist_ok=True)
    (install_path / "skills" / "x" / "SKILL.md").write_text(
        "---\nname: x\ndescription: d\n---\nbody\n"
    )
    (install_path / "agents").mkdir(exist_ok=True)
    (install_path / "agents" / "a.md").write_text("---\nname: a\ndescription: d\n---\nbody\n")


def test_load_plugins_reads_index_and_counts_contributions(fake_world: Path):
    home = fake_world / "home"
    install = home / ".claude/plugins/cache/m/sp/1.0.0"
    _write_plugin(install, "sp", "1.0.0")
    index = home / ".claude/plugins/installed_plugins.json"
    index.write_text(
        json.dumps(
            {
                "version": 2,
                "plugins": {
                    "sp@m": [
                        {
                            "scope": "user",
                            "installPath": str(install),
                            "version": "1.0.0",
                            "installedAt": "2026-01-01T00:00:00Z",
                        }
                    ]
                },
            }
        )
    )

    items = list(load_plugins(installed_plugins_index=index))
    plugins = [i for i in items if isinstance(i, Plugin)]
    assert len(plugins) == 1
    p = plugins[0]
    assert p.name == "sp@m"
    assert p.version == "1.0.0"
    assert p.install_path == install
    assert p.contributions == {"skills": 1, "agents": 1}


def test_load_plugins_returns_empty_when_no_index(tmp_path: Path):
    assert list(load_plugins(installed_plugins_index=tmp_path / "missing.json")) == []


def test_load_plugins_returns_error_for_malformed_index(fake_world: Path):
    home = fake_world / "home"
    index = home / ".claude/plugins/installed_plugins.json"
    index.write_text("{not valid json")
    items = list(load_plugins(installed_plugins_index=index))
    assert any(isinstance(i, ErrorItem) for i in items)


def test_load_plugins_marks_missing_install_path_as_error(fake_world: Path):
    home = fake_world / "home"
    index = home / ".claude/plugins/installed_plugins.json"
    index.write_text(
        json.dumps(
            {
                "version": 2,
                "plugins": {
                    "ghost@m": [{"installPath": str(home / "does-not-exist"), "version": "0"}]
                },
            }
        )
    )
    items = list(load_plugins(installed_plugins_index=index))
    plugins = [i for i in items if isinstance(i, Plugin)]
    assert len(plugins) == 1
    assert plugins[0].install_path_exists is False
