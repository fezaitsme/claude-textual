from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from claude_textual.sections.mcps.model import Mcp
from claude_textual.shared.section import ErrorItem, Item, Scope


def load_mcps(claude_json: Path | None, project_dir: Path | None) -> Iterable[Item]:
    items: list[Item] = []
    if claude_json and claude_json.is_file():
        items.extend(_load_user_scope(claude_json))
    if project_dir is not None:
        items.extend(_load_project_mcp_json(project_dir))
    return items


def _load_user_scope(claude_json: Path) -> list[Item]:
    try:
        data = json.loads(claude_json.read_text())
    except Exception as e:
        return [ErrorItem(source_path=claude_json, error=e)]
    return _extract_servers(data, claude_json, Scope.USER)


def _load_project_mcp_json(project_dir: Path) -> list[Item]:
    p = project_dir / ".mcp.json"
    if not p.is_file():
        return []
    try:
        data = json.loads(p.read_text())
    except Exception as e:
        return [ErrorItem(source_path=p, error=e)]
    return _extract_servers(data, p, Scope.LOCAL)


def _extract_servers(data: object, source: Path, scope: Scope) -> list[Item]:
    if not isinstance(data, dict):
        return []
    servers = data.get("mcpServers") or {}
    if not isinstance(servers, dict):
        return []
    raw_disabled = data.get("disabledMcpjsonServers") or []
    disabled = set(raw_disabled) if isinstance(raw_disabled, list) else set()
    items: list[Item] = []
    for name, spec in servers.items():
        if not isinstance(spec, dict):
            continue
        items.append(_mk(name, spec, source, scope, disabled))
    return items


def _mk(name: str, spec: dict, source: Path, scope: Scope, disabled: set) -> Mcp:
    return Mcp(
        name=name,
        scope=scope,
        source_path=source,
        transport=spec.get("type", "stdio"),
        command=spec.get("command", ""),
        args=list(spec.get("args") or []),
        env=dict(spec.get("env") or {}),
        enabled=name not in disabled,
    )
