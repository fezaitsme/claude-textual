from __future__ import annotations

import io

from rich.console import Console

from claude_textual.shared.detail_widgets import KeyValueDetail, MarkdownDetail


def test_key_value_detail_renders_aligned_rows():
    kv = KeyValueDetail({"description": "foo", "path": "/x"})
    buf = io.StringIO()
    Console(file=buf, force_terminal=False, width=80).print(kv.render())
    rendered = buf.getvalue()
    assert "description" in rendered and "foo" in rendered
    assert "path" in rendered and "/x" in rendered


def test_markdown_detail_carries_body():
    md = MarkdownDetail("# Title\n\nbody")
    # The widget exposes the source via `.markdown`
    assert "Title" in md.markdown
