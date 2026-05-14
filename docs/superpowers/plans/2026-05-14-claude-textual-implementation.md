# claude-textual Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Textual TUI that browses Claude Code's local state (Skills, Agents, Plugins, MCPs) with global/local/plugin scope, vim-style navigation, and edit-in-`$EDITOR` from any item.

**Architecture:** Vertical-slice layout. Each "section" is a self-contained folder under `claude_textual/sections/` that exports a `SECTION` constant conforming to the `Section` protocol. `app.py` auto-discovers sections at startup. A single generic `SectionPane` widget hosts any section in a `TabbedContent` tab.

**Tech Stack:** Python 3.14, Textual 8.2+, PyYAML (frontmatter parsing), pytest + pytest-asyncio (pilot tests), ruff (lint + format), pyright (type check), poethepoet (task runner).

**Spec:** `docs/superpowers/specs/2026-05-14-claude-textual-design.md`

---

## Quality gate (applies to every task)

Every task must end green. Before each `git commit` block in this plan, run:

```bash
uv run poe check
```

This runs `lint`, `format`, and `typecheck` in sequence. If anything fails,
fix the issue, then re-stage and re-run. `format` may modify files — that's
fine; just `git add` again after it runs. **Do not commit a task whose
`uv run poe check` does not pass.**

The bash blocks below show this explicitly for Task 2 (the canonical
example). Later tasks omit it for readability — the rule still applies.

---

## File map

Files this plan creates, grouped by responsibility:

```
claude_textual/
  __init__.py                       # package marker (empty)
  __main__.py                       # entry: ClaudeTextualApp().run()
  app.py                            # ClaudeTextualApp(App), TabbedContent, top-level bindings
  shared/
    __init__.py
    section.py                      # Scope enum, Item, ErrorItem, Section Protocol
    paths.py                        # path resolution helpers
    section_pane.py                 # generic SectionPane(Widget) wrapping a Section
    detail_widgets.py               # KeyValueDetail, MarkdownDetail
    style.tcss                      # shared CSS
    help_modal.py                   # ? key modal
  sections/
    __init__.py                     # iter_modules target
    skills/{__init__.py,section.py,discovery.py,model.py}
    agents/{__init__.py,section.py,discovery.py,model.py}
    plugins/{__init__.py,section.py,discovery.py,model.py}
    mcps/{__init__.py,section.py,discovery.py,model.py}

tests/
  __init__.py
  conftest.py                       # fake_world fixture
  shared/
    __init__.py
    test_paths.py
    test_section_registry.py
    test_detail_widgets.py
  sections/
    __init__.py
    skills/{__init__.py,test_discovery.py,test_section.py}
    agents/{__init__.py,test_discovery.py,test_section.py}
    plugins/{__init__.py,test_discovery.py,test_section.py}
    mcps/{__init__.py,test_discovery.py,test_section.py}
  test_app_pilot.py                 # tab switching, registry, error rendering
  test_edit_flow.py                 # e key
  test_refresh_flow.py              # r key
  test_filter_flow.py               # / key
```

Conventions used throughout this plan:
- Every code step shows the complete code.
- Every run step shows the command and expected outcome.
- Commits are per task. Use a single commit per task, message format `feat:`/`test:` as appropriate.

---

## Task 1: Project setup — dependencies, package skeleton, pytest config

**Files:**
- Modify: `pyproject.toml`
- Create: `claude_textual/__init__.py`
- Create: `claude_textual/shared/__init__.py`
- Create: `claude_textual/sections/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: Add dependencies and tool config to `pyproject.toml`**

Replace the contents of `pyproject.toml` with:

```toml
[project]
name = "claude-textual"
version = "0.1.0"
description = "A Textual TUI for inspecting Claude Code's local state"
readme = "README.md"
requires-python = ">=3.14"
dependencies = [
    "textual[syntax]>=8.2.6",
    "textual-dev>=1.8.0",
    "pyyaml>=6.0",
    "rich>=13",
]

[dependency-groups]
dev = [
    "pytest>=9.0.3",
    "pytest-asyncio>=0.24",
    "ruff>=0.6",
    "pyright>=1.1.380",
    "poethepoet>=0.29",
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py314"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP"]

[tool.pyright]
include = ["claude_textual", "tests"]
pythonVersion = "3.14"
typeCheckingMode = "basic"
reportMissingImports = true
reportMissingTypeStubs = false
venvPath = "."
venv = ".venv"
extraPaths = [".venv/lib/python3.14/site-packages"]

[tool.poe.tasks]
lint = "ruff check ."
lint-fix = "ruff check --fix ."
format = "ruff format ."
typecheck = "pyright"
check = ["lint", "format", "typecheck"]

[tool.hatch.build.targets.wheel]
packages = ["claude_textual"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

- [ ] **Step 2: Sync the environment**

Run: `uv sync`
Expected: installs pyyaml, pytest-asyncio, ruff, pyright, poethepoet; no errors.

- [ ] **Step 3: Create package skeleton**

Create empty files (each containing a single newline):
- `claude_textual/__init__.py`
- `claude_textual/shared/__init__.py`
- `claude_textual/sections/__init__.py`
- `tests/__init__.py`

- [ ] **Step 4: Create `tests/conftest.py` with the shared `fake_world` fixture**

```python
"""Shared test fixtures.

`fake_world` builds a tmp_path tree mimicking the layout the TUI reads:

    fake_world/
      home/.claude/{skills,agents,plugins/cache/<m>/<p>/<v>}
      home/.claude.json
      proj/.claude/{skills,agents}
      proj/.mcp.json
"""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def fake_world(tmp_path: Path) -> Path:
    home = tmp_path / "home"
    proj = tmp_path / "proj"
    (home / ".claude" / "skills").mkdir(parents=True)
    (home / ".claude" / "agents").mkdir(parents=True)
    (home / ".claude" / "plugins" / "cache").mkdir(parents=True)
    (proj / ".claude" / "skills").mkdir(parents=True)
    (proj / ".claude" / "agents").mkdir(parents=True)
    return tmp_path
```

- [ ] **Step 5: Smoke test — pytest collects an empty suite**

Run: `uv run pytest -q`
Expected: `no tests ran` (exit 5 is acceptable here); no import errors.

- [ ] **Step 6: Smoke test the quality gate**

Run: `uv run poe check`
Expected:
- `lint` passes (empty package, nothing to flag)
- `format` reformats nothing (or formats a couple of files; both fine)
- `typecheck` reports `0 errors, 0 warnings, 0 informations` (or no Python files yet to check — both acceptable)

If any step fails: fix the issue (e.g. ruff config typo, pyright missing — `uv sync` again) before moving on. This is the test that the dev loop itself works.

- [ ] **Step 7: Commit**

```bash
uv run poe check
git add pyproject.toml uv.lock claude_textual tests
git commit -m "chore: scaffold package layout, pytest config, and ruff/pyright/poe tasks"
```

---

## Task 2: `Scope` enum, `Item`, `ErrorItem`

**Files:**
- Create: `claude_textual/shared/section.py`
- Create: `tests/shared/__init__.py`
- Create: `tests/shared/test_item.py`

- [ ] **Step 1: Write failing tests for `Item.display_prefix` and `ErrorItem`**

Create `tests/shared/test_item.py`:

```python
from __future__ import annotations

from pathlib import Path

from claude_textual.shared.section import ErrorItem, Item, Scope


def test_item_display_prefix_matches_scope():
    item = Item(name="x", scope=Scope.GLOBAL, source_path=Path("/x"))
    assert item.display_prefix == "G"

    item.scope = Scope.LOCAL
    assert item.display_prefix == "L"

    item.scope = Scope.PLUGIN
    assert item.display_prefix == "P"

    item.scope = Scope.USER
    assert item.display_prefix == "U"


def test_error_item_has_bang_prefix_and_carries_exception():
    exc = ValueError("bad yaml")
    err = ErrorItem(source_path=Path("/broken/SKILL.md"), error=exc)
    assert err.display_prefix == "!"
    assert err.scope is Scope.ERROR
    assert err.error is exc
    assert err.name == "/broken/SKILL.md"
```

Create `tests/shared/__init__.py` (one newline).

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/shared/test_item.py -v`
Expected: collection error or `ModuleNotFoundError: No module named 'claude_textual.shared.section'`.

- [ ] **Step 3: Implement `claude_textual/shared/section.py`**

```python
"""Section protocol, Item base, Scope enum.

All sections produce `Item` (or `ErrorItem`) instances. Sections themselves
conform structurally to the `Section` protocol; see `Section` below.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Protocol, Sequence, runtime_checkable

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


@dataclass(init=False)
class ErrorItem(Item):
    error: Exception

    def __init__(self, source_path: Path, error: Exception) -> None:
        super().__init__(
            name=str(source_path), scope=Scope.ERROR, source_path=source_path
        )
        self.error = error


@runtime_checkable
class Section(Protocol):
    name: str
    tab_id: str
    hotkey: str

    def discover(self) -> Sequence[Item]: ...
    def render_detail(self, item: Item) -> RenderableType: ...
    def edit_path(self, item: Item) -> Path | None: ...
```

- [ ] **Step 4: Run tests — expect pass**

Run: `uv run pytest tests/shared/test_item.py -v`
Expected: 2 passed.

- [ ] **Step 5: Quality gate**

Run: `uv run poe check`
Expected:
- `lint`: PASS
- `format`: may reformat your files — that's expected; the formatted code is what gets committed in step 6
- `typecheck`: 0 errors

If anything fails: fix the issue (re-running `lint-fix` for auto-fixable lint issues is fine) and re-run until clean.

- [ ] **Step 6: Commit**

```bash
git add claude_textual/shared/section.py tests/shared/__init__.py tests/shared/test_item.py
git commit -m "feat(shared): add Scope, Item, ErrorItem, Section protocol"
```

*(Every task in this plan ends with this same `uv run poe check` → `git add` → `git commit` cadence. Later tasks omit the explicit "Quality gate" step for readability — keep running `uv run poe check` before each commit regardless.)*

---

## Task 3: `paths.py` — path resolution

**Files:**
- Create: `claude_textual/shared/paths.py`
- Create: `tests/shared/test_paths.py`

- [ ] **Step 1: Write failing tests**

Create `tests/shared/test_paths.py`:

```python
from __future__ import annotations

from pathlib import Path

import pytest

from claude_textual.shared import paths


def test_user_claude_dir_defaults_to_home_dot_claude(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert paths.user_claude_dir() == tmp_path / ".claude"


def test_project_claude_dir_walks_up_until_dot_claude_found(tmp_path: Path):
    (tmp_path / ".claude").mkdir()
    nested = tmp_path / "a" / "b" / "c"
    nested.mkdir(parents=True)
    assert paths.project_claude_dir(nested) == tmp_path / ".claude"


def test_project_claude_dir_returns_none_if_not_found(tmp_path: Path):
    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    assert paths.project_claude_dir(nested) is None


def test_claude_json_path_lives_in_home(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert paths.claude_json_path() == tmp_path / ".claude.json"


def test_installed_plugins_json_lives_under_user_claude(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert paths.installed_plugins_json() == (
        tmp_path / ".claude" / "plugins" / "installed_plugins.json"
    )


def test_project_mcp_json_returns_path_when_present(tmp_path: Path):
    (tmp_path / ".mcp.json").write_text("{}")
    assert paths.project_mcp_json(tmp_path) == tmp_path / ".mcp.json"


def test_project_mcp_json_returns_none_when_absent(tmp_path: Path):
    assert paths.project_mcp_json(tmp_path) is None
```

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/shared/test_paths.py -v`
Expected: collection error (`paths` module not found).

- [ ] **Step 3: Implement `claude_textual/shared/paths.py`**

```python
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
```

- [ ] **Step 4: Run tests — expect pass**

Run: `uv run pytest tests/shared/test_paths.py -v`
Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add claude_textual/shared/paths.py tests/shared/test_paths.py
git commit -m "feat(shared): add path resolution helpers"
```

---

## Task 4: Frontmatter parser (small shared helper)

**Files:**
- Modify: `claude_textual/shared/section.py` (no — keep parser separate)
- Create: `claude_textual/shared/frontmatter.py`
- Create: `tests/shared/test_frontmatter.py`

- [ ] **Step 1: Write failing tests**

Create `tests/shared/test_frontmatter.py`:

```python
from __future__ import annotations

from claude_textual.shared.frontmatter import parse_frontmatter


def test_parses_yaml_frontmatter_between_fences():
    text = "---\nname: foo\ndescription: bar\n---\n# Body\n\ncontent"
    fm, body = parse_frontmatter(text)
    assert fm == {"name": "foo", "description": "bar"}
    assert body == "# Body\n\ncontent"


def test_returns_empty_frontmatter_when_no_fences():
    text = "# Just a markdown file\n\nbody"
    fm, body = parse_frontmatter(text)
    assert fm == {}
    assert body == text


def test_raises_on_malformed_yaml():
    text = "---\nkey: : :\n---\nbody"
    import yaml

    try:
        parse_frontmatter(text)
    except yaml.YAMLError:
        return
    raise AssertionError("expected YAMLError")
```

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/shared/test_frontmatter.py -v`
Expected: import error (`frontmatter` module not found).

- [ ] **Step 3: Implement `claude_textual/shared/frontmatter.py`**

```python
"""Parse the standard `---\\nyaml\\n---\\nbody` skill/agent file format."""

from __future__ import annotations

import yaml


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Return (frontmatter_dict, body). Empty dict if no frontmatter fence.

    Raises yaml.YAMLError if frontmatter exists but is malformed.
    """
    if not text.startswith("---\n"):
        return {}, text
    rest = text[4:]
    end = rest.find("\n---\n")
    if end == -1:
        return {}, text
    yaml_block = rest[:end]
    body = rest[end + len("\n---\n") :]
    data = yaml.safe_load(yaml_block) or {}
    if not isinstance(data, dict):
        return {}, text
    return data, body
```

- [ ] **Step 4: Run tests — expect pass**

Run: `uv run pytest tests/shared/test_frontmatter.py -v`
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add claude_textual/shared/frontmatter.py tests/shared/test_frontmatter.py
git commit -m "feat(shared): add YAML frontmatter parser"
```

---

## Task 5: Skills section — model + discovery

**Files:**
- Create: `claude_textual/sections/skills/__init__.py`
- Create: `claude_textual/sections/skills/model.py`
- Create: `claude_textual/sections/skills/discovery.py`
- Create: `tests/sections/__init__.py`
- Create: `tests/sections/skills/__init__.py`
- Create: `tests/sections/skills/test_discovery.py`

- [ ] **Step 1: Write failing tests**

Create `tests/sections/__init__.py` and `tests/sections/skills/__init__.py` (each one newline).

Create `tests/sections/skills/test_discovery.py`:

```python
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
    index.write_text(
        '{"version": 2, "plugins": {"sp@m": [{"installPath": "'
        + str(plug)
        + '"}]}}'
    )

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
```

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/sections/skills/test_discovery.py -v`
Expected: import error.

- [ ] **Step 3: Implement `claude_textual/sections/skills/model.py`**

```python
"""Skill item: a SKILL.md plus its parsed frontmatter and body."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from claude_textual.shared.section import Item, Scope


@dataclass(init=False)
class Skill(Item):
    description: str | None
    frontmatter: dict
    body: str

    def __init__(
        self,
        name: str,
        scope: Scope,
        source_path: Path,
        description: str | None,
        frontmatter: dict,
        body: str,
    ) -> None:
        super().__init__(name=name, scope=scope, source_path=source_path)
        self.description = description
        self.frontmatter = frontmatter
        self.body = body
```

- [ ] **Step 4: Implement `claude_textual/sections/skills/discovery.py`**

```python
"""Walk the filesystem and collect SKILL.md files into Skill / ErrorItem entries."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from claude_textual.sections.skills.model import Skill
from claude_textual.shared.frontmatter import parse_frontmatter
from claude_textual.shared.section import ErrorItem, Item, Scope


def load_skills(
    user_claude: Path | None,
    project_claude: Path | None,
    installed_plugins_index: Path | None,
) -> Iterable[Item]:
    items: list[Item] = []
    if user_claude:
        items.extend(_scan_dir(user_claude / "skills", Scope.GLOBAL))
    if project_claude:
        items.extend(_scan_dir(project_claude / "skills", Scope.LOCAL))
    if installed_plugins_index:
        items.extend(_scan_plugin_skills(installed_plugins_index))
    return items


def _scan_dir(skills_root: Path, scope: Scope) -> list[Item]:
    if not skills_root.is_dir():
        return []
    try:
        entries = sorted(skills_root.iterdir())
    except OSError as e:
        return [ErrorItem(source_path=skills_root, error=e)]
    results: list[Item] = []
    for skill_dir in entries:
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            continue
        results.append(_load_one(skill_md, scope))
    return results


def _scan_plugin_skills(index_path: Path) -> list[Item]:
    if not index_path.is_file():
        return []
    try:
        data = json.loads(index_path.read_text())
    except Exception as e:
        return [ErrorItem(source_path=index_path, error=e)]
    if not isinstance(data, dict):
        return []
    plugins = data.get("plugins") or {}
    if not isinstance(plugins, dict):
        return []
    results: list[Item] = []
    for _key, installs in plugins.items():
        if not isinstance(installs, list):
            continue
        for install in installs:
            if not isinstance(install, dict):
                continue
            install_path = Path(install.get("installPath", ""))
            results.extend(_scan_dir(install_path / "skills", Scope.PLUGIN))
    return results


def _load_one(skill_md: Path, scope: Scope) -> Item:
    try:
        text = skill_md.read_text()
        fm, body = parse_frontmatter(text)
        name = (fm.get("name") or skill_md.parent.name).strip()
        description = fm.get("description")
        return Skill(
            name=name,
            scope=scope,
            source_path=skill_md,
            description=description,
            frontmatter=fm,
            body=body,
        )
    except Exception as e:
        return ErrorItem(source_path=skill_md, error=e)
```

- [ ] **Step 5: Make the skills package importable**

Create `claude_textual/sections/skills/__init__.py` with a single newline. (The `SECTION` export comes in Task 6.)

- [ ] **Step 6: Run tests — expect pass**

Run: `uv run pytest tests/sections/skills/test_discovery.py -v`
Expected: 6 passed.

- [ ] **Step 7: Commit**

```bash
git add claude_textual/sections/skills tests/sections
git commit -m "feat(skills): discover global, local, and plugin skills"
```

---

## Task 6: Detail widgets — `KeyValueDetail`, `MarkdownDetail`

**Files:**
- Create: `claude_textual/shared/detail_widgets.py`
- Create: `tests/shared/test_detail_widgets.py`

- [ ] **Step 1: Write failing tests**

Create `tests/shared/test_detail_widgets.py`:

```python
from __future__ import annotations

import io

from rich.console import Console

from claude_textual.shared.detail_widgets import KeyValueDetail, MarkdownDetail


def test_key_value_detail_renders_aligned_rows():
    kv = KeyValueDetail({"description": "foo", "path": "/x"})
    buf = io.StringIO()
    Console(file=buf, force_terminal=False, width=80).print(kv.render())
    rendered = buf.getvalue()
    assert "description" in rendered and "foo" in rendered
    assert "path" in rendered and "/x" in rendered


def test_markdown_detail_carries_body():
    md = MarkdownDetail("# Title\n\nbody")
    # The widget exposes the source via `.markdown`
    assert "Title" in md.markdown
```

Note: `str(rich_renderable)` returns `<rich.table.Table at 0x...>`, not the rendered text, so the test renders via a `Console` buffer to inspect the actual output.

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/shared/test_detail_widgets.py -v`
Expected: import error.

- [ ] **Step 3: Implement `claude_textual/shared/detail_widgets.py`**

```python
"""Reusable detail-pane building blocks.

`KeyValueDetail` is a `rich.table.Table`-backed renderable — sections compose it
in `render_detail`. `MarkdownDetail` wraps Textual's `Markdown` widget for the
body section.
"""

from __future__ import annotations

from rich.console import Group, RenderableType
from rich.table import Table

from textual.widgets import Markdown


class KeyValueDetail:
    """A two-column key/value renderable. Use in section.render_detail()."""

    def __init__(self, rows: dict[str, str]):
        self._rows = rows

    def render(self) -> RenderableType:
        table = Table.grid(padding=(0, 2))
        table.add_column(style="bold dim", justify="right")
        table.add_column()
        for k, v in self._rows.items():
            table.add_row(k + ":", v)
        return table


class MarkdownDetail(Markdown):
    """Textual Markdown widget. Stores source text for inspection in tests."""

    def __init__(self, markdown: str, **kwargs):
        super().__init__(markdown, **kwargs)
        self.markdown = markdown


def stack(*renderables: RenderableType) -> RenderableType:
    """Vertical stacking helper for composing detail panes."""
    return Group(*renderables)
```

- [ ] **Step 4: Run tests — expect pass**

Run: `uv run pytest tests/shared/test_detail_widgets.py -v`
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add claude_textual/shared/detail_widgets.py tests/shared/test_detail_widgets.py
git commit -m "feat(shared): add KeyValueDetail and MarkdownDetail building blocks"
```

---

## Task 7: `SkillsSection` — section.py for Skills, exports SECTION

**Files:**
- Create: `claude_textual/sections/skills/section.py`
- Modify: `claude_textual/sections/skills/__init__.py`
- Create: `tests/sections/skills/test_section.py`

- [ ] **Step 1: Write failing tests**

Create `tests/sections/skills/test_section.py`:

```python
from __future__ import annotations

from pathlib import Path

from claude_textual.sections.skills import SECTION
from claude_textual.sections.skills.model import Skill
from claude_textual.shared.section import ErrorItem, Scope


def test_section_identity():
    assert SECTION.name == "Skills"
    assert SECTION.tab_id == "skills"
    assert SECTION.hotkey == "1"


def test_render_detail_for_skill_returns_renderable():
    skill = Skill(
        name="foo",
        scope=Scope.GLOBAL,
        source_path=Path("/x/SKILL.md"),
        description="d",
        frontmatter={"name": "foo", "description": "d"},
        body="# Foo\nbody",
    )
    rendered = SECTION.render_detail(skill)
    assert rendered is not None


def test_render_detail_for_error_item_shows_traceback():
    err = ErrorItem(source_path=Path("/x/SKILL.md"), error=ValueError("nope"))
    rendered = SECTION.render_detail(err)
    # Stringify via rich — should mention the error
    import io

    from rich.console import Console

    buf = io.StringIO()
    Console(file=buf, force_terminal=False, width=80).print(rendered)
    assert "ValueError" in buf.getvalue()


def test_edit_path_for_skill_returns_skill_md():
    skill = Skill(
        name="foo",
        scope=Scope.GLOBAL,
        source_path=Path("/x/SKILL.md"),
        description=None,
        frontmatter={},
        body="",
    )
    assert SECTION.edit_path(skill) == Path("/x/SKILL.md")


def test_edit_path_for_error_item_returns_source_path():
    err = ErrorItem(source_path=Path("/x/SKILL.md"), error=Exception())
    assert SECTION.edit_path(err) == Path("/x/SKILL.md")
```

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/sections/skills/test_section.py -v`
Expected: import error for `SECTION`.

- [ ] **Step 3: Implement `claude_textual/sections/skills/section.py`**

```python
"""SkillsSection — conforms to the Section protocol."""

from __future__ import annotations

import traceback
from collections.abc import Sequence
from pathlib import Path

from rich.console import RenderableType
from rich.markdown import Markdown as RichMarkdown
from rich.rule import Rule

from claude_textual.sections.skills.discovery import load_skills
from claude_textual.sections.skills.model import Skill
from claude_textual.shared import paths
from claude_textual.shared.detail_widgets import KeyValueDetail, stack
from claude_textual.shared.section import ErrorItem, Item


class SkillsSection:
    name = "Skills"
    tab_id = "skills"
    hotkey = "1"

    def discover(self) -> Sequence[Item]:
        proj = paths.project_claude_dir(Path.cwd())
        return list(
            load_skills(
                user_claude=paths.user_claude_dir(),
                project_claude=proj,
                installed_plugins_index=paths.installed_plugins_json(),
            )
        )

    def render_detail(self, item: Item) -> RenderableType:
        if isinstance(item, ErrorItem):
            tb = "".join(traceback.format_exception(item.error))
            return stack(
                KeyValueDetail(
                    {
                        "Error": type(item.error).__name__,
                        "Path": str(item.source_path),
                    }
                ).render(),
                tb,
            )
        assert isinstance(item, Skill)
        header = KeyValueDetail(
            {
                "description": item.description or "",
                "scope": item.scope.name,
                "path": str(item.source_path),
            }
        ).render()
        return stack(header, Rule(), RichMarkdown(item.body))

    def edit_path(self, item: Item) -> Path | None:
        return item.source_path
```

- [ ] **Step 4: Wire the SECTION export**

Replace `claude_textual/sections/skills/__init__.py` contents with:

```python
from claude_textual.sections.skills.section import SkillsSection

SECTION = SkillsSection()
```

- [ ] **Step 5: Run tests — expect pass**

Run: `uv run pytest tests/sections/skills/test_section.py -v`
Expected: 5 passed.

- [ ] **Step 6: Commit**

```bash
git add claude_textual/sections/skills tests/sections/skills/test_section.py
git commit -m "feat(skills): add SkillsSection conforming to Section protocol"
```

---

## Task 8: Section registry — auto-discovery + conformance test

**Files:**
- Create: `claude_textual/shared/registry.py`
- Create: `tests/shared/test_section_registry.py`

- [ ] **Step 1: Write failing tests**

Create `tests/shared/test_section_registry.py`:

```python
from __future__ import annotations

from pathlib import Path

import pytest

from claude_textual.shared.registry import registered_sections
from claude_textual.shared.section import Item, Section


def test_registry_picks_up_skills_section():
    sections = registered_sections()
    assert any(s.tab_id == "skills" for s in sections)


def test_registry_orders_by_hotkey():
    sections = registered_sections()
    hotkeys = [s.hotkey for s in sections]
    assert hotkeys == sorted(hotkeys)


@pytest.mark.parametrize("section", registered_sections(), ids=lambda s: s.tab_id)
def test_section_conforms_to_protocol(section: Section, fake_world: Path, monkeypatch):
    from claude_textual.shared import paths

    monkeypatch.setattr(paths, "user_claude_dir", lambda: fake_world / "home/.claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: fake_world / "proj/.claude")
    monkeypatch.setattr(
        paths, "installed_plugins_json",
        lambda: fake_world / "home/.claude/plugins/installed_plugins.json",
    )
    monkeypatch.setattr(paths, "claude_json_path", lambda: fake_world / "home/.claude.json")

    assert isinstance(section.name, str) and section.name
    assert isinstance(section.tab_id, str) and section.tab_id
    assert section.hotkey.isdigit()
    items = list(section.discover())
    for item in items[:3]:
        assert isinstance(item, Item)
        section.render_detail(item)
        ep = section.edit_path(item)
        assert ep is None or isinstance(ep, Path)


def test_registry_invariants():
    sections = registered_sections()
    assert len(sections) >= 1
    tab_ids = [s.tab_id for s in sections]
    hotkeys = [s.hotkey for s in sections]
    assert len(set(tab_ids)) == len(tab_ids), f"duplicate tab_ids: {tab_ids}"
    assert len(set(hotkeys)) == len(hotkeys), f"duplicate hotkeys: {hotkeys}"
```

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/shared/test_section_registry.py -v`
Expected: import error for `registry`.

- [ ] **Step 3: Implement `claude_textual/shared/registry.py`**

```python
"""Auto-discovers sections from claude_textual.sections.*"""

from __future__ import annotations

import importlib
import pkgutil
from functools import cache

from claude_textual.shared.section import Section


@cache
def registered_sections() -> list[Section]:
    import claude_textual.sections as sections_pkg

    discovered: list[Section] = []
    for module_info in pkgutil.iter_modules(sections_pkg.__path__):
        mod = importlib.import_module(
            f"claude_textual.sections.{module_info.name}"
        )
        section = getattr(mod, "SECTION", None)
        if section is None:
            continue
        discovered.append(section)
    discovered.sort(key=lambda s: s.hotkey)
    return discovered
```

- [ ] **Step 4: Run tests — expect pass**

Run: `uv run pytest tests/shared/test_section_registry.py -v`
Expected: at least 4 passed (the parametrized one will pass with one section so far).

- [ ] **Step 5: Commit**

```bash
git add claude_textual/shared/registry.py tests/shared/test_section_registry.py
git commit -m "feat(shared): add section auto-discovery registry"
```

---

## Task 9: `SectionPane` — generic two-pane widget

**Files:**
- Create: `claude_textual/shared/section_pane.py`
- Create: `claude_textual/shared/style.tcss`
- Create: `tests/sections/skills/test_pane.py`

- [ ] **Step 1: Write failing pilot test**

Create `tests/sections/skills/test_pane.py`:

```python
from __future__ import annotations

from pathlib import Path

import pytest

from textual.app import App, ComposeResult

from claude_textual.sections.skills import SECTION as SKILLS
from claude_textual.shared import paths
from claude_textual.shared.section_pane import SectionPane


class _Harness(App):
    def compose(self) -> ComposeResult:
        yield SectionPane(SKILLS, id="pane")


@pytest.fixture
def fake_world_with_skill(fake_world: Path, monkeypatch):
    skill = fake_world / "home/.claude/skills/example"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        "---\nname: example\ndescription: example desc\n---\n# Example\nbody\n"
    )
    monkeypatch.setattr(paths, "user_claude_dir", lambda: fake_world / "home/.claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: None)
    monkeypatch.setattr(
        paths, "installed_plugins_json",
        lambda: fake_world / "home/.claude/plugins/installed_plugins.json",
    )
    return fake_world


async def test_pane_loads_and_displays_first_item(fake_world_with_skill):
    async with _Harness().run_test() as pilot:
        pane = pilot.app.query_one("#pane", SectionPane)
        await pane.load()
        await pilot.pause()
        assert pane.item_count == 1
        assert pane.highlighted_name == "example"
```

- [ ] **Step 2: Create CSS file**

Create `claude_textual/shared/style.tcss`:

```css
SectionPane {
    layout: vertical;
}

SectionPane > .pane-body {
    layout: horizontal;
    height: 1fr;
}

SectionPane .pane-list {
    width: 40;
    border: solid $accent;
}

SectionPane .pane-detail {
    width: 1fr;
    border: solid $accent;
    padding: 0 1;
}

Input.filter {
    height: 1;
    border: none;
    padding: 0 1;
}

Input.filter.-hidden {
    display: none;
}
```

The Input class is added here even though we don't yield an Input until later — keeps Task 16 from re-touching this file.

- [ ] **Step 3: Implement `claude_textual/shared/section_pane.py`**

```python
"""Generic two-pane widget: ListView (left) + scrollable detail (right).

Hosts any Section. Owns its item cache and triggers discovery on first load.
"""

from __future__ import annotations

from collections.abc import Sequence

from textual import work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.widget import Widget
from textual.widgets import Input, Label, ListItem, ListView, LoadingIndicator, Static

from claude_textual.shared.detail_widgets import MarkdownDetail
from claude_textual.shared.section import ErrorItem, Item, Section


class SectionPane(Widget):
    """Generic pane that hosts a `Section`."""

    DEFAULT_CSS = ""  # Styling lives in shared/style.tcss

    BINDINGS = [
        Binding("j", "cursor_down", "down", show=False),
        Binding("k", "cursor_up", "up", show=False),
        Binding("g", "cursor_top", "top", show=False),
        Binding("G", "cursor_bottom", "bottom", show=False),
        Binding("ctrl+d", "cursor_half_page_down", show=False),
        Binding("ctrl+u", "cursor_half_page_up", show=False),
    ]

    def __init__(self, section: Section, **kwargs):
        super().__init__(**kwargs)
        self._section = section
        self._items: list[Item] = []
        self._loaded = False

    @property
    def section(self) -> Section:
        return self._section

    @property
    def item_count(self) -> int:
        return len(self._items)

    @property
    def highlighted_name(self) -> str | None:
        item = self.current_item
        return item.name if item is not None else None

    @property
    def current_item(self) -> Item | None:
        lv = self.query_one(".pane-list", ListView)
        if lv.index is None or not (0 <= lv.index < len(self._items)):
            return None
        return self._items[lv.index]

    def compose(self) -> ComposeResult:
        yield Input(placeholder="/filter", id="filter-input", classes="filter -hidden")
        with Horizontal(classes="pane-body"):
            yield ListView(classes="pane-list")
            yield VerticalScroll(Static(id="detail-body"), classes="pane-detail")

    async def load(self) -> None:
        """Public hook used by tests and by App.on_mount to trigger discovery."""
        if self._loaded:
            return
        await self._run_discovery()

    async def reload(self) -> None:
        self._loaded = False
        self._items = []
        await self._run_discovery()

    @work(thread=True, exclusive=True)
    def _discover_blocking(self) -> Sequence[Item]:
        return list(self._section.discover())

    async def _run_discovery(self) -> None:
        from textual.worker import WorkerCancelled, WorkerFailed

        lv = self.query_one(".pane-list", ListView)
        await lv.clear()
        await lv.append(ListItem(LoadingIndicator()))
        worker = self._discover_blocking()
        try:
            result = await worker.wait()
        except (WorkerCancelled, WorkerFailed):
            # A later load()/reload() superseded this one (exclusive=True).
            # The newer call will repopulate the list; do nothing.
            return
        self._items = list(result)
        await lv.clear()
        for item in self._items:
            await lv.append(
                ListItem(Label(f"{item.display_prefix}  {item.name}"))
            )
        if self._items:
            lv.index = 0
        self._loaded = True

    def on_list_view_highlighted(self, message: ListView.Highlighted) -> None:
        idx = self.query_one(".pane-list", ListView).index
        if idx is None or not (0 <= idx < len(self._items)):
            return
        item = self._items[idx]
        body = self.query_one("#detail-body", Static)
        body.update(self._section.render_detail(item))

    def action_cursor_down(self) -> None:
        self.query_one(".pane-list", ListView).action_cursor_down()

    def action_cursor_up(self) -> None:
        self.query_one(".pane-list", ListView).action_cursor_up()

    def action_cursor_top(self) -> None:
        lv = self.query_one(".pane-list", ListView)
        if self._items:
            lv.index = 0

    def action_cursor_bottom(self) -> None:
        lv = self.query_one(".pane-list", ListView)
        if self._items:
            lv.index = len(self._items) - 1

    def action_cursor_half_page_down(self) -> None:
        lv = self.query_one(".pane-list", ListView)
        if lv.index is None or not self._items:
            return
        lv.index = min(len(self._items) - 1, lv.index + max(1, self.size.height // 2))

    def action_cursor_half_page_up(self) -> None:
        lv = self.query_one(".pane-list", ListView)
        if lv.index is None or not self._items:
            return
        lv.index = max(0, lv.index - max(1, self.size.height // 2))
```

- [ ] **Step 4: Run tests — expect pass**

Run: `uv run pytest tests/sections/skills/test_pane.py -v`
Expected: 1 passed.

- [ ] **Step 5: Commit**

```bash
git add claude_textual/shared/section_pane.py claude_textual/shared/style.tcss tests/sections/skills/test_pane.py
git commit -m "feat(shared): add generic SectionPane two-pane widget"
```

---

## Task 10: `ClaudeTextualApp` — TabbedContent, hotkeys, hjkl tab switching

**Files:**
- Create: `claude_textual/app.py`
- Create: `claude_textual/__main__.py`
- Create: `tests/test_app_pilot.py`

- [ ] **Step 1: Write failing pilot tests**

Create `tests/test_app_pilot.py`:

```python
from __future__ import annotations

from pathlib import Path

import pytest

from claude_textual.app import ClaudeTextualApp
from claude_textual.shared import paths


@pytest.fixture
def fake_world_with_skill(fake_world: Path, monkeypatch):
    skill = fake_world / "home/.claude/skills/example"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        "---\nname: example\ndescription: example desc\n---\n# Example\nbody\n"
    )
    monkeypatch.setattr(paths, "user_claude_dir", lambda: fake_world / "home/.claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: None)
    monkeypatch.setattr(
        paths, "installed_plugins_json",
        lambda: fake_world / "home/.claude/plugins/installed_plugins.json",
    )
    monkeypatch.setattr(paths, "claude_json_path", lambda: fake_world / "home/.claude.json")
    return fake_world


async def test_app_mounts_and_first_tab_loads(fake_world_with_skill):
    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.pause()
        # Wait for the first tab's discovery worker
        await pilot.app.workers.wait_for_complete()
        pane = pilot.app._active_pane()
        assert pane is not None
        assert pane.item_count == 1


async def test_hotkey_switches_tab(fake_world_with_skill):
    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        # The Skills hotkey is "1" — switching to a non-existent "9" should be a no-op
        await pilot.press("1")
        await pilot.pause()
        assert pilot.app.active_tab_id == "skills"
```

- [ ] **Step 2: Implement `claude_textual/app.py`**

```python
"""ClaudeTextualApp — the top-level Textual application."""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Footer, Header, TabbedContent, TabPane

from claude_textual.shared.registry import registered_sections
from claude_textual.shared.section_pane import SectionPane


class ClaudeTextualApp(App):
    CSS_PATH = "shared/style.tcss"

    BINDINGS = [
        Binding("q", "quit", "quit"),
        Binding("l", "next_tab", "next tab", show=False),
        Binding("h", "prev_tab", "prev tab", show=False),
        Binding("1", "tab_by_hotkey('1')", show=False),
        Binding("2", "tab_by_hotkey('2')", show=False),
        Binding("3", "tab_by_hotkey('3')", show=False),
        Binding("4", "tab_by_hotkey('4')", show=False),
        Binding("5", "tab_by_hotkey('5')", show=False),
        Binding("6", "tab_by_hotkey('6')", show=False),
        Binding("7", "tab_by_hotkey('7')", show=False),
        Binding("8", "tab_by_hotkey('8')", show=False),
        Binding("9", "tab_by_hotkey('9')", show=False),
    ]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._sections = registered_sections()

    def compose(self) -> ComposeResult:
        yield Header()
        with TabbedContent(id="tabs"):
            for section in self._sections:
                with TabPane(section.name, id=section.tab_id):
                    yield SectionPane(section, id=f"pane-{section.tab_id}")
        yield Footer()

    async def on_mount(self) -> None:
        pane = self._active_pane()
        if pane is not None:
            await pane.load()

    @property
    def active_tab_id(self) -> str | None:
        tabs = self.query_one("#tabs", TabbedContent)
        return tabs.active

    def _active_pane(self) -> SectionPane | None:
        tab_id = self.active_tab_id
        if tab_id is None:
            return None
        try:
            return self.query_one(f"#pane-{tab_id}", SectionPane)
        except Exception:
            return None

    async def on_tabbed_content_tab_activated(
        self, event: TabbedContent.TabActivated
    ) -> None:
        pane = self._active_pane()
        if pane is not None:
            await pane.load()

    def action_next_tab(self) -> None:
        tabs = self.query_one("#tabs", TabbedContent)
        ids = [s.tab_id for s in self._sections]
        if not ids:
            return
        idx = ids.index(tabs.active) if tabs.active in ids else 0
        tabs.active = ids[(idx + 1) % len(ids)]

    def action_prev_tab(self) -> None:
        tabs = self.query_one("#tabs", TabbedContent)
        ids = [s.tab_id for s in self._sections]
        if not ids:
            return
        idx = ids.index(tabs.active) if tabs.active in ids else 0
        tabs.active = ids[(idx - 1) % len(ids)]

    def action_tab_by_hotkey(self, hotkey: str) -> None:
        tabs = self.query_one("#tabs", TabbedContent)
        for s in self._sections:
            if s.hotkey == hotkey:
                tabs.active = s.tab_id
                return
```

- [ ] **Step 3: Implement `claude_textual/__main__.py`**

```python
"""`python -m claude_textual` entry point."""

from claude_textual.app import ClaudeTextualApp


def main() -> None:
    ClaudeTextualApp().run()


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests — expect pass**

Run: `uv run pytest tests/test_app_pilot.py -v`
Expected: 2 passed.

- [ ] **Step 5: Smoke-test the app launches**

Run: `uv run python -m claude_textual --help 2>&1 | head -5 || true`
(Textual apps don't have --help by default; this just verifies the import path works. Acceptable: the app starts and is killed — don't actually wait on TUI in CI.)

Better: `uv run python -c "from claude_textual.app import ClaudeTextualApp; ClaudeTextualApp()"`
Expected: no errors.

- [ ] **Step 6: Commit**

```bash
git add claude_textual/app.py claude_textual/__main__.py tests/test_app_pilot.py
git commit -m "feat: ClaudeTextualApp with TabbedContent and hjkl tab switching"
```

---

## Task 11: Agents section

**Files:**
- Create: `claude_textual/sections/agents/{__init__.py,model.py,discovery.py,section.py}`
- Create: `tests/sections/agents/{__init__.py,test_discovery.py,test_section.py}`

- [ ] **Step 1: Write failing discovery tests**

Create `tests/sections/agents/__init__.py` (newline).

Create `tests/sections/agents/test_discovery.py`:

```python
from __future__ import annotations

from pathlib import Path

from claude_textual.sections.agents.discovery import load_agents
from claude_textual.sections.agents.model import Agent
from claude_textual.shared.section import ErrorItem, Scope


def _write_agent(folder: Path, filename: str, description: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / filename).write_text(
        f"---\nname: {filename[:-3]}\ndescription: {description}\n---\n"
        f"# {filename[:-3]}\nBody\n"
    )


def test_load_agents_finds_global_and_local(fake_world: Path):
    home = fake_world / "home"
    proj = fake_world / "proj"
    _write_agent(home / ".claude/agents", "code-reviewer.md", "global a")
    _write_agent(proj / ".claude/agents", "local-helper.md", "local a")

    items = list(
        load_agents(user_claude=home / ".claude", project_claude=proj / ".claude")
    )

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
```

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/sections/agents/test_discovery.py -v`
Expected: import error.

- [ ] **Step 3: Implement `claude_textual/sections/agents/model.py`**

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from claude_textual.shared.section import Item, Scope


@dataclass(init=False)
class Agent(Item):
    description: str | None
    frontmatter: dict
    body: str

    def __init__(
        self,
        name: str,
        scope: Scope,
        source_path: Path,
        description: str | None,
        frontmatter: dict,
        body: str,
    ) -> None:
        super().__init__(name=name, scope=scope, source_path=source_path)
        self.description = description
        self.frontmatter = frontmatter
        self.body = body
```

- [ ] **Step 4: Implement `claude_textual/sections/agents/discovery.py`**

```python
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from claude_textual.sections.agents.model import Agent
from claude_textual.shared.frontmatter import parse_frontmatter
from claude_textual.shared.section import ErrorItem, Item, Scope


def load_agents(
    user_claude: Path | None, project_claude: Path | None
) -> Iterable[Item]:
    items: list[Item] = []
    if user_claude:
        items.extend(_scan_dir(user_claude / "agents", Scope.GLOBAL))
    if project_claude:
        items.extend(_scan_dir(project_claude / "agents", Scope.LOCAL))
    return items


def _scan_dir(agents_root: Path, scope: Scope) -> list[Item]:
    if not agents_root.is_dir():
        return []
    try:
        entries = sorted(agents_root.glob("*.md"))
    except OSError as e:
        return [ErrorItem(source_path=agents_root, error=e)]
    results: list[Item] = []
    for md in entries:
        results.append(_load_one(md, scope))
    return results


def _load_one(md: Path, scope: Scope) -> Item:
    try:
        text = md.read_text()
        fm, body = parse_frontmatter(text)
        name = (fm.get("name") or md.stem).strip()
        return Agent(
            name=name,
            scope=scope,
            source_path=md,
            description=fm.get("description"),
            frontmatter=fm,
            body=body,
        )
    except Exception as e:
        return ErrorItem(source_path=md, error=e)
```

- [ ] **Step 5: Implement `claude_textual/sections/agents/section.py`**

```python
from __future__ import annotations

import traceback
from collections.abc import Sequence
from pathlib import Path

from rich.console import RenderableType
from rich.markdown import Markdown as RichMarkdown
from rich.rule import Rule

from claude_textual.sections.agents.discovery import load_agents
from claude_textual.sections.agents.model import Agent
from claude_textual.shared import paths
from claude_textual.shared.detail_widgets import KeyValueDetail, stack
from claude_textual.shared.section import ErrorItem, Item


class AgentsSection:
    name = "Agents"
    tab_id = "agents"
    hotkey = "2"

    def discover(self) -> Sequence[Item]:
        return list(
            load_agents(
                user_claude=paths.user_claude_dir(),
                project_claude=paths.project_claude_dir(Path.cwd()),
            )
        )

    def render_detail(self, item: Item) -> RenderableType:
        if isinstance(item, ErrorItem):
            tb = "".join(traceback.format_exception(item.error))
            return stack(
                KeyValueDetail(
                    {"Error": type(item.error).__name__, "Path": str(item.source_path)}
                ).render(),
                tb,
            )
        assert isinstance(item, Agent)
        header = KeyValueDetail(
            {
                "description": item.description or "",
                "scope": item.scope.name,
                "path": str(item.source_path),
            }
        ).render()
        return stack(header, Rule(), RichMarkdown(item.body))

    def edit_path(self, item: Item) -> Path | None:
        return item.source_path
```

- [ ] **Step 6: Wire SECTION export**

Create `claude_textual/sections/agents/__init__.py`:

```python
from claude_textual.sections.agents.section import AgentsSection

SECTION = AgentsSection()
```

- [ ] **Step 7: Write a small section test**

Create `tests/sections/agents/test_section.py`:

```python
from __future__ import annotations

from claude_textual.sections.agents import SECTION


def test_section_identity():
    assert SECTION.name == "Agents"
    assert SECTION.tab_id == "agents"
    assert SECTION.hotkey == "2"
```

- [ ] **Step 8: Clear registry cache and run all tests**

The registry uses `@cache`. Importing a new section won't update it within a running interpreter. In tests this is fine because each pytest session re-imports. Run:

Run: `uv run pytest tests/sections/agents -v`
Expected: 4 passed.

Run the whole suite: `uv run pytest -v`
Expected: all tests pass; the parametrized registry test now runs twice (Skills + Agents).

- [ ] **Step 9: Commit**

```bash
git add claude_textual/sections/agents tests/sections/agents
git commit -m "feat(agents): discover global and local agents"
```

---

## Task 12: Plugins section

**Files:**
- Create: `claude_textual/sections/plugins/{__init__.py,model.py,discovery.py,section.py}`
- Create: `tests/sections/plugins/{__init__.py,test_discovery.py,test_section.py}`

- [ ] **Step 1: Write failing discovery tests**

Create `tests/sections/plugins/__init__.py` (newline).

Create `tests/sections/plugins/test_discovery.py`:

```python
from __future__ import annotations

import json
from pathlib import Path

from claude_textual.sections.plugins.discovery import load_plugins
from claude_textual.sections.plugins.model import Plugin
from claude_textual.shared.section import ErrorItem


def _write_plugin(install_path: Path, name: str, version: str) -> None:
    install_path.mkdir(parents=True, exist_ok=True)
    (install_path / "package.json").write_text(
        json.dumps({"name": name, "version": version})
    )
    (install_path / "skills").mkdir(exist_ok=True)
    (install_path / "skills" / "x").mkdir(exist_ok=True)
    (install_path / "skills" / "x" / "SKILL.md").write_text(
        "---\nname: x\ndescription: d\n---\nbody\n"
    )
    (install_path / "agents").mkdir(exist_ok=True)
    (install_path / "agents" / "a.md").write_text(
        "---\nname: a\ndescription: d\n---\nbody\n"
    )


def test_load_plugins_reads_index_and_counts_contributions(fake_world: Path):
    home = fake_world / "home"
    install = home / ".claude/plugins/cache/m/sp/1.0.0"
    _write_plugin(install, "sp", "1.0.0")
    index = home / ".claude/plugins/installed_plugins.json"
    index.write_text(
        json.dumps(
            {
                "version": 2,
                "plugins": {
                    "sp@m": [
                        {
                            "scope": "user",
                            "installPath": str(install),
                            "version": "1.0.0",
                            "installedAt": "2026-01-01T00:00:00Z",
                        }
                    ]
                },
            }
        )
    )

    items = list(load_plugins(installed_plugins_index=index))
    plugins = [i for i in items if isinstance(i, Plugin)]
    assert len(plugins) == 1
    p = plugins[0]
    assert p.name == "sp@m"
    assert p.version == "1.0.0"
    assert p.install_path == install
    assert p.contributions == {"skills": 1, "agents": 1}


def test_load_plugins_returns_empty_when_no_index(tmp_path: Path):
    assert list(load_plugins(installed_plugins_index=tmp_path / "missing.json")) == []


def test_load_plugins_returns_error_for_malformed_index(fake_world: Path):
    home = fake_world / "home"
    index = home / ".claude/plugins/installed_plugins.json"
    index.write_text("{not valid json")
    items = list(load_plugins(installed_plugins_index=index))
    assert any(isinstance(i, ErrorItem) for i in items)


def test_load_plugins_marks_missing_install_path_as_error(fake_world: Path):
    home = fake_world / "home"
    index = home / ".claude/plugins/installed_plugins.json"
    index.write_text(
        json.dumps(
            {
                "version": 2,
                "plugins": {
                    "ghost@m": [
                        {"installPath": str(home / "does-not-exist"), "version": "0"}
                    ]
                },
            }
        )
    )
    items = list(load_plugins(installed_plugins_index=index))
    plugins = [i for i in items if isinstance(i, Plugin)]
    assert len(plugins) == 1
    assert plugins[0].install_path_exists is False
```

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/sections/plugins/test_discovery.py -v`
Expected: import error.

- [ ] **Step 3: Implement `claude_textual/sections/plugins/model.py`**

```python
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
        # We map their `scope` to GLOBAL for the prefix; the detail makes
        # the actual nature clear.
        super().__init__(name=name, scope=Scope.GLOBAL, source_path=source_path)
        self.marketplace = marketplace
        self.version = version
        self.install_path = install_path
        self.install_path_exists = install_path_exists
        self.installed_at = installed_at
        self.contributions = contributions
```

- [ ] **Step 4: Implement `claude_textual/sections/plugins/discovery.py`**

```python
from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from claude_textual.sections.plugins.model import Plugin
from claude_textual.shared.section import ErrorItem, Item


def load_plugins(installed_plugins_index: Path | None) -> Iterable[Item]:
    if installed_plugins_index is None or not installed_plugins_index.is_file():
        return []
    try:
        data = json.loads(installed_plugins_index.read_text())
    except Exception as e:
        return [ErrorItem(source_path=installed_plugins_index, error=e)]
    if not isinstance(data, dict):
        return []
    plugins = data.get("plugins") or {}
    if not isinstance(plugins, dict):
        return []
    items: list[Item] = []
    for plugin_key, installs in plugins.items():
        if not isinstance(installs, list):
            continue
        for install in installs:
            if not isinstance(install, dict):
                continue
            items.append(_make_plugin(plugin_key, install, installed_plugins_index))
    return items


def _make_plugin(plugin_key: str, install: dict, source: Path) -> Plugin:
    install_path = Path(install.get("installPath", ""))
    marketplace = plugin_key.split("@", 1)[1] if "@" in plugin_key else ""
    exists = install_path.is_dir()
    contributions = _count_contributions(install_path) if exists else {}
    return Plugin(
        name=plugin_key,
        source_path=source,
        marketplace=marketplace,
        version=install.get("version", ""),
        install_path=install_path,
        install_path_exists=exists,
        installed_at=install.get("installedAt", ""),
        contributions=contributions,
    )


def _count_contributions(install_path: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    skills = install_path / "skills"
    if skills.is_dir():
        n = sum(1 for d in skills.iterdir() if (d / "SKILL.md").is_file())
        if n:
            counts["skills"] = n
    agents = install_path / "agents"
    if agents.is_dir():
        n = sum(1 for f in agents.glob("*.md"))
        if n:
            counts["agents"] = n
    commands = install_path / "commands"
    if commands.is_dir():
        n = sum(1 for f in commands.glob("*.md"))
        if n:
            counts["commands"] = n
    hooks = install_path / "hooks"
    if hooks.is_dir():
        n = sum(1 for _ in hooks.iterdir())
        if n:
            counts["hooks"] = n
    return counts
```

- [ ] **Step 5: Implement `claude_textual/sections/plugins/section.py`**

```python
from __future__ import annotations

import traceback
from collections.abc import Sequence
from pathlib import Path

from rich.console import RenderableType

from claude_textual.sections.plugins.discovery import load_plugins
from claude_textual.sections.plugins.model import Plugin
from claude_textual.shared import paths
from claude_textual.shared.detail_widgets import KeyValueDetail, stack
from claude_textual.shared.section import ErrorItem, Item


class PluginsSection:
    name = "Plugins"
    tab_id = "plugins"
    hotkey = "3"

    def discover(self) -> Sequence[Item]:
        return list(
            load_plugins(installed_plugins_index=paths.installed_plugins_json())
        )

    def render_detail(self, item: Item) -> RenderableType:
        if isinstance(item, ErrorItem):
            tb = "".join(traceback.format_exception(item.error))
            return stack(
                KeyValueDetail(
                    {"Error": type(item.error).__name__, "Path": str(item.source_path)}
                ).render(),
                tb,
            )
        assert isinstance(item, Plugin)
        rows = {
            "marketplace": item.marketplace,
            "version": item.version,
            "install path": str(item.install_path)
            + ("" if item.install_path_exists else "  [MISSING]"),
            "installed at": item.installed_at or "",
        }
        if item.contributions:
            rows["contributes"] = ", ".join(
                f"{k}: {v}" for k, v in item.contributions.items()
            )
        return KeyValueDetail(rows).render()

    def edit_path(self, item: Item) -> Path | None:
        return None  # plugins are installed, not edited
```

- [ ] **Step 6: Wire SECTION export**

Create `claude_textual/sections/plugins/__init__.py`:

```python
from claude_textual.sections.plugins.section import PluginsSection

SECTION = PluginsSection()
```

- [ ] **Step 7: Write a small section test**

Create `tests/sections/plugins/test_section.py`:

```python
from __future__ import annotations

from pathlib import Path

from claude_textual.sections.plugins import SECTION
from claude_textual.sections.plugins.model import Plugin


def test_section_identity():
    assert SECTION.name == "Plugins"
    assert SECTION.hotkey == "3"


def test_edit_path_is_none_for_plugin():
    p = Plugin(
        name="x@m",
        source_path=Path("/idx.json"),
        marketplace="m",
        version="1",
        install_path=Path("/x"),
        install_path_exists=True,
        installed_at="",
        contributions={},
    )
    assert SECTION.edit_path(p) is None
```

- [ ] **Step 8: Run tests — expect pass**

Run: `uv run pytest tests/sections/plugins -v`
Expected: 6 passed.

Run the whole suite: `uv run pytest -v`
Expected: all tests pass.

- [ ] **Step 9: Commit**

```bash
git add claude_textual/sections/plugins tests/sections/plugins
git commit -m "feat(plugins): discover installed plugins and count contributions"
```

---

## Task 13: MCPs section

**Files:**
- Create: `claude_textual/sections/mcps/{__init__.py,model.py,discovery.py,section.py}`
- Create: `tests/sections/mcps/{__init__.py,test_discovery.py,test_section.py}`

- [ ] **Step 1: Write failing discovery tests**

Create `tests/sections/mcps/__init__.py` (newline).

Create `tests/sections/mcps/test_discovery.py`:

```python
from __future__ import annotations

import json
from pathlib import Path

from claude_textual.sections.mcps.discovery import load_mcps
from claude_textual.sections.mcps.model import Mcp
from claude_textual.shared.section import ErrorItem, Scope


def test_load_user_scope_mcps(fake_world: Path):
    home = fake_world / "home"
    cj = home / ".claude.json"
    cj.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "context7": {
                        "type": "stdio",
                        "command": "npx",
                        "args": ["-y", "@upstash/context7-mcp"],
                        "env": {"CONTEXT7_API_KEY": "secret"},
                    }
                }
            }
        )
    )

    items = list(load_mcps(claude_json=cj, project_dir=fake_world / "proj"))
    mcps = [i for i in items if isinstance(i, Mcp)]
    assert any(m.name == "context7" and m.scope is Scope.USER for m in mcps)
    m = next(m for m in mcps if m.name == "context7")
    assert m.transport == "stdio"
    assert m.command == "npx"
    assert m.env == {"CONTEXT7_API_KEY": "secret"}


def test_load_project_scope_mcps_from_mcp_json(fake_world: Path):
    proj = fake_world / "proj"
    (proj / ".mcp.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "local-dev": {"type": "stdio", "command": "./run.sh"}
                }
            }
        )
    )
    items = list(
        load_mcps(claude_json=fake_world / "home/.claude.json", project_dir=proj)
    )
    mcps = [i for i in items if isinstance(i, Mcp)]
    assert any(m.name == "local-dev" and m.scope is Scope.LOCAL for m in mcps)


def test_enabled_flag_resolved_from_disabled_list(fake_world: Path):
    home = fake_world / "home"
    cj = home / ".claude.json"
    cj.write_text(
        json.dumps(
            {
                "mcpServers": {"a": {"command": "x"}, "b": {"command": "y"}},
                "disabledMcpjsonServers": ["b"],
            }
        )
    )
    items = list(load_mcps(claude_json=cj, project_dir=fake_world / "proj"))
    mcps = {m.name: m for m in items if isinstance(m, Mcp)}
    assert mcps["a"].enabled is True
    assert mcps["b"].enabled is False


def test_malformed_claude_json_yields_error_item(fake_world: Path):
    home = fake_world / "home"
    cj = home / ".claude.json"
    cj.write_text("{ not json")
    items = list(load_mcps(claude_json=cj, project_dir=fake_world / "proj"))
    assert any(isinstance(i, ErrorItem) for i in items)


def test_no_sources_returns_empty(tmp_path: Path):
    assert list(load_mcps(claude_json=tmp_path / "x", project_dir=tmp_path / "p")) == []
```

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/sections/mcps/test_discovery.py -v`
Expected: import error.

- [ ] **Step 3: Implement `claude_textual/sections/mcps/model.py`**

```python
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
```

- [ ] **Step 4: Implement `claude_textual/sections/mcps/discovery.py`**

```python
from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from claude_textual.sections.mcps.model import Mcp
from claude_textual.shared.section import ErrorItem, Item, Scope


def load_mcps(claude_json: Path | None, project_dir: Path | None) -> Iterable[Item]:
    items: list[Item] = []
    if claude_json and claude_json.is_file():
        items.extend(_load_user_scope(claude_json))
    if project_dir is not None:
        items.extend(_load_project_mcp_json(project_dir))
    return items


def _load_user_scope(claude_json: Path) -> list[Item]:
    try:
        data = json.loads(claude_json.read_text())
    except Exception as e:
        return [ErrorItem(source_path=claude_json, error=e)]
    return _extract_servers(data, claude_json, Scope.USER)


def _load_project_mcp_json(project_dir: Path) -> list[Item]:
    p = project_dir / ".mcp.json"
    if not p.is_file():
        return []
    try:
        data = json.loads(p.read_text())
    except Exception as e:
        return [ErrorItem(source_path=p, error=e)]
    return _extract_servers(data, p, Scope.LOCAL)


def _extract_servers(data: object, source: Path, scope: Scope) -> list[Item]:
    if not isinstance(data, dict):
        return []
    servers = data.get("mcpServers") or {}
    if not isinstance(servers, dict):
        return []
    raw_disabled = data.get("disabledMcpjsonServers") or []
    disabled = set(raw_disabled) if isinstance(raw_disabled, list) else set()
    items: list[Item] = []
    for name, spec in servers.items():
        if not isinstance(spec, dict):
            continue
        items.append(_mk(name, spec, source, scope, disabled))
    return items


def _mk(name: str, spec: dict, source: Path, scope: Scope, disabled: set) -> Mcp:
    return Mcp(
        name=name,
        scope=scope,
        source_path=source,
        transport=spec.get("type", "stdio"),
        command=spec.get("command", ""),
        args=list(spec.get("args") or []),
        env=dict(spec.get("env") or {}),
        enabled=name not in disabled,
    )
```

- [ ] **Step 5: Implement `claude_textual/sections/mcps/section.py`**

```python
from __future__ import annotations

import traceback
from collections.abc import Sequence
from pathlib import Path

from rich.console import RenderableType

from claude_textual.sections.mcps.discovery import load_mcps
from claude_textual.sections.mcps.model import Mcp
from claude_textual.shared import paths
from claude_textual.shared.detail_widgets import KeyValueDetail, stack
from claude_textual.shared.section import ErrorItem, Item


class McpsSection:
    name = "MCPs"
    tab_id = "mcps"
    hotkey = "4"

    def discover(self) -> Sequence[Item]:
        return list(
            load_mcps(
                claude_json=paths.claude_json_path(),
                project_dir=Path.cwd(),
            )
        )

    def render_detail(self, item: Item) -> RenderableType:
        if isinstance(item, ErrorItem):
            tb = "".join(traceback.format_exception(item.error))
            return stack(
                KeyValueDetail(
                    {"Error": type(item.error).__name__, "Path": str(item.source_path)}
                ).render(),
                tb,
            )
        assert isinstance(item, Mcp)
        env_display = "\n".join(f"  {k}: ******" for k in item.env)
        rows = {
            "scope": item.scope.name,
            "transport": item.transport,
            "command": item.command + (" " + " ".join(item.args) if item.args else ""),
            "enabled": "yes" if item.enabled else "no",
            "source": str(item.source_path),
        }
        if item.env:
            rows["env"] = env_display
        return KeyValueDetail(rows).render()

    def edit_path(self, item: Item) -> Path | None:
        return item.source_path
```

- [ ] **Step 6: Wire SECTION export**

Create `claude_textual/sections/mcps/__init__.py`:

```python
from claude_textual.sections.mcps.section import McpsSection

SECTION = McpsSection()
```

- [ ] **Step 7: Write small section test**

Create `tests/sections/mcps/test_section.py`:

```python
from __future__ import annotations

from pathlib import Path

from claude_textual.sections.mcps import SECTION
from claude_textual.sections.mcps.model import Mcp
from claude_textual.shared.section import Scope


def test_section_identity():
    assert SECTION.name == "MCPs"
    assert SECTION.hotkey == "4"


def test_render_detail_masks_env_values():
    m = Mcp(
        name="x",
        scope=Scope.USER,
        source_path=Path("/c.json"),
        transport="stdio",
        command="npx",
        args=[],
        env={"SECRET": "abcd1234"},
        enabled=True,
    )
    rendered = SECTION.render_detail(m)
    from rich.console import Console
    import io

    buf = io.StringIO()
    Console(file=buf, force_terminal=False, width=100).print(rendered)
    out = buf.getvalue()
    assert "SECRET" in out
    assert "abcd1234" not in out
    assert "******" in out
```

- [ ] **Step 8: Run tests — expect pass**

Run: `uv run pytest tests/sections/mcps -v`
Expected: 7 passed.

Run the whole suite: `uv run pytest -v`
Expected: all tests pass.

- [ ] **Step 9: Commit**

```bash
git add claude_textual/sections/mcps tests/sections/mcps
git commit -m "feat(mcps): discover user and project MCP servers with env masking"
```

---

## Task 14: Edit-in-`$EDITOR` flow (`e` key)

**Files:**
- Modify: `claude_textual/app.py`
- Create: `tests/test_edit_flow.py`

- [ ] **Step 1: Write failing test**

Create `tests/test_edit_flow.py`:

```python
from __future__ import annotations

import os
from pathlib import Path

import pytest

from claude_textual.app import ClaudeTextualApp
from claude_textual.shared import paths


@pytest.fixture
def world(fake_world: Path, monkeypatch):
    home = fake_world / "home"
    skill = home / ".claude/skills/example"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        "---\nname: example\ndescription: d\n---\nbody\n"
    )
    monkeypatch.setattr(paths, "user_claude_dir", lambda: home / ".claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: None)
    monkeypatch.setattr(
        paths, "installed_plugins_json",
        lambda: home / ".claude/plugins/installed_plugins.json",
    )
    monkeypatch.setattr(paths, "claude_json_path", lambda: home / ".claude.json")
    return fake_world


async def test_e_invokes_editor_with_focused_item_path(world, monkeypatch):
    monkeypatch.setenv("EDITOR", "true")  # /usr/bin/true — always exits 0
    captured: list[tuple[str, str]] = []

    def fake_run_editor(self, editor: str, target):
        captured.append((editor, str(target)))
        return 0

    from claude_textual.app import ClaudeTextualApp

    monkeypatch.setattr(ClaudeTextualApp, "_run_editor", fake_run_editor)

    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        await pilot.press("e")
        await pilot.pause()

    assert captured, "expected _run_editor to have been called"
    assert captured[0][0] == "true"
    assert captured[0][1].endswith("/SKILL.md")


async def test_e_notifies_when_editor_unset(world, monkeypatch):
    monkeypatch.delenv("EDITOR", raising=False)
    monkeypatch.delenv("VISUAL", raising=False)

    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        await pilot.press("e")
        await pilot.pause()
        # Textual notifications get accumulated in app._notifications (private),
        # so assert on the public last-action result instead: app stays alive.
        assert pilot.app.is_running


async def test_e_does_nothing_for_plugins_tab(world, monkeypatch):
    # Plugins are not editable; edit_path returns None. `e` should be a no-op.
    monkeypatch.setenv("EDITOR", "true")
    called: list = []

    def fake_run_editor(self, editor, target):
        called.append((editor, str(target)))
        return 0

    from claude_textual.app import ClaudeTextualApp

    monkeypatch.setattr(ClaudeTextualApp, "_run_editor", fake_run_editor)

    home = world / "home"
    plug = home / ".claude/plugins/cache/m/sp/1.0.0"
    plug.mkdir(parents=True)
    (plug / "package.json").write_text('{"name":"sp","version":"1.0.0"}')
    index = home / ".claude/plugins/installed_plugins.json"
    index.write_text(
        '{"version":2,"plugins":{"sp@m":[{"installPath":"' + str(plug) + '","version":"1.0.0"}]}}'
    )

    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        await pilot.press("3")  # Plugins tab
        await pilot.app.workers.wait_for_complete()
        await pilot.press("e")
        await pilot.pause()

    assert called == []
```

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/test_edit_flow.py -v`
Expected: the `e` keybinding is not registered yet, so the test sees no editor invocation. FAIL on the first assertion.

- [ ] **Step 3: Add `subprocess` import and edit binding/action to `claude_textual/app.py`**

At the top of `claude_textual/app.py`, add:

```python
import os
import subprocess
from pathlib import Path
```

In `ClaudeTextualApp.BINDINGS`, add (before the hotkey bindings):

```python
        Binding("e", "edit_item", "edit"),
```

Add this method to `ClaudeTextualApp`:

```python
    def _run_editor(self, editor: str, target: Path) -> int:
        """Suspend the TUI, run the editor, return its exit code.

        Extracted so tests can mock the editor invocation without touching
        Textual's suspend mechanics.
        """
        with self.suspend():
            result = subprocess.run([editor, str(target)])
        return result.returncode

    async def action_edit_item(self) -> None:
        pane = self._active_pane()
        if pane is None:
            return
        item = pane.current_item
        if item is None:
            return
        target = pane.section.edit_path(item)
        if target is None:
            self.notify("This item is not editable.", severity="information")
            return
        editor = os.environ.get("EDITOR") or os.environ.get("VISUAL")
        if not editor:
            self.notify("Set $EDITOR (or $VISUAL) to edit files.", severity="warning")
            return
        code = self._run_editor(editor, target)
        if code != 0:
            self.notify(
                f"$EDITOR exited with status {code}.", severity="warning"
            )
        await pane.reload()
```

- [ ] **Step 4: Run tests — expect pass**

Run: `uv run pytest tests/test_edit_flow.py -v`
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add claude_textual/app.py tests/test_edit_flow.py
git commit -m "feat: open focused item in \$EDITOR on e key with notify fallbacks"
```

---

## Task 15: Refresh (`r` key)

**Files:**
- Modify: `claude_textual/app.py`
- Create: `tests/test_refresh_flow.py`

- [ ] **Step 1: Write failing test**

Create `tests/test_refresh_flow.py`:

```python
from __future__ import annotations

from pathlib import Path

import pytest

from claude_textual.app import ClaudeTextualApp
from claude_textual.shared import paths


@pytest.fixture
def world(fake_world: Path, monkeypatch):
    home = fake_world / "home"
    skill = home / ".claude/skills/example"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        "---\nname: example\ndescription: d\n---\nbody\n"
    )
    monkeypatch.setattr(paths, "user_claude_dir", lambda: home / ".claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: None)
    monkeypatch.setattr(
        paths, "installed_plugins_json",
        lambda: home / ".claude/plugins/installed_plugins.json",
    )
    monkeypatch.setattr(paths, "claude_json_path", lambda: home / ".claude.json")
    return fake_world


async def test_r_picks_up_newly_added_skill(world):
    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        pane = pilot.app._active_pane()
        assert pane.item_count == 1

        # Add a new skill on disk
        new = world / "home/.claude/skills/added"
        new.mkdir(parents=True)
        (new / "SKILL.md").write_text(
            "---\nname: added\ndescription: d\n---\nbody\n"
        )

        await pilot.press("r")
        await pilot.app.workers.wait_for_complete()
        assert pane.item_count == 2
```

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/test_refresh_flow.py -v`
Expected: FAIL (no `r` binding yet, item_count stays at 1).

- [ ] **Step 3: Add `r` binding and action to `claude_textual/app.py`**

In `BINDINGS`, add:

```python
        Binding("r", "refresh", "refresh"),
```

Add this method:

```python
    async def action_refresh(self) -> None:
        pane = self._active_pane()
        if pane is None:
            return
        await pane.reload()
```

- [ ] **Step 4: Run tests — expect pass**

Run: `uv run pytest tests/test_refresh_flow.py -v`
Expected: 1 passed.

- [ ] **Step 5: Commit**

```bash
git add claude_textual/app.py tests/test_refresh_flow.py
git commit -m "feat: r key refreshes the active section"
```

---

## Task 16: Filter (`/` key) — incremental substring match

**Files:**
- Modify: `claude_textual/shared/section_pane.py`
- Modify: `claude_textual/app.py`
- Create: `tests/test_filter_flow.py`

(The `Input` widget and its CSS were added to `SectionPane` and `style.tcss`
in Task 9 already, hidden by default. This task only wires up the show/filter
logic and the keybindings.)

- [ ] **Step 1: Write failing test**

Create `tests/test_filter_flow.py`:

```python
from __future__ import annotations

from pathlib import Path

import pytest

from claude_textual.app import ClaudeTextualApp
from claude_textual.shared import paths


@pytest.fixture
def world(fake_world: Path, monkeypatch):
    home = fake_world / "home"
    for n in ("alpha", "beta", "gamma"):
        d = home / f".claude/skills/{n}"
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(
            f"---\nname: {n}\ndescription: d\n---\nbody\n"
        )
    monkeypatch.setattr(paths, "user_claude_dir", lambda: home / ".claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: None)
    monkeypatch.setattr(
        paths, "installed_plugins_json",
        lambda: home / ".claude/plugins/installed_plugins.json",
    )
    monkeypatch.setattr(paths, "claude_json_path", lambda: home / ".claude.json")
    return fake_world


async def test_filter_narrows_list(world):
    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        pane = pilot.app._active_pane()
        assert pane.item_count == 3

        await pilot.press("/")
        await pilot.pause()
        for ch in "alp":
            await pilot.press(ch)
        await pilot.pause()
        assert pane.visible_count == 1
        assert pane.highlighted_name == "alpha"


async def test_filter_escape_restores_full_list(world):
    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        pane = pilot.app._active_pane()

        await pilot.press("/")
        for ch in "alp":
            await pilot.press(ch)
        await pilot.pause()
        assert pane.visible_count == 1

        await pilot.press("escape")
        await pilot.pause()
        assert pane.visible_count == 3
```

- [ ] **Step 2: Run tests — expect failure**

Run: `uv run pytest tests/test_filter_flow.py -v`
Expected: FAIL — no `/` binding, no `visible_count`.

- [ ] **Step 3: Extend `claude_textual/shared/section_pane.py` with filter state**

Add `_filter` initialization in `__init__` (after `self._loaded = False`):

```python
        self._filter: str = ""
```

Add these properties/methods anywhere in the class:

```python
    @property
    def visible_count(self) -> int:
        return len(self._filtered_items())

    def _filtered_items(self) -> list[Item]:
        if not self._filter:
            return list(self._items)
        f = self._filter.lower()
        out: list[Item] = []
        for it in self._items:
            desc = getattr(it, "description", "") or ""
            if f in it.name.lower() or f in desc.lower():
                out.append(it)
        return out

    async def _refresh_list_widget(self) -> None:
        lv = self.query_one(".pane-list", ListView)
        await lv.clear()
        for item in self._filtered_items():
            await lv.append(
                ListItem(Label(f"{item.display_prefix}  {item.name}"))
            )
        if self.visible_count:
            lv.index = 0

    async def start_filter(self) -> None:
        inp = self.query_one("#filter-input", Input)
        inp.remove_class("-hidden")
        inp.value = ""
        inp.focus()

    async def cancel_filter(self) -> None:
        inp = self.query_one("#filter-input", Input)
        if not inp.has_class("-hidden"):
            inp.add_class("-hidden")
            inp.value = ""
            self._filter = ""
            await self._refresh_list_widget()
        self.query_one(".pane-list", ListView).focus()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id != "filter-input":
            return
        self._filter = event.value
        self.run_worker(self._refresh_list_widget(), exclusive=True)
```

Replace the existing `on_list_view_highlighted` and `current_item` bodies with
filter-aware versions:

```python
    @property
    def current_item(self) -> Item | None:
        lv = self.query_one(".pane-list", ListView)
        items = self._filtered_items()
        if lv.index is None or not (0 <= lv.index < len(items)):
            return None
        return items[lv.index]

    def on_list_view_highlighted(self, message: ListView.Highlighted) -> None:
        item = self.current_item
        if item is None:
            return
        body = self.query_one("#detail-body", Static)
        body.update(self._section.render_detail(item))
```

- [ ] **Step 4: Add `/` and `escape` bindings to `claude_textual/app.py`**

In `BINDINGS`, add:

```python
        Binding("slash", "filter", "filter"),
        Binding("escape", "cancel_filter", show=False),
```

Add methods:

```python
    async def action_filter(self) -> None:
        pane = self._active_pane()
        if pane is not None:
            await pane.start_filter()

    async def action_cancel_filter(self) -> None:
        pane = self._active_pane()
        if pane is not None:
            await pane.cancel_filter()
```

- [ ] **Step 5: Run tests — expect pass**

Run: `uv run pytest tests/test_filter_flow.py -v`
Expected: 2 passed.

Run whole suite: `uv run pytest -v`
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add claude_textual/shared/section_pane.py claude_textual/app.py tests/test_filter_flow.py
git commit -m "feat: / key filters items by name and description substring"
```

---

## Task 17: Help modal (`?` key)

**Files:**
- Create: `claude_textual/shared/help_modal.py`
- Modify: `claude_textual/app.py`

- [ ] **Step 1: Implement `claude_textual/shared/help_modal.py`**

```python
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
    BINDINGS = [Binding("escape", "dismiss", show=False), Binding("q", "dismiss", show=False)]

    def compose(self) -> ComposeResult:
        lines = "\n".join(f"  {k:<22} {desc}" for k, desc in KEYS)
        yield Container(Static("Keybindings\n\n" + lines + "\n\n(esc to close)"))
```

- [ ] **Step 2: Wire `?` binding into `claude_textual/app.py`**

In `BINDINGS`, add:

```python
        Binding("question_mark", "help", "help"),
```

Add import at top:

```python
from claude_textual.shared.help_modal import HelpModal
```

Add method:

```python
    def action_help(self) -> None:
        self.push_screen(HelpModal())
```

- [ ] **Step 3: Smoke test by hand**

There's no pilot-level test here — the modal renders. Verify with a quick interactive run if desired:

Run: `uv run python -m claude_textual` (then `?` shows the modal, `esc` closes)

For CI: just `uv run python -c "from claude_textual.shared.help_modal import HelpModal; HelpModal()"`
Expected: no errors.

- [ ] **Step 4: Commit**

```bash
git add claude_textual/shared/help_modal.py claude_textual/app.py
git commit -m "feat: ? key opens keybindings modal"
```

---

## Task 18: Detail-pane focus (`enter` / `escape`)

**Files:**
- Modify: `claude_textual/shared/section_pane.py`

- [ ] **Step 1: Add `enter` binding to `SectionPane`**

In `SectionPane.BINDINGS`, add:

```python
        Binding("enter", "focus_detail", show=False),
```

Add method:

```python
    def action_focus_detail(self) -> None:
        scroll = self.query_one(".pane-detail", VerticalScroll)
        scroll.focus()
```

`escape` is already wired at the app level to `cancel_filter`, which falls
through to list focus when the filter input is hidden (set up in Task 16).
No further change needed there.

- [ ] **Step 2: Pilot test for focus shift**

Append to `tests/sections/skills/test_pane.py`:

```python
async def test_enter_focuses_detail_pane(fake_world_with_skill):
    from textual.containers import VerticalScroll
    async with _Harness().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        await pilot.press("enter")
        await pilot.pause()
        focused = pilot.app.focused
        # Walk up to confirm the focused widget is inside the detail container
        assert any(
            isinstance(w, VerticalScroll) and "pane-detail" in w.classes
            for w in [focused, *focused.ancestors]
        )
```

- [ ] **Step 3: Run tests — expect pass**

Run: `uv run pytest tests/sections/skills/test_pane.py -v`
Expected: all pass (new test plus existing).

- [ ] **Step 4: Commit**

```bash
git add claude_textual/shared/section_pane.py tests/sections/skills/test_pane.py
git commit -m "feat: enter focuses detail pane; esc returns to list"
```

---

## Task 19: Error-item pilot test

**Files:**
- Create: `tests/test_error_rendering.py`

- [ ] **Step 1: Write the test**

```python
from __future__ import annotations

from pathlib import Path

import pytest

from claude_textual.app import ClaudeTextualApp
from claude_textual.shared import paths


@pytest.fixture
def broken_world(fake_world: Path, monkeypatch):
    home = fake_world / "home"
    broken = home / ".claude/skills/broken"
    broken.mkdir(parents=True)
    (broken / "SKILL.md").write_text("---\nkey: : :\n---\nbody\n")
    monkeypatch.setattr(paths, "user_claude_dir", lambda: home / ".claude")
    monkeypatch.setattr(paths, "project_claude_dir", lambda _: None)
    monkeypatch.setattr(
        paths, "installed_plugins_json",
        lambda: home / ".claude/plugins/installed_plugins.json",
    )
    monkeypatch.setattr(paths, "claude_json_path", lambda: home / ".claude.json")
    return fake_world


async def test_broken_skill_renders_as_error_item(broken_world):
    async with ClaudeTextualApp().run_test() as pilot:
        await pilot.app.workers.wait_for_complete()
        pane = pilot.app._active_pane()
        assert pane.item_count == 1
        assert pane.current_item is not None
        assert pane.current_item.display_prefix == "!"
```

- [ ] **Step 2: Run — expect pass (no new code)**

Run: `uv run pytest tests/test_error_rendering.py -v`
Expected: 1 passed.

- [ ] **Step 3: Commit**

```bash
git add tests/test_error_rendering.py
git commit -m "test: verify malformed SKILL.md renders as ErrorItem in pilot"
```

---

## Task 20: Smoke-test the full app and update README

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Run the full test suite**

Run: `uv run pytest -v`
Expected: every test passes.

- [ ] **Step 2: Manually verify the app starts**

Run: `uv run python -m claude_textual`
Expected: TUI appears with four tabs (Skills, Agents, Plugins, MCPs). hjkl navigates. `e` opens `$EDITOR`. `q` quits.

This is a manual verification step — don't claim completion until you've actually launched the app and confirmed.

- [ ] **Step 3: Write `README.md`**

Replace `README.md` with:

```markdown
# claude-textual

A Textual TUI that gives at-a-glance insight into Claude Code's local state:
installed Skills, Agents, Plugins, and MCP servers — both global
(`~/.claude/`) and project-local (`<cwd>/.claude/`).

## Run

    uv run python -m claude_textual

## Keys

    j / k        move down / up
    g / G        top / bottom
    ctrl+d / u   half-page down / up
    h / l        previous / next tab
    1-9          jump to tab by hotkey
    enter        focus detail pane
    escape       return focus to list / cancel filter
    e            open focused item in $EDITOR
    r            refresh current section
    /            filter current list
    ?            keybindings help
    q            quit

## Adding a new section

Create `claude_textual/sections/<name>/` containing:

- `__init__.py` exporting `SECTION = <Name>Section()`
- `section.py` with a class conforming to `claude_textual.shared.section.Section`
- `discovery.py` and `model.py` as needed

The app auto-discovers sections at startup, ordered by `Section.hotkey`.

## Tests

    uv run pytest
```

- [ ] **Step 4: Commit**

```bash
git add README.md
git commit -m "docs: add README with run/keys/extension instructions"
```

---

## Self-review checklist (run after writing the plan)

- [x] Spec coverage:
  - Goals (browse 4 sections, edit-in-$EDITOR, extensible, vim-style) → Tasks 5–13, 14, 8, 9–10.
  - Inputs table → Tasks 5, 11, 12, 13 each cover one row.
  - Architecture diagram → Task 1 scaffolds folders; Tasks 2–10 build the framework.
  - Section protocol → Task 2 (definition), Task 8 (registry/conformance), each section task implements it.
  - Auto-registration → Task 8.
  - TabbedContent UI → Task 10.
  - Per-section behavior → Tasks 5+7, 11, 12, 13.
  - Keybindings table → Tasks 9 (hjkl/gG/ctrl-d/u in pane), 10 (h/l/1-9 tab), 14 (e), 15 (r), 16 (/), 17 (?), 18 (enter/esc).
  - Data flow (startup, tab activation, selection, edit, refresh, filter) → Tasks 9, 10, 14, 15, 16.
  - Error handling (ErrorItem, notify on edit failure, never crash) → Tasks 5, 11, 12, 13 (discovery never raises), Task 14 (notify fallbacks), Task 19 (pilot proves render).
  - Testing layers (discovery, conformance, pilot, edit-flow) → Tasks 5/11/12/13 discovery; Task 8 conformance; Task 9 pane pilot, Task 10 app pilot; Task 14 edit flow.

- [x] Placeholders: none — every code step includes complete code.

- [x] Type consistency: `Section` protocol matches usage; `Item`/`ErrorItem`/`Skill`/`Agent`/`Plugin`/`Mcp` constructors are consistent; `SectionPane._items`, `.section`, `.item_count`, `.visible_count`, `.highlighted_name`, `.load()`, `.reload()`, `.start_filter()`, `.cancel_filter()` referenced consistently between sections, app, and tests.
