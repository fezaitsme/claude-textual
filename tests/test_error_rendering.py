from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest

from claude_textual.app import ClaudeTextualApp
from claude_textual.shared import paths


@pytest.fixture
def broken_world(fake_world: Path, monkeypatch):
    home = fake_world / "home"
    broken = home / ".claude/skills/broken"
    broken.mkdir(parents=True)
    (broken / "SKILL.md").write_text("---\nkey: : :\n---\nbody\n")
    monkeypatch.setattr(paths, "user_claude_dir", lambda: home / ".claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: None)
    monkeypatch.setattr(
        paths,
        "installed_plugins_json",
        lambda: home / ".claude/plugins/installed_plugins.json",
    )
    monkeypatch.setattr(paths, "claude_json_path", lambda: home / ".claude.json")
    return fake_world


async def test_broken_skill_renders_as_error_item(broken_world):
    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        app = cast(ClaudeTextualApp, pilot.app)
        pane = app._active_pane()
        assert pane is not None
        assert pane.item_count == 1
        item = pane.current_item
        assert item is not None
        assert item.display_prefix == "!"
