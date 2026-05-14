from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest

from claude_textual.app import ClaudeTextualApp
from claude_textual.shared import paths


@pytest.fixture
def world(fake_world: Path, monkeypatch):
    home = fake_world / "home"
    for n in ("alpha", "beta", "gamma"):
        d = home / f".claude/skills/{n}"
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(f"---\nname: {n}\ndescription: d\n---\nbody\n")
    monkeypatch.setattr(paths, "user_claude_dir", lambda: home / ".claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: None)
    monkeypatch.setattr(
        paths,
        "installed_plugins_json",
        lambda: home / ".claude/plugins/installed_plugins.json",
    )
    monkeypatch.setattr(paths, "claude_json_path", lambda: home / ".claude.json")
    return fake_world


async def test_filter_narrows_list(world):
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        pane = app._active_pane()
        assert pane is not None
        assert pane.item_count == 3

        await pilot.press("/")
        await pilot.pause()
        for ch in "alp":
            await pilot.press(ch)
        await pilot.pause()
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert pane.visible_count == 1
        assert pane.highlighted_name == "alpha"


async def test_filter_escape_restores_full_list(world):
    async with ClaudeTextualApp().run_test() as pilot:
        app = cast(ClaudeTextualApp, pilot.app)
        await app.workers.wait_for_complete()
        pane = app._active_pane()
        assert pane is not None

        await pilot.press("/")
        for ch in "alp":
            await pilot.press(ch)
        await pilot.pause()
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert pane.visible_count == 1

        await pilot.press("escape")
        await pilot.pause()
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert pane.visible_count == 3
