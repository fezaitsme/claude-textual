from __future__ import annotations

from claude_textual.sections.agents import SECTION


def test_section_identity():
    assert SECTION.name == "Agents(2)"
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
        frontmatter={"description": "example agent description"},
        body="# Example\nbody text",
    )
    rendered = AgentsSection().render_detail(agent)
    console = Console(record=True, width=120)
    console.print(rendered)
    text = console.export_text()
    assert "example agent description" in text
    assert "/tmp/agents/example.md" in text
    assert "body text" in text


def test_format_fm_value_str_passes_through():
    from claude_textual.sections.agents.section import format_fm_value

    assert format_fm_value("opus") == "opus"


def test_format_fm_value_list_of_scalars_joins_with_comma():
    from claude_textual.sections.agents.section import format_fm_value

    assert format_fm_value(["Read", "Grep", "Glob"]) == "Read, Grep, Glob"


def test_format_fm_value_bool_int_float_none_use_str():
    from claude_textual.sections.agents.section import format_fm_value

    assert format_fm_value(True) == "True"
    assert format_fm_value(3) == "3"
    assert format_fm_value(1.5) == "1.5"
    assert format_fm_value(None) == "None"


def test_format_fm_value_nested_falls_back_to_str():
    from claude_textual.sections.agents.section import format_fm_value

    assert format_fm_value({"nested": 1}) == "{'nested': 1}"
    # list containing a non-scalar -> fallback (NOT comma-joined)
    assert format_fm_value([["a", "b"]]) == "[['a', 'b']]"


def test_agents_render_detail_shows_all_frontmatter_keys():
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
        frontmatter={
            "description": "example agent description",
            "model": "opus",
            "tools": ["Read", "Grep", "Glob"],
            "color": "blue",
        },
        body="# Example\nbody text",
    )
    rendered = AgentsSection().render_detail(agent)
    console = Console(record=True, width=120)
    console.print(rendered)
    text = console.export_text()
    assert "example agent description" in text
    assert "model" in text and "opus" in text
    # list should be comma-joined, NOT Python list repr
    assert "Read, Grep, Glob" in text
    assert "['Read'" not in text
    assert "color" in text and "blue" in text
    # scope/path still appear after frontmatter
    assert "GLOBAL" in text
    assert "/tmp/agents/example.md" in text


def test_agents_render_detail_empty_frontmatter():
    from pathlib import Path

    from rich.console import Console

    from claude_textual.sections.agents.model import Agent
    from claude_textual.sections.agents.section import AgentsSection
    from claude_textual.shared.section import Scope

    agent = Agent(
        name="example",
        scope=Scope.GLOBAL,
        source_path=Path("/tmp/agents/example.md"),
        description=None,
        frontmatter={},
        body="body text",
    )
    rendered = AgentsSection().render_detail(agent)
    console = Console(record=True, width=120)
    console.print(rendered)
    text = console.export_text()
    # Still renders without crashing; scope + path are present.
    assert "GLOBAL" in text
    assert "/tmp/agents/example.md" in text
    assert "body text" in text


def test_agents_render_detail_frontmatter_scope_key_wins():
    from pathlib import Path

    from rich.console import Console

    from claude_textual.sections.agents.model import Agent
    from claude_textual.sections.agents.section import AgentsSection
    from claude_textual.shared.section import Scope

    agent = Agent(
        name="example",
        scope=Scope.GLOBAL,
        source_path=Path("/tmp/agents/example.md"),
        description=None,
        frontmatter={"scope": "from-yaml"},
        body="body text",
    )
    rendered = AgentsSection().render_detail(agent)
    console = Console(record=True, width=120)
    console.print(rendered)
    text = console.export_text()
    # The frontmatter value wins; the derived enum name must NOT appear.
    assert "from-yaml" in text
    assert "GLOBAL" not in text
    # Exactly one row labelled "scope:"
    assert text.count("scope:") == 1
