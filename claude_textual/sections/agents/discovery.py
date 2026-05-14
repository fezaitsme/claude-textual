from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from claude_textual.sections.agents.model import Agent
from claude_textual.shared.frontmatter import parse_frontmatter
from claude_textual.shared.section import ErrorItem, Item, Scope


def load_agents(user_claude: Path | None, project_claude: Path | None) -> Iterable[Item]:
    items: list[Item] = []
    if user_claude:
        items.extend(_scan_dir(user_claude / "agents", Scope.GLOBAL))
    if project_claude:
        items.extend(_scan_dir(project_claude / "agents", Scope.LOCAL))
    return items


def _scan_dir(agents_root: Path, scope: Scope) -> list[Item]:
    if not agents_root.is_dir():
        return []
    try:
        entries = sorted(agents_root.glob("*.md"))
    except OSError as e:
        return [ErrorItem(source_path=agents_root, error=e)]
    results: list[Item] = []
    for md in entries:
        results.append(_load_one(md, scope))
    return results


def _load_one(md: Path, scope: Scope) -> Item:
    try:
        text = md.read_text()
        fm, body = parse_frontmatter(text)
        name = (fm.get("name") or md.stem).strip()
        return Agent(
            name=name,
            scope=scope,
            source_path=md,
            description=fm.get("description"),
            frontmatter=fm,
            body=body,
        )
    except Exception as e:
        return ErrorItem(source_path=md, error=e)
