from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from claude_textual.sections.plugins.model import Plugin
from claude_textual.shared.section import ErrorItem, Item


def load_plugins(installed_plugins_index: Path | None) -> Iterable[Item]:
    if installed_plugins_index is None or not installed_plugins_index.is_file():
        return []
    try:
        data = json.loads(installed_plugins_index.read_text())
    except Exception as e:
        return [ErrorItem(source_path=installed_plugins_index, error=e)]
    if not isinstance(data, dict):
        return []
    plugins = data.get("plugins") or {}
    if not isinstance(plugins, dict):
        return []
    items: list[Item] = []
    for plugin_key, installs in plugins.items():
        if not isinstance(installs, list):
            continue
        for install in installs:
            if not isinstance(install, dict):
                continue
            items.append(_make_plugin(plugin_key, install, installed_plugins_index))
    return items


def _make_plugin(plugin_key: str, install: dict, source: Path) -> Plugin:
    install_path = Path(install.get("installPath", ""))
    marketplace = plugin_key.split("@", 1)[1] if "@" in plugin_key else ""
    exists = install_path.is_dir()
    contributions = _count_contributions(install_path) if exists else {}
    return Plugin(
        name=plugin_key,
        source_path=source,
        marketplace=marketplace,
        version=install.get("version", ""),
        install_path=install_path,
        install_path_exists=exists,
        installed_at=install.get("installedAt", ""),
        contributions=contributions,
    )


def _count_contributions(install_path: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    skills = install_path / "skills"
    if skills.is_dir():
        n = sum(1 for d in skills.iterdir() if (d / "SKILL.md").is_file())
        if n:
            counts["skills"] = n
    agents = install_path / "agents"
    if agents.is_dir():
        n = sum(1 for f in agents.glob("*.md"))
        if n:
            counts["agents"] = n
    commands = install_path / "commands"
    if commands.is_dir():
        n = sum(1 for f in commands.glob("*.md"))
        if n:
            counts["commands"] = n
    hooks = install_path / "hooks"
    if hooks.is_dir():
        n = sum(1 for _ in hooks.iterdir())
        if n:
            counts["hooks"] = n
    return counts
