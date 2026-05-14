"""Walk the filesystem and collect SKILL.md files into Skill / ErrorItem entries."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from claude_textual.sections.skills.model import Skill
from claude_textual.shared.frontmatter import parse_frontmatter
from claude_textual.shared.section import ErrorItem, Item, Scope


def load_skills(
    user_claude: Path | None,
    project_claude: Path | None,
    installed_plugins_index: Path | None,
) -> Iterable[Item]:
    items: list[Item] = []
    if user_claude:
        items.extend(_scan_dir(user_claude / "skills", Scope.GLOBAL))
    if project_claude:
        items.extend(_scan_dir(project_claude / "skills", Scope.LOCAL))
    if installed_plugins_index:
        items.extend(_scan_plugin_skills(installed_plugins_index))
    return items


def _scan_dir(skills_root: Path, scope: Scope) -> list[Item]:
    if not skills_root.is_dir():
        return []
    results: list[Item] = []
    for skill_dir in sorted(skills_root.iterdir()):
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            continue
        results.append(_load_one(skill_md, scope))
    return results


def _scan_plugin_skills(index_path: Path) -> list[Item]:
    if not index_path.is_file():
        return []
    try:
        data = json.loads(index_path.read_text())
    except Exception as e:
        return [ErrorItem(source_path=index_path, error=e)]
    results: list[Item] = []
    for _key, installs in (data.get("plugins") or {}).items():
        for install in installs or []:
            install_path = Path(install.get("installPath", ""))
            results.extend(_scan_dir(install_path / "skills", Scope.PLUGIN))
    return results


def _load_one(skill_md: Path, scope: Scope) -> Item:
    try:
        text = skill_md.read_text()
        fm, body = parse_frontmatter(text)
        name = (fm.get("name") or skill_md.parent.name).strip()
        description = fm.get("description")
        return Skill(
            name=name,
            scope=scope,
            source_path=skill_md,
            description=description,
            frontmatter=fm,
            body=body,
        )
    except Exception as e:
        return ErrorItem(source_path=skill_md, error=e)
