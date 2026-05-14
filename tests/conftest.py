"""Shared test fixtures.

`fake_world` builds a tmp_path tree mimicking the layout the TUI reads:

    fake_world/
      home/.claude/{skills,agents,plugins/cache/<m>/<p>/<v>}
      home/.claude.json
      proj/.claude/{skills,agents}
      proj/.mcp.json

It also isolates `$HOME` and the working directory to the tmp tree, so code
that reads `os.environ["HOME"]` or calls `Path.cwd()` lands inside it.
"""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def fake_world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    proj = tmp_path / "proj"
    (home / ".claude" / "skills").mkdir(parents=True)
    (home / ".claude" / "agents").mkdir(parents=True)
    (home / ".claude" / "plugins" / "cache").mkdir(parents=True)
    (proj / ".claude" / "skills").mkdir(parents=True)
    (proj / ".claude" / "agents").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.chdir(proj)
    return tmp_path
