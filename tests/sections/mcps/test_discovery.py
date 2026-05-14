from __future__ import annotations

import json
from pathlib import Path

from claude_textual.sections.mcps.discovery import load_mcps
from claude_textual.sections.mcps.model import Mcp
from claude_textual.shared.section import ErrorItem, Scope


def test_load_user_scope_mcps(fake_world: Path):
    home = fake_world / "home"
    cj = home / ".claude.json"
    cj.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "context7": {
                        "type": "stdio",
                        "command": "npx",
                        "args": ["-y", "@upstash/context7-mcp"],
                        "env": {"CONTEXT7_API_KEY": "secret"},
                    }
                }
            }
        )
    )

    items = list(load_mcps(claude_json=cj, project_dir=fake_world / "proj"))
    mcps = [i for i in items if isinstance(i, Mcp)]
    assert any(m.name == "context7" and m.scope is Scope.USER for m in mcps)
    m = next(m for m in mcps if m.name == "context7")
    assert m.transport == "stdio"
    assert m.command == "npx"
    assert m.env == {"CONTEXT7_API_KEY": "secret"}


def test_load_project_scope_mcps_from_mcp_json(fake_world: Path):
    proj = fake_world / "proj"
    (proj / ".mcp.json").write_text(
        json.dumps({"mcpServers": {"local-dev": {"type": "stdio", "command": "./run.sh"}}})
    )
    items = list(load_mcps(claude_json=fake_world / "home/.claude.json", project_dir=proj))
    mcps = [i for i in items if isinstance(i, Mcp)]
    assert any(m.name == "local-dev" and m.scope is Scope.LOCAL for m in mcps)


def test_enabled_flag_resolved_from_disabled_list(fake_world: Path):
    home = fake_world / "home"
    cj = home / ".claude.json"
    cj.write_text(
        json.dumps(
            {
                "mcpServers": {"a": {"command": "x"}, "b": {"command": "y"}},
                "disabledMcpjsonServers": ["b"],
            }
        )
    )
    items = list(load_mcps(claude_json=cj, project_dir=fake_world / "proj"))
    mcps = {m.name: m for m in items if isinstance(m, Mcp)}
    assert mcps["a"].enabled is True
    assert mcps["b"].enabled is False


def test_malformed_claude_json_yields_error_item(fake_world: Path):
    home = fake_world / "home"
    cj = home / ".claude.json"
    cj.write_text("{ not json")
    items = list(load_mcps(claude_json=cj, project_dir=fake_world / "proj"))
    assert any(isinstance(i, ErrorItem) for i in items)


def test_no_sources_returns_empty(tmp_path: Path):
    assert list(load_mcps(claude_json=tmp_path / "x", project_dir=tmp_path / "p")) == []
