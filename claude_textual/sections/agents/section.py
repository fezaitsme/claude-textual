from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from rich.console import RenderableType
from rich.markdown import Markdown as RichMarkdown
from rich.rule import Rule

from claude_textual.sections.agents.discovery import load_agents
from claude_textual.sections.agents.model import Agent
from claude_textual.shared import paths
from claude_textual.shared.detail_widgets import KeyValueDetail, render_error_item, stack
from claude_textual.shared.section import ErrorItem, Item


def _format_fm_value(v: object) -> str:
    if isinstance(v, str):
        return v
    if isinstance(v, list) and all(not isinstance(x, (list, dict)) for x in v):
        return ", ".join(str(x) for x in v)
    return str(v)


class AgentsSection:
    name = "Agents"
    tab_id = "agents"
    hotkey = "2"

    def discover(self) -> Sequence[Item]:
        return list(
            load_agents(
                user_claude=paths.user_claude_dir(),
                project_claude=paths.project_claude_dir(paths.project_cwd()),
            )
        )

    def render_detail(self, item: Item) -> RenderableType:
        if isinstance(item, ErrorItem):
            return render_error_item(item)
        assert isinstance(item, Agent)
        header = KeyValueDetail(
            {
                "description": item.description or "",
                "scope": item.scope.name,
                "path": str(item.source_path),
            }
        ).render()
        return stack(header, Rule(), RichMarkdown(item.body))

    def edit_path(self, item: Item) -> Path | None:
        return item.source_path
