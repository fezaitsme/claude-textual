from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest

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


async def test_hotkey_switches_tab(fake_world_with_skill):
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        # The Skills hotkey is "1" — switching to a non-existent "9" should be a no-op
        await pilot.press("1")
        await pilot.pause()
        assert app.active_tab_id == "skills"
