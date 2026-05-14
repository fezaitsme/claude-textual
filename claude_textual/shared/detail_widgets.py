"""Reusable detail-pane building blocks.

`KeyValueDetail` is a `rich.table.Table`-backed renderable — sections compose it
in `render_detail`. `MarkdownDetail` wraps Textual's `Markdown` widget for the
body section.
"""

from __future__ import annotations

from rich.console import Group, RenderableType
from rich.table import Table
from textual.widgets import Markdown


class KeyValueDetail:
    """A two-column key/value renderable. Use in section.render_detail()."""

    def __init__(self, rows: dict[str, str]):
        self._rows = rows

    def render(self) -> RenderableType:
        table = Table.grid(padding=(0, 2))
        table.add_column(style="bold dim", justify="right")
        table.add_column()
        for k, v in self._rows.items():
            table.add_row(k + ":", v)
        return table


class MarkdownDetail(Markdown):
    """Textual Markdown widget. Stores source text for inspection in tests."""

    def __init__(self, markdown: str, **kwargs):
        super().__init__(markdown, **kwargs)
        self.markdown = markdown


def stack(*renderables: RenderableType) -> RenderableType:
    """Vertical stacking helper for composing detail panes."""
    return Group(*renderables)
