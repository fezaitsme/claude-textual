"""ClaudeTextualApp — the top-level Textual application."""

from __future__ import annotations

import os
import shlex
import subprocess
from pathlib import Path
from typing import Any

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.css.query import NoMatches
from textual.widgets import Footer, Header, ListView, TabbedContent, TabPane, Tabs

from claude_textual.shared.help_modal import HelpModal
from claude_textual.shared.registry import registered_sections
from claude_textual.shared.section_pane import SectionPane


class ClaudeTextualApp(App):
    CSS_PATH = "shared/style.tcss"

    BINDINGS = [
        Binding("q", "quit", "quit"),
        Binding("l", "next_tab", "next tab", show=False),
        Binding("h", "prev_tab", "prev tab", show=False),
        Binding("e", "edit_item", "edit"),
        Binding("r", "refresh", "refresh"),
        Binding("slash", "filter", "filter"),
        Binding("escape", "cancel_filter", show=False),
        Binding("question_mark", "help", "help"),
        Binding("1", "tab_by_hotkey('1')", show=False),
        Binding("2", "tab_by_hotkey('2')", show=False),
        Binding("3", "tab_by_hotkey('3')", show=False),
        Binding("4", "tab_by_hotkey('4')", show=False),
        Binding("5", "tab_by_hotkey('5')", show=False),
        Binding("6", "tab_by_hotkey('6')", show=False),
        Binding("7", "tab_by_hotkey('7')", show=False),
        Binding("8", "tab_by_hotkey('8')", show=False),
        Binding("9", "tab_by_hotkey('9')", show=False),
    ]

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._sections = registered_sections()
        self._last_activated_tab: str | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        with TabbedContent(id="tabs"):
            for section in self._sections:
                with TabPane(section.name, id=section.tab_id):
                    yield SectionPane(section, id=f"pane-{section.tab_id}")
        yield Footer()

    async def on_mount(self) -> None:
        # Skip the tab bar in keyboard tab order — tabs switch via h/l and 1-9.
        self.query_one(Tabs).can_focus = False
        pane = self._active_pane()
        if pane is not None:
            await pane.load()
            pane.query_one(".pane-list", ListView).focus()

    @property
    def active_tab_id(self) -> str | None:
        tabs = self.query_one("#tabs", TabbedContent)
        return tabs.active or None

    def _active_pane(self) -> SectionPane | None:
        tab_id = self.active_tab_id
        if tab_id is None:
            return None
        try:
            return self.query_one(f"#pane-{tab_id}", SectionPane)
        except NoMatches:
            return None

    async def on_tabbed_content_tab_activated(self, _event: TabbedContent.TabActivated) -> None:
        pane = self._active_pane()
        if pane is None:
            return
        await pane.load()
        active = self.active_tab_id
        if active != self._last_activated_tab:
            pane.query_one(".pane-list", ListView).focus()
            self._last_activated_tab = active

    def _switch_to_tab(self, tabs: TabbedContent, new_id: str) -> None:
        # Clear focus before swapping panes. If a widget inside the current
        # TabPane is focused, hiding that pane fires a TabPane.Focused for
        # the old pane that TabbedContent uses to revert `active` back —
        # which would silently undo this switch.
        self.set_focus(None)
        tabs.active = new_id

    def action_next_tab(self) -> None:
        tabs = self.query_one("#tabs", TabbedContent)
        ids = [s.tab_id for s in self._sections]
        if not ids:
            return
        idx = ids.index(tabs.active) if tabs.active in ids else 0
        self._switch_to_tab(tabs, ids[(idx + 1) % len(ids)])

    def action_prev_tab(self) -> None:
        tabs = self.query_one("#tabs", TabbedContent)
        ids = [s.tab_id for s in self._sections]
        if not ids:
            return
        idx = ids.index(tabs.active) if tabs.active in ids else 0
        self._switch_to_tab(tabs, ids[(idx - 1) % len(ids)])

    def action_tab_by_hotkey(self, hotkey: str) -> None:
        tabs = self.query_one("#tabs", TabbedContent)
        for s in self._sections:
            if s.hotkey == hotkey:
                self._switch_to_tab(tabs, s.tab_id)
                return

    def _run_editor(self, editor: str, target: Path) -> int:
        """Suspend the TUI, run the editor, return its exit code.

        Splits $EDITOR via shlex so "code --wait" or "emacs -nw" work.
        """
        argv = shlex.split(editor) + [str(target)]
        with self.suspend():
            result = subprocess.run(argv)
        return result.returncode

    async def action_edit_item(self) -> None:
        pane = self._active_pane()
        if pane is None:
            return
        item = pane.current_item
        if item is None:
            return
        target = pane.section.edit_path(item)
        if target is None:
            self.notify("This item is not editable.", severity="information")
            return
        editor = os.environ.get("EDITOR") or os.environ.get("VISUAL")
        if not editor:
            self.notify("Set $EDITOR (or $VISUAL) to edit files.", severity="warning")
            return
        code = self._run_editor(editor, target)
        if code != 0:
            self.notify(f"$EDITOR exited with status {code}.", severity="warning")
        await pane.reload()

    async def action_refresh(self) -> None:
        pane = self._active_pane()
        if pane is None:
            return
        await pane.reload()

    async def action_filter(self) -> None:
        pane = self._active_pane()
        if pane is not None:
            await pane.start_filter()

    async def action_cancel_filter(self) -> None:
        pane = self._active_pane()
        if pane is not None:
            await pane.cancel_filter()

    def action_help(self) -> None:
        self.push_screen(HelpModal())
