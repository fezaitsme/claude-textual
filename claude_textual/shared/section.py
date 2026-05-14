"""Section protocol, Item base, Scope enum.

All sections produce `Item` (or `ErrorItem`) instances. Sections themselves
conform structurally to the `Section` protocol; see `Section` below.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Protocol, runtime_checkable

from rich.console import RenderableType


class Scope(Enum):
    GLOBAL = "G"
    LOCAL = "L"
    PLUGIN = "P"
    USER = "U"
    ERROR = "!"


@dataclass
class Item:
    name: str
    scope: Scope
    source_path: Path

    @property
    def display_prefix(self) -> str:
        return self.scope.value


@dataclass
class ErrorItem(Item):
    error: Exception = field(default_factory=Exception)

    def __init__(self, source_path: Path, error: Exception):
        super().__init__(name=str(source_path), scope=Scope.ERROR, source_path=source_path)
        self.error = error


@runtime_checkable
class Section(Protocol):
    name: str
    tab_id: str
    hotkey: str

    def discover(self) -> Sequence[Item]: ...
    def render_detail(self, item: Item) -> RenderableType: ...
    def edit_path(self, item: Item) -> Path | None: ...
