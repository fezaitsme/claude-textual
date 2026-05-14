from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from rich.console import RenderableType

from claude_textual.sections.mcps.discovery import load_mcps
from claude_textual.sections.mcps.model import Mcp
from claude_textual.shared import paths
from claude_textual.shared.detail_widgets import KeyValueDetail, render_error_item
from claude_textual.shared.section import ErrorItem, Item


class McpsSection:
    name = "MCPs(4)"
    tab_id = "mcps"
    hotkey = "4"

    def discover(self) -> Sequence[Item]:
        return list(
            load_mcps(
                claude_json=paths.claude_json_path(),
                project_dir=paths.project_cwd(),
            )
        )

    def render_detail(self, item: Item) -> RenderableType:
        if isinstance(item, ErrorItem):
            return render_error_item(item)
        assert isinstance(item, Mcp)
        env_display = "\n".join(f"  {k}: ******" for k in item.env)
        rows = {
            "scope": item.scope.name,
            "transport": item.transport,
            "command": item.command + (" " + " ".join(item.args) if item.args else ""),
            "enabled": "yes" if item.enabled else "no",
            "source": str(item.source_path),
        }
        if item.env:
            rows["env"] = env_display
        return KeyValueDetail(rows).render()

    def edit_path(self, item: Item) -> Path | None:
        return item.source_path
