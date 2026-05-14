"""Generic two-pane widget: ListView (left) + scrollable detail (right).

Hosts any Section. Owns its item cache and triggers discovery on first load.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from textual import work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.widget import Widget
from textual.widgets import Input, Label, ListItem, ListView, LoadingIndicator, Static

from claude_textual.shared.section import Item, Section


class SectionPane(Widget):
    """Generic pane that hosts a `Section`."""

    DEFAULT_CSS = ""  # Styling lives in shared/style.tcss

    BINDINGS = [
        Binding("j", "cursor_down", "down", show=False),
        Binding("k", "cursor_up", "up", show=False),
        Binding("g", "cursor_top", "top", show=False),
        Binding("G", "cursor_bottom", "bottom", show=False),
        Binding("ctrl+d", "cursor_half_page_down", show=False),
        Binding("ctrl+u", "cursor_half_page_up", show=False),
    ]

    def __init__(self, section: Section, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._section = section
        self._items: list[Item] = []
        self._loaded = False

    @property
    def section(self) -> Section:
        return self._section

    @property
    def item_count(self) -> int:
        return len(self._items)

    @property
    def highlighted_name(self) -> str | None:
        item = self.current_item
        return item.name if item is not None else None

    @property
    def current_item(self) -> Item | None:
        lv = self.query_one(".pane-list", ListView)
        if lv.index is None or not (0 <= lv.index < len(self._items)):
            return None
        return self._items[lv.index]

    def compose(self) -> ComposeResult:
        yield Input(placeholder="/filter", id="filter-input", classes="filter -hidden")
        with Horizontal(classes="pane-body"):
            yield ListView(classes="pane-list")
            yield VerticalScroll(Static(id="detail-body"), classes="pane-detail")

    async def load(self) -> None:
        """Public hook used by tests and by App.on_mount to trigger discovery."""
        if self._loaded:
            return
        await self._run_discovery()

    async def reload(self) -> None:
        self._loaded = False
        self._items = []
        await self._run_discovery()

    @work(thread=True, exclusive=True)
    def _discover_blocking(self) -> Sequence[Item]:
        return list(self._section.discover())

    async def _run_discovery(self) -> None:
        from textual.worker import WorkerCancelled, WorkerFailed

        lv = self.query_one(".pane-list", ListView)
        await lv.clear()
        await lv.append(ListItem(LoadingIndicator()))
        worker = self._discover_blocking()
        try:
            result = await worker.wait()
        except WorkerCancelled, WorkerFailed:
            # A later load()/reload() superseded this one (exclusive=True).
            # The newer call will repopulate the list; do nothing.
            return
        self._items = list(result)
        await lv.clear()
        for item in self._items:
            await lv.append(ListItem(Label(f"{item.display_prefix}  {item.name}")))
        if self._items:
            lv.index = 0
        self._loaded = True

    def on_list_view_highlighted(self, message: ListView.Highlighted) -> None:
        idx = self.query_one(".pane-list", ListView).index
        if idx is None or not (0 <= idx < len(self._items)):
            return
        item = self._items[idx]
        body = self.query_one("#detail-body", Static)
        body.update(self._section.render_detail(item))

    def action_cursor_down(self) -> None:
        self.query_one(".pane-list", ListView).action_cursor_down()

    def action_cursor_up(self) -> None:
        self.query_one(".pane-list", ListView).action_cursor_up()

    def action_cursor_top(self) -> None:
        lv = self.query_one(".pane-list", ListView)
        if self._items:
            lv.index = 0

    def action_cursor_bottom(self) -> None:
        lv = self.query_one(".pane-list", ListView)
        if self._items:
            lv.index = len(self._items) - 1

    def action_cursor_half_page_down(self) -> None:
        lv = self.query_one(".pane-list", ListView)
        if lv.index is None or not self._items:
            return
        lv.index = min(len(self._items) - 1, lv.index + max(1, self.size.height // 2))

    def action_cursor_half_page_up(self) -> None:
        lv = self.query_one(".pane-list", ListView)
        if lv.index is None or not self._items:
            return
        lv.index = max(0, lv.index - max(1, self.size.height // 2))
