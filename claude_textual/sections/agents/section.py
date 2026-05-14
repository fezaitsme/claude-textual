from __future__ import annotations

import traceback
from collections.abc import Sequence
from pathlib import Path

from rich.console import RenderableType
from rich.markdown import Markdown as RichMarkdown
from rich.rule import Rule

from claude_textual.sections.agents.discovery import load_agents
from claude_textual.sections.agents.model import Agent
from claude_textual.shared import paths
from claude_textual.shared.detail_widgets import KeyValueDetail, stack
from claude_textual.shared.section import ErrorItem, Item


class AgentsSection:
    name = "Agents"
    tab_id = "agents"
    hotkey = "2"

    def discover(self) -> Sequence[Item]:
        return list(
            load_agents(
                user_claude=paths.user_claude_dir(),
                project_claude=paths.project_claude_dir(Path.cwd()),
            )
        )

    def render_detail(self, item: Item) -> RenderableType:
        if isinstance(item, ErrorItem):
            tb = "".join(traceback.format_exception(item.error))
            return stack(
                KeyValueDetail(
                    {"Error": type(item.error).__name__, "Path": str(item.source_path)}
                ).render(),
                tb,
            )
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
