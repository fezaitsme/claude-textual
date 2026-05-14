from __future__ import annotations

from pathlib import Path

from claude_textual.sections.plugins import SECTION
from claude_textual.sections.plugins.model import Plugin


def test_section_identity():
    assert SECTION.name == "Plugins(3)"
    assert SECTION.hotkey == "3"


def test_edit_path_is_none_for_plugin():
    p = Plugin(
        name="x@m",
        source_path=Path("/idx.json"),
        marketplace="m",
        version="1",
        install_path=Path("/x"),
        install_path_exists=True,
        installed_at="",
        contributions={},
    )
    assert SECTION.edit_path(p) is None
