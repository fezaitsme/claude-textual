from __future__ import annotations

from claude_textual.sections.agents import SECTION


def test_section_identity():
    assert SECTION.name == "Agents"
    assert SECTION.tab_id == "agents"
    assert SECTION.hotkey == "2"
