from __future__ import annotations

from pathlib import Path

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


async def test_e_invokes_editor_with_focused_item_path(world, monkeypatch):
    monkeypatch.setenv("EDITOR", "true")
    captured: list[tuple[str, str]] = []

    def fake_run_editor(self, editor: str, target):
        captured.append((editor, str(target)))
        return 0

    monkeypatch.setattr(ClaudeTextualApp, "_run_editor", fake_run_editor)

    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        await pilot.press("e")
        await pilot.pause()

    assert captured, "expected _run_editor to have been called"
    assert captured[0][0] == "true"
    assert captured[0][1].endswith("/SKILL.md")


async def test_e_notifies_when_editor_unset(world, monkeypatch):
    monkeypatch.delenv("EDITOR", raising=False)
    monkeypatch.delenv("VISUAL", raising=False)

    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        await pilot.press("e")
        await pilot.pause()
        assert pilot.app.is_running


async def test_e_handles_multi_word_editor(world, monkeypatch):
    monkeypatch.setenv("EDITOR", "code --wait")
    captured: list[list[str]] = []

    def fake_subprocess_run(argv, **kwargs):
        captured.append(list(argv))

        class R:
            returncode = 0

        return R()

    import contextlib

    import claude_textual.app as app_mod

    monkeypatch.setattr(app_mod.subprocess, "run", fake_subprocess_run)
    monkeypatch.setattr(ClaudeTextualApp, "suspend", lambda self: contextlib.nullcontext())

    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        await pilot.press("e")
        await pilot.pause()

    assert captured, "expected subprocess.run to be called"
    assert captured[0][:2] == ["code", "--wait"]
    assert captured[0][-1].endswith("/SKILL.md")


async def test_e_does_nothing_for_plugins_tab(world, monkeypatch):
    monkeypatch.setenv("EDITOR", "true")
    called: list = []

    def fake_run_editor(self, editor, target):
        called.append((editor, str(target)))
        return 0

    monkeypatch.setattr(ClaudeTextualApp, "_run_editor", fake_run_editor)

    home = world / "home"
    plug = home / ".claude/plugins/cache/m/sp/1.0.0"
    plug.mkdir(parents=True)
    (plug / "package.json").write_text('{"name":"sp","version":"1.0.0"}')
    index = home / ".claude/plugins/installed_plugins.json"
    index.write_text(
        '{"version":2,"plugins":{"sp@m":[{"installPath":"' + str(plug) + '","version":"1.0.0"}]}}'
    )

    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        await pilot.press("3")  # Plugins tab
        await pilot.app.workers.wait_for_complete()
        await pilot.press("e")
        await pilot.pause()

    assert called == []
