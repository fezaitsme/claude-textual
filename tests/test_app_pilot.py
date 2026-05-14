from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from textual.containers import VerticalScroll
from textual.widgets import ListView

from claude_textual.app import ClaudeTextualApp
from claude_textual.shared import paths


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
    monkeypatch.setattr(paths, "claude_json_path", lambda: fake_world / "home/.claude.json")
    return fake_world


async def test_app_mounts_and_first_tab_loads(fake_world_with_skill):
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await pilot.pause()
        # Wait for the first tab's discovery worker
        await app.workers.wait_for_complete()
        pane = app._active_pane()
        assert pane is not None
        assert pane.item_count == 1


async def test_list_pane_fills_available_height(fake_world_with_skill):
    """Regression: SectionPane previously had height: auto, which collapsed
    pane-body (height: 1fr) to 0 and hid all items behind the list border."""
    async with ClaudeTextualApp().run_test(size=(120, 40)) as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await pilot.pause()
        await app.workers.wait_for_complete()
        lv = app.query_one(".pane-list", ListView)
        # Borders alone account for 2 rows; needs many more for items to appear.
        assert lv.region.height > 10


async def test_enter_on_list_focuses_detail_pane(fake_world_with_skill):
    """Pressing Enter on a list item moves focus to the detail pane so the
    user can scroll its contents."""
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        lv = app.query_one(".pane-list", ListView)
        lv.focus()
        await pilot.pause()
        assert app.focused is lv
        await pilot.press("enter")
        await pilot.pause()
        scroll = app.query_one(".pane-detail", VerticalScroll)
        assert app.focused is scroll


async def test_j_in_detail_scrolls_content_not_list(fake_world_with_skill):
    """When detail pane has focus, j scrolls the detail content rather than
    triggering the parent SectionPane's list-cursor binding."""
    from textual.widgets import Static

    async with ClaudeTextualApp().run_test(size=(120, 40)) as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        lv = app.query_one(".pane-list", ListView)
        lv.focus()
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()
        scroll = app.query_one(".pane-detail", VerticalScroll)
        assert app.focused is scroll
        # Force a body taller than the viewport so scrolling is observable
        # regardless of what the section's render_detail produces.
        body = app.query_one("#detail-body", Static)
        body.update("\n".join(f"line {i}" for i in range(200)))
        await pilot.pause()
        assert scroll.max_scroll_y > 0
        await pilot.press("j")
        await pilot.pause()
        assert scroll.scroll_y > 0


async def test_hotkey_switches_tab(fake_world_with_skill):
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        # The Skills hotkey is "1" — switching to a non-existent "9" should be a no-op
        await pilot.press("1")
        await pilot.pause()
        assert app.active_tab_id == "skills"


async def test_tab_switch_works_when_list_focused(fake_world_with_skill):
    """Regression: pressing 'l' while the ListView (or detail pane) is focused
    must switch tabs. TabbedContent reverts `active` when a TabPane descendant
    is focused, so the switch has to clear focus first."""
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        lv = app.query_one(".pane-list", ListView)
        lv.focus()
        await pilot.pause()
        assert app.active_tab_id == "skills"
        await pilot.press("l")
        await pilot.pause()
        assert app.active_tab_id == "agents"


async def test_tab_hotkey_works_when_list_focused(fake_world_with_skill):
    """Regression: numeric tab hotkeys must work even when ListView is focused."""
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        lv = app.query_one(".pane-list", ListView)
        lv.focus()
        await pilot.pause()
        await pilot.press("3")
        await pilot.pause()
        assert app.active_tab_id == "plugins"


async def test_tab_switch_works_when_detail_focused(fake_world_with_skill):
    """Regression: pressing 'l' while the detail pane is focused must switch tabs."""
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        lv = app.query_one(".pane-list", ListView)
        lv.focus()
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()
        scroll = app.query_one(".pane-detail", VerticalScroll)
        assert app.focused is scroll
        await pilot.press("l")
        await pilot.pause()
        assert app.active_tab_id == "agents"
