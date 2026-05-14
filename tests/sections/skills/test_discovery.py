from __future__ import annotations

from pathlib import Path

from claude_textual.sections.skills.discovery import load_skills
from claude_textual.sections.skills.model import Skill
from claude_textual.shared.section import ErrorItem, Scope


def _write_skill(folder: Path, name: str, description: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n---\n# {name}\n\nBody text\n"
    )


def test_load_skills_finds_global_and_local(fake_world: Path):
    home = fake_world / "home"
    proj = fake_world / "proj"
    _write_skill(home / ".claude/skills/graphify", "graphify", "global desc")
    _write_skill(proj / ".claude/skills/my-skill", "my-skill", "local desc")

    items = list(
        load_skills(
            user_claude=home / ".claude",
            project_claude=proj / ".claude",
            installed_plugins_index=None,
        )
    )

    by_name = {i.name: i for i in items if isinstance(i, Skill)}
    assert by_name["graphify"].scope is Scope.GLOBAL
    assert by_name["my-skill"].scope is Scope.LOCAL
    assert by_name["graphify"].description == "global desc"


def test_load_skills_finds_plugin_skills(fake_world: Path):
    home = fake_world / "home"
    plug = home / ".claude/plugins/cache/m/sp/1.0.0"
    _write_skill(plug / "skills/brainstorming", "brainstorming", "plugin desc")

    index = home / ".claude/plugins/installed_plugins.json"
    index.write_text('{"version": 2, "plugins": {"sp@m": [{"installPath": "' + str(plug) + '"}]}}')

    items = list(
        load_skills(
            user_claude=home / ".claude",
            project_claude=None,
            installed_plugins_index=index,
        )
    )

    skills = [i for i in items if isinstance(i, Skill)]
    assert any(s.name == "brainstorming" and s.scope is Scope.PLUGIN for s in skills)


def test_load_skills_returns_error_item_for_malformed_yaml(fake_world: Path):
    home = fake_world / "home"
    broken = home / ".claude/skills/broken"
    broken.mkdir(parents=True)
    (broken / "SKILL.md").write_text("---\nkey: : :\n---\nbody\n")

    items = list(
        load_skills(
            user_claude=home / ".claude",
            project_claude=None,
            installed_plugins_index=None,
        )
    )

    errors = [i for i in items if isinstance(i, ErrorItem)]
    assert len(errors) == 1
    assert errors[0].source_path == broken / "SKILL.md"


def test_load_skills_tolerates_missing_directories(tmp_path: Path):
    items = list(
        load_skills(
            user_claude=tmp_path / "nope",
            project_claude=tmp_path / "also-nope",
            installed_plugins_index=tmp_path / "missing.json",
        )
    )
    assert items == []


def test_load_skills_tolerates_non_dict_plugin_index(fake_world: Path):
    home = fake_world / "home"
    index = home / ".claude/plugins/installed_plugins.json"
    index.write_text("[1, 2, 3]")  # valid JSON but not a dict
    items = list(
        load_skills(
            user_claude=None,
            project_claude=None,
            installed_plugins_index=index,
        )
    )
    assert items == []


def test_load_skills_falls_back_to_dir_name_when_frontmatter_lacks_name(fake_world: Path):
    home = fake_world / "home"
    skill_dir = home / ".claude/skills/nameless"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text("---\ndescription: d\n---\nbody\n")
    items = list(
        load_skills(
            user_claude=home / ".claude",
            project_claude=None,
            installed_plugins_index=None,
        )
    )
    from claude_textual.sections.skills.model import Skill

    skills = [i for i in items if isinstance(i, Skill)]
    assert any(s.name == "nameless" for s in skills)
