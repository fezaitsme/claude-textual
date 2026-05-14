from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from claude_textual.shared.section import Item, Scope


@dataclass(init=False)
class Plugin(Item):
    marketplace: str
    version: str
    install_path: Path
    install_path_exists: bool
    installed_at: str
    contributions: dict

    def __init__(
        self,
        name: str,
        source_path: Path,
        marketplace: str,
        version: str,
        install_path: Path,
        install_path_exists: bool,
        installed_at: str,
        contributions: dict,
    ) -> None:
        # Plugins are scope-less in the G/L/P sense — they're metadata.
        # Map scope to GLOBAL for the prefix; detail makes the actual nature clear.
        super().__init__(name=name, scope=Scope.GLOBAL, source_path=source_path)
        self.marketplace = marketplace
        self.version = version
        self.install_path = install_path
        self.install_path_exists = install_path_exists
        self.installed_at = installed_at
        self.contributions = contributions
