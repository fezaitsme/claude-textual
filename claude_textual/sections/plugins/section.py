from __future__ import annotations

import traceback
from collections.abc import Sequence
from pathlib import Path

from rich.console import RenderableType

from claude_textual.sections.plugins.discovery import load_plugins
from claude_textual.sections.plugins.model import Plugin
from claude_textual.shared import paths
from claude_textual.shared.detail_widgets import KeyValueDetail, stack
from claude_textual.shared.section import ErrorItem, Item


class PluginsSection:
    name = "Plugins"
    tab_id = "plugins"
    hotkey = "3"

    def discover(self) -> Sequence[Item]:
        return list(load_plugins(installed_plugins_index=paths.installed_plugins_json()))

    def render_detail(self, item: Item) -> RenderableType:
        if isinstance(item, ErrorItem):
            tb = "".join(traceback.format_exception(item.error))
            return stack(
                KeyValueDetail(
                    {"Error": type(item.error).__name__, "Path": str(item.source_path)}
                ).render(),
                tb,
            )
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
