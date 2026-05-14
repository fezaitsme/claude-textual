"""Reusable detail-pane building blocks.

`KeyValueDetail` is a `rich.table.Table`-backed renderable — sections compose it
in `render_detail`. `render_error_item` produces the standard ErrorItem detail
used by every section.
"""

from __future__ import annotations

import traceback

from rich.console import Group, RenderableType
from rich.table import Table

from claude_textual.shared.section import ErrorItem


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


def stack(*renderables: RenderableType) -> RenderableType:
    """Vertical stacking helper for composing detail panes."""
    return Group(*renderables)


def render_error_item(item: ErrorItem) -> RenderableType:
    """Standard ErrorItem rendering — used by every section's render_detail."""
    tb = "".join(traceback.format_exception(item.error))
    return stack(
        KeyValueDetail(
            {"Error": type(item.error).__name__, "Path": str(item.source_path)}
        ).render(),
        tb,
    )
