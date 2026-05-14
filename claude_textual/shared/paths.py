"""Path resolution. Functions return Path objects that may not exist.

Never raises. Callers handle missing.
"""

from __future__ import annotations

import os
from pathlib import Path


def user_claude_dir() -> Path:
    return Path(os.environ.get("HOME", "")) / ".claude"


def claude_json_path() -> Path:
    return Path(os.environ.get("HOME", "")) / ".claude.json"


def installed_plugins_json() -> Path:
    return user_claude_dir() / "plugins" / "installed_plugins.json"


def project_claude_dir(start: Path) -> Path | None:
    """Walk up from `start` and return the first .claude dir found, else None."""
    cur = start.resolve()
    while True:
        candidate = cur / ".claude"
        if candidate.is_dir():
            return candidate
        if cur.parent == cur:
            return None
        cur = cur.parent


def project_mcp_json(start: Path) -> Path | None:
    """Return <start>/.mcp.json if it exists, else None."""
    candidate = start / ".mcp.json"
    return candidate if candidate.is_file() else None


def project_cwd() -> Path:
    """Return the current working directory.

    Indirected through this shim so tests can monkeypatch a single symbol
    rather than relying on `chdir` to fake the project root.
    """
    return Path.cwd()
