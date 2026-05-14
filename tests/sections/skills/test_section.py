from __future__ import annotations

from pathlib import Path

from claude_textual.sections.skills import SECTION
from claude_textual.sections.skills.model import Skill
from claude_textual.shared.section import ErrorItem, Scope


def test_section_identity():
    assert SECTION.name == "Skills(1)"
    assert SECTION.tab_id == "skills"
    assert SECTION.hotkey == "1"


def test_render_detail_for_skill_returns_renderable():
    skill = Skill(
        name="foo",
        scope=Scope.GLOBAL,
        source_path=Path("/x/SKILL.md"),
        description="d",
        frontmatter={"name": "foo", "description": "d"},
        body="# Foo\nbody",
    )
    rendered = SECTION.render_detail(skill)
    assert rendered is not None


def test_render_detail_for_error_item_shows_traceback():
    err = ErrorItem(source_path=Path("/x/SKILL.md"), error=ValueError("nope"))
    rendered = SECTION.render_detail(err)
    import io

    from rich.console import Console

    buf = io.StringIO()
    Console(file=buf, force_terminal=False, width=80).print(rendered)
    assert "ValueError" in buf.getvalue()


def test_edit_path_for_skill_returns_skill_md():
    skill = Skill(
        name="foo",
        scope=Scope.GLOBAL,
        source_path=Path("/x/SKILL.md"),
        description=None,
        frontmatter={},
        body="",
    )
    assert SECTION.edit_path(skill) == Path("/x/SKILL.md")


def test_edit_path_for_error_item_returns_source_path():
    err = ErrorItem(source_path=Path("/x/SKILL.md"), error=Exception())
    assert SECTION.edit_path(err) == Path("/x/SKILL.md")
