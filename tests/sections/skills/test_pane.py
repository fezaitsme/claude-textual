from __future__ import annotations

from pathlib import Path

import pytest
from textual.app import App, ComposeResult

from claude_textual.sections.skills import SECTION as SKILLS
from claude_textual.shared import paths
from claude_textual.shared.section_pane import SectionPane


class _Harness(App):
    def compose(self) -> ComposeResult:
        yield SectionPane(SKILLS, id="pane")


@pytest.fixture
def fake_world_with_skill(fake_world: Path, monkeypatch):
    skill = fake_world / "home/.claude/skills/example"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        "---\nname: example\ndescription: example desc\n---\n# Example\nbody\n"
    )
    monkeypatch.setattr(paths, "user_claude_dir", lambda: fake_world / "home/.claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: None)
    monkeypatch.setattr(
        paths,
        "installed_plugins_json",
        lambda: fake_world / "home/.claude/plugins/installed_plugins.json",
    )
    return fake_world


async def test_pane_loads_and_displays_first_item(fake_world_with_skill):
    async with _Harness().run_test() as pilot:
        pane = pilot.app.query_one("#pane", SectionPane)
        await pane.load()
        await pilot.pause()
        assert pane.item_count == 1
        assert pane.highlighted_name == "example"


async def test_pane_reload_refreshes_items(fake_world_with_skill):
    async with _Harness().run_test() as pilot:
        pane = pilot.app.query_one("#pane", SectionPane)
        await pane.load()
        await pilot.pause()
        assert pane.item_count == 1

        # Add another skill on disk
        extra = fake_world_with_skill / "home/.claude/skills/extra"
        extra.mkdir(parents=True)
        (extra / "SKILL.md").write_text("---\nname: extra\ndescription: extra desc\n---\nbody\n")

        await pane.reload()
        await pilot.pause()
        assert pane.item_count == 2


async def test_enter_focuses_detail_pane(fake_world_with_skill):
    from textual.containers import VerticalScroll
    from textual.widgets import ListView

    async with _Harness().run_test() as pilot:
        pane = pilot.app.query_one("#pane", SectionPane)
        await pane.load()
        await pilot.pause()
        pane.query_one(".pane-list", ListView).focus()
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()
        focused = pilot.app.focused
        assert focused is not None
        assert any(
            isinstance(w, VerticalScroll) and "pane-detail" in w.classes
            for w in [focused, *focused.ancestors]
        )
