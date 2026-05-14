from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest

from claude_textual.app import ClaudeTextualApp
from claude_textual.shared import paths


@pytest.fixture
def world(fake_world: Path, monkeypatch):
    home = fake_world / "home"
    skill = home / ".claude/skills/example"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: example\ndescription: d\n---\nbody\n")
    monkeypatch.setattr(paths, "user_claude_dir", lambda: home / ".claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: None)
    monkeypatch.setattr(
        paths,
        "installed_plugins_json",
        lambda: home / ".claude/plugins/installed_plugins.json",
    )
    monkeypatch.setattr(paths, "claude_json_path", lambda: home / ".claude.json")
    return fake_world


async def test_r_picks_up_newly_added_skill(world):
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        pane = app._active_pane()
        assert pane is not None
        assert pane.item_count == 1

        new = world / "home/.claude/skills/added"
        new.mkdir(parents=True)
        (new / "SKILL.md").write_text("---\nname: added\ndescription: d\n---\nbody\n")

        await pilot.press("r")
        await app.workers.wait_for_complete()
        assert pane.item_count == 2
