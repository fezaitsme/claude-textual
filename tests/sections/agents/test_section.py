from __future__ import annotations

from claude_textual.sections.agents import SECTION


def test_section_identity():
    assert SECTION.name == "Agents"
    assert SECTION.tab_id == "agents"
    assert SECTION.hotkey == "2"


def test_agents_render_detail():
    from pathlib import Path

    from rich.console import Console

    from claude_textual.sections.agents.model import Agent
    from claude_textual.sections.agents.section import AgentsSection
    from claude_textual.shared.section import Scope

    agent = Agent(
        name="example",
        scope=Scope.GLOBAL,
        source_path=Path("/tmp/agents/example.md"),
        description="example agent description",
        frontmatter={},
        body="# Example\nbody text",
    )
    rendered = AgentsSection().render_detail(agent)
    console = Console(record=True, width=120)
    console.print(rendered)
    text = console.export_text()
    assert "example agent description" in text
    assert "/tmp/agents/example.md" in text
    assert "body text" in text
