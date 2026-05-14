from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from textual.containers import VerticalScroll
from textual.widgets import ListView, Tabs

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


async def test_detail_scroll_resets_when_navigating_items(fake_world: Path, monkeypatch):
    """When the detail pane is scrolled and the user navigates to a different
    list item, the detail pane should scroll back to the top — even when the
    new item's content is also tall enough to scroll."""
    # Blank-line-separated lines so RichMarkdown renders many paragraphs.
    long_body = "\n\n".join(f"line {i}" for i in range(200))
    skills_dir = fake_world / "home/.claude/skills"
    for name in ("alpha", "bravo"):
        s = skills_dir / name
        s.mkdir(parents=True)
        (s / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: {name} desc\n---\n{long_body}\n"
        )
    monkeypatch.setattr(paths, "user_claude_dir", lambda: fake_world / "home/.claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: None)
    monkeypatch.setattr(
        paths,
        "installed_plugins_json",
        lambda: fake_world / "home/.claude/plugins/installed_plugins.json",
    )
    monkeypatch.setattr(paths, "claude_json_path", lambda: fake_world / "home/.claude.json")

    async with ClaudeTextualApp().run_test(size=(120, 40)) as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        await pilot.pause()
        lv = app.query_one(".pane-list", ListView)
        scroll = app.query_one(".pane-detail", VerticalScroll)
        await pilot.pause()
        # Both items now render tall content — verify the first does.
        assert scroll.max_scroll_y > 0, (
            f"detail must be scrollable to exercise the fix, got max_scroll_y={scroll.max_scroll_y}"
        )
        scroll.scroll_to(y=scroll.max_scroll_y, animate=False, immediate=True)
        await pilot.pause()
        scrolled_y = scroll.scroll_y
        assert scrolled_y > 0
        # Sanity: pre-navigation virtual_size is large enough that scroll_y
        # would NOT clamp to 0 unless the fix actively resets it.
        prev_max = scroll.max_scroll_y
        # Navigate to item 1 — Highlighted fires, fix should reset scroll.
        lv.focus()
        await pilot.press("j")
        await pilot.pause()
        # New item's content is also long — confirm the new max would have
        # allowed retaining the previous scroll position.
        assert scroll.max_scroll_y >= min(scrolled_y, prev_max), (
            "new content too short to prove the fix — strengthen the fixture"
        )
        assert scroll.scroll_y == 0, (
            f"expected detail scroll to reset to 0 on item navigation, "
            f"got scroll_y={scroll.scroll_y}"
        )
        # Sanity: body really did swap to item 1.
        assert lv.index == 1


async def test_list_focused_on_mount(fake_world_with_skill):
    """The first tab's list is focused on mount so j/k work without pressing Tab."""
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert app.focused is app.query_one(".pane-list", ListView)


async def test_tabs_not_focusable(fake_world_with_skill):
    """The tab bar is skipped in keyboard tab order."""
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        assert app.query_one(Tabs).can_focus is False


async def test_tab_switch_focuses_new_list(fake_world_with_skill):
    """Switching tabs lands focus on the new pane's list, not the tab bar."""
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        await pilot.press("l")
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert app.active_tab_id == "agents"
        pane = app._active_pane()
        assert pane is not None
        assert app.focused is pane.query_one(".pane-list", ListView)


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


async def test_hotkey_focuses_new_list(fake_world_with_skill):
    """Numeric tab hotkeys should land focus on the new tab's list, mirroring
    the h/l behavior tested above."""
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        await pilot.press("2")
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert app.active_tab_id == "agents"
        pane = app._active_pane()
        assert pane is not None
        assert app.focused is pane.query_one(".pane-list", ListView)


async def test_help_modal_open_and_dismiss(fake_world_with_skill):
    """`?` opens the help modal; `escape` dismisses it."""
    from claude_textual.shared.help_modal import HelpModal

    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        await pilot.press("question_mark")
        await pilot.pause()
        assert isinstance(app.screen, HelpModal)
        await pilot.press("escape")
        await pilot.pause()
        assert not isinstance(app.screen, HelpModal)


async def test_refresh_during_refresh_is_safe(fake_world_with_skill):
    """Pressing `r` twice in quick succession must not raise; exclusive=True on
    the discovery worker should cancel the first run cleanly."""
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        await pilot.pause()
        pane_before = app._active_pane()
        assert pane_before is not None
        before = pane_before.item_count
        await pilot.press("r")
        await pilot.press("r")
        await app.workers.wait_for_complete()
        await pilot.pause()
        pane_after = app._active_pane()
        assert pane_after is not None
        assert pane_after.item_count == before
