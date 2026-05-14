from __future__ import annotations

from pathlib import Path

import pytest

from claude_textual.shared.registry import registered_sections
from claude_textual.shared.section import Item, Section


def test_registry_picks_up_skills_section():
    sections = registered_sections()
    assert any(s.tab_id == "skills" for s in sections)


def test_registry_orders_by_hotkey():
    sections = registered_sections()
    hotkeys = [s.hotkey for s in sections]
    assert hotkeys == sorted(hotkeys)


@pytest.mark.parametrize("tab_id", [s.tab_id for s in registered_sections()])
def test_section_conforms_to_protocol(tab_id: str, fake_world: Path, monkeypatch):
    from claude_textual.shared import paths

    monkeypatch.setattr(paths, "user_claude_dir", lambda: fake_world / "home/.claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: fake_world / "proj/.claude")
    monkeypatch.setattr(
        paths,
        "installed_plugins_json",
        lambda: fake_world / "home/.claude/plugins/installed_plugins.json",
    )
    monkeypatch.setattr(paths, "claude_json_path", lambda: fake_world / "home/.claude.json")

    section = next(s for s in registered_sections() if s.tab_id == tab_id)

    assert isinstance(section.name, str) and section.name
    assert isinstance(section.tab_id, str) and section.tab_id
    assert section.hotkey.isdigit()
    items = list(section.discover())
    for item in items[:3]:
        assert isinstance(item, Item)
        section.render_detail(item)
        ep = section.edit_path(item)
        assert ep is None or isinstance(ep, Path)


def test_registry_invariants():
    sections = registered_sections()
    assert len(sections) >= 1
    tab_ids = [s.tab_id for s in sections]
    hotkeys = [s.hotkey for s in sections]
    assert len(set(tab_ids)) == len(tab_ids), f"duplicate tab_ids: {tab_ids}"
    assert len(set(hotkeys)) == len(hotkeys), f"duplicate hotkeys: {hotkeys}"
