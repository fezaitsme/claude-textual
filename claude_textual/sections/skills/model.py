"""Skill item: a SKILL.md plus its parsed frontmatter and body."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from claude_textual.shared.section import Item, Scope


@dataclass(init=False)
class Skill(Item):
    description: str | None
    frontmatter: dict
    body: str

    def __init__(
        self,
        name: str,
        scope: Scope,
        source_path: Path,
        description: str | None,
        frontmatter: dict,
        body: str,
    ) -> None:
        super().__init__(name=name, scope=scope, source_path=source_path)
        self.description = description
        self.frontmatter = frontmatter
        self.body = body
