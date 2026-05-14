from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from rich.console import RenderableType

from claude_textual.sections.plugins.discovery import load_plugins
from claude_textual.sections.plugins.model import Plugin
from claude_textual.shared import paths
from claude_textual.shared.detail_widgets import KeyValueDetail, render_error_item
from claude_textual.shared.section import ErrorItem, Item


class PluginsSection:
    name = "Plugins(3)"
    tab_id = "plugins"
    hotkey = "3"

    def discover(self) -> Sequence[Item]:
        return list(load_plugins(installed_plugins_index=paths.installed_plugins_json()))

    def render_detail(self, item: Item) -> RenderableType:
        if isinstance(item, ErrorItem):
            return render_error_item(item)
        assert isinstance(item, Plugin)
        rows = {
            "marketplace": item.marketplace,
            "version": item.version,
            "install path": str(item.install_path)
            + ("" if item.install_path_exists else "  [MISSING]"),
            "installed at": item.installed_at or "",
        }
        if item.contributions:
            rows["contributes"] = ", ".join(f"{k}: {v}" for k, v in item.contributions.items())
        return KeyValueDetail(rows).render()

    def edit_path(self, item: Item) -> Path | None:
        return None  # plugins are installed, not edited
