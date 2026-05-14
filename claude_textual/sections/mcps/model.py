from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from claude_textual.shared.section import Item, Scope


@dataclass(init=False)
class Mcp(Item):
    transport: str
    command: str
    args: list
    env: dict
    enabled: bool

    def __init__(
        self,
        name: str,
        scope: Scope,
        source_path: Path,
        transport: str,
        command: str,
        args: list,
        env: dict,
        enabled: bool,
    ) -> None:
        super().__init__(name=name, scope=scope, source_path=source_path)
        self.transport = transport
        self.command = command
        self.args = args
        self.env = env
        self.enabled = enabled
