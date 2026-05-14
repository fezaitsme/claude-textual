"""? key — keymap modal."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container
from textual.screen import ModalScreen
from textual.widgets import Static

KEYS: list[tuple[str, str]] = [
    ("j / k", "move down / up"),
    ("g / G", "top / bottom"),
    ("ctrl+d / ctrl+u", "half-page down / up"),
    ("h / l", "previous / next tab"),
    ("1-9", "jump to tab by hotkey"),
    ("enter", "focus detail pane"),
    ("escape", "return focus to list / cancel filter"),
    ("e", "open in $EDITOR"),
    ("r", "refresh current section"),
    ("/", "filter current list"),
    ("?", "this help"),
    ("q", "quit"),
]


class HelpModal(ModalScreen):
    BINDINGS = [
        Binding("escape", "dismiss", show=False),
        Binding("q", "dismiss", show=False),
    ]

    def compose(self) -> ComposeResult:
        lines = "\n".join(f"  {k:<22} {desc}" for k, desc in KEYS)
        yield Container(Static("Keybindings\n\n" + lines + "\n\n(esc to close)"))
