"""SkillsSection — conforms to the Section protocol."""

from __future__ import annotations

import traceback
from collections.abc import Sequence
from pathlib import Path

from rich.console import RenderableType
from rich.rule import Rule

from claude_textual.sections.skills.discovery import load_skills
from claude_textual.sections.skills.model import Skill
from claude_textual.shared import paths
from claude_textual.shared.detail_widgets import KeyValueDetail, stack
from claude_textual.shared.section import ErrorItem, Item


class SkillsSection:
    name = "Skills"
    tab_id = "skills"
    hotkey = "1"

    def discover(self) -> Sequence[Item]:
        proj = paths.project_claude_dir(Path.cwd())
        return list(
            load_skills(
                user_claude=paths.user_claude_dir(),
                project_claude=proj,
                installed_plugins_index=paths.installed_plugins_json(),
            )
        )

    def render_detail(self, item: Item) -> RenderableType:
        if isinstance(item, ErrorItem):
            tb = "".join(traceback.format_exception(item.error))
            return stack(
                KeyValueDetail(
                    {
                        "Error": type(item.error).__name__,
                        "Path": str(item.source_path),
                    }
                ).render(),
                tb,
            )
        assert isinstance(item, Skill)
        header = KeyValueDetail(
            {
                "description": item.description or "",
                "scope": item.scope.name,
                "path": str(item.source_path),
            }
        ).render()
        # Body returned as a string here; SectionPane wraps it in MarkdownDetail when mounting.
        return stack(header, Rule(), item.body)

    def edit_path(self, item: Item) -> Path | None:
        return item.source_path
