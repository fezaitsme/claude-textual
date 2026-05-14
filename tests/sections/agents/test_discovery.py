from __future__ import annotations

from pathlib import Path

from claude_textual.sections.agents.discovery import load_agents
from claude_textual.sections.agents.model import Agent
from claude_textual.shared.section import ErrorItem, Scope


def _write_agent(folder: Path, filename: str, description: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / filename).write_text(
        f"---\nname: {filename[:-3]}\ndescription: {description}\n---\n# {filename[:-3]}\nBody\n"
    )


def test_load_agents_finds_global_and_local(fake_world: Path):
    home = fake_world / "home"
    proj = fake_world / "proj"
    _write_agent(home / ".claude/agents", "code-reviewer.md", "global a")
    _write_agent(proj / ".claude/agents", "local-helper.md", "local a")

    items = list(load_agents(user_claude=home / ".claude", project_claude=proj / ".claude"))

    by_name = {i.name: i for i in items if isinstance(i, Agent)}
    assert by_name["code-reviewer"].scope is Scope.GLOBAL
    assert by_name["local-helper"].scope is Scope.LOCAL
    assert by_name["code-reviewer"].description == "global a"


def test_load_agents_returns_error_for_malformed_yaml(fake_world: Path):
    home = fake_world / "home"
    (home / ".claude/agents").mkdir(parents=True, exist_ok=True)
    (home / ".claude/agents/broken.md").write_text("---\nkey: : :\n---\nbody\n")

    items = list(load_agents(user_claude=home / ".claude", project_claude=None))
    errors = [i for i in items if isinstance(i, ErrorItem)]
    assert len(errors) == 1


def test_load_agents_handles_missing_dirs(tmp_path: Path):
    items = list(load_agents(user_claude=tmp_path / "nope", project_claude=None))
    assert items == []
