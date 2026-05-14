from __future__ import annotations

import io
from pathlib import Path

from rich.console import Console

from claude_textual.sections.mcps import SECTION
from claude_textual.sections.mcps.model import Mcp
from claude_textual.shared.section import Scope


def test_section_identity():
    assert SECTION.name == "MCPs(4)"
    assert SECTION.hotkey == "4"


def test_render_detail_masks_env_values():
    m = Mcp(
        name="x",
        scope=Scope.USER,
        source_path=Path("/c.json"),
        transport="stdio",
        command="npx",
        args=[],
        env={"SECRET": "abcd1234"},
        enabled=True,
    )
    rendered = SECTION.render_detail(m)
    buf = io.StringIO()
    Console(file=buf, force_terminal=False, width=100).print(rendered)
    out = buf.getvalue()
    assert "SECRET" in out
    assert "abcd1234" not in out
    assert "******" in out
