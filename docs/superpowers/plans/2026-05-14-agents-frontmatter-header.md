# Agents Frontmatter Header Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Show every YAML frontmatter key/value in the Agents detail-pane header (in file order), followed by `scope` and `path`, with no duplicate rows.

**Architecture:** Replace the fixed three-row `dict` passed to `KeyValueDetail` in `AgentsSection.render_detail` with a dict assembled from `item.frontmatter`, then `scope`/`path` only if not already present. A small private `_format_fm_value(v)` helper handles scalar/list/fallback formatting. Tests live next to the existing render test.

**Tech Stack:** Python 3.14, Textual / Rich for rendering, pytest, ruff + pyright + poethepoet for quality gates, `uv` for all command invocation.

**Spec:** `docs/superpowers/specs/2026-05-14-agents-frontmatter-header-design.md`

---

## File Structure

- **Modify:** `claude_textual/sections/agents/section.py`
  - Add private module-level `_format_fm_value(v: object) -> str`.
  - Rewrite `AgentsSection.render_detail` to assemble the header dict from `item.frontmatter` first, then append `scope`/`path` only if not already keys.
- **Modify:** `tests/sections/agents/test_section.py`
  - Update existing `test_agents_render_detail` so `description` lives in the `frontmatter` dict (matches how real Agents are populated by `discovery._load_one`).
  - Add three new tests: rich frontmatter, empty frontmatter, scope-key collision.

No other files change. The `Agent` model already carries `frontmatter: dict`.

---

## Task 1: Add the value formatter (TDD)

**Files:**
- Modify: `claude_textual/sections/agents/section.py`
- Test: `tests/sections/agents/test_section.py`

- [ ] **Step 1: Write failing tests for `_format_fm_value`**

Append to `tests/sections/agents/test_section.py`:

```python
def test_format_fm_value_str_passes_through():
    from claude_textual.sections.agents.section import _format_fm_value

    assert _format_fm_value("opus") == "opus"


def test_format_fm_value_list_of_scalars_joins_with_comma():
    from claude_textual.sections.agents.section import _format_fm_value

    assert _format_fm_value(["Read", "Grep", "Glob"]) == "Read, Grep, Glob"


def test_format_fm_value_bool_int_float_none_use_str():
    from claude_textual.sections.agents.section import _format_fm_value

    assert _format_fm_value(True) == "True"
    assert _format_fm_value(3) == "3"
    assert _format_fm_value(1.5) == "1.5"
    assert _format_fm_value(None) == "None"


def test_format_fm_value_nested_falls_back_to_str():
    from claude_textual.sections.agents.section import _format_fm_value

    assert _format_fm_value({"nested": 1}) == "{'nested': 1}"
    # list containing a non-scalar -> fallback (NOT comma-joined)
    assert _format_fm_value([["a", "b"]]) == "[['a', 'b']]"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/sections/agents/test_section.py -v`
Expected: 4 new tests FAIL with `ImportError` / `AttributeError` — `_format_fm_value` does not exist yet.

- [ ] **Step 3: Implement `_format_fm_value`**

Add this private helper at the top of `claude_textual/sections/agents/section.py`, after the imports and before `class AgentsSection`:

```python
def _format_fm_value(v: object) -> str:
    if isinstance(v, str):
        return v
    if isinstance(v, list) and all(not isinstance(x, (list, dict)) for x in v):
        return ", ".join(str(x) for x in v)
    return str(v)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/sections/agents/test_section.py -v`
Expected: all 4 new `test_format_fm_value_*` tests PASS. (The existing `test_agents_render_detail` keeps passing too — it doesn't touch the new helper yet.)

- [ ] **Step 5: Commit**

```bash
git add claude_textual/sections/agents/section.py tests/sections/agents/test_section.py
git commit -m "feat(agents): add _format_fm_value helper for frontmatter values"
```

---

## Task 2: Update the existing render test to use frontmatter

**Files:**
- Modify: `tests/sections/agents/test_section.py:12-36`

The current `test_agents_render_detail` builds an Agent with `description="..."` but `frontmatter={}`. Under the new design (Task 3), the description will be rendered from the `frontmatter` dict, not from the `Agent.description` attribute. Move description into frontmatter now so the test stays green when we flip the implementation.

- [ ] **Step 1: Update the existing test**

Replace the body of `test_agents_render_detail` in `tests/sections/agents/test_section.py` with:

```python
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
```

The only change is `frontmatter={"description": "example agent description"}` instead of `frontmatter={}`.

- [ ] **Step 2: Run the test to verify it still passes**

Run: `uv run pytest tests/sections/agents/test_section.py::test_agents_render_detail -v`
Expected: PASS. (The implementation hasn't changed yet, so it passes for the old reason; after Task 3 it will pass for the new reason.)

- [ ] **Step 3: Commit**

```bash
git add tests/sections/agents/test_section.py
git commit -m "test(agents): move description into frontmatter dict for render test"
```

---

## Task 3: Add failing tests for the new header behavior

**Files:**
- Test: `tests/sections/agents/test_section.py`

Three new tests for the new render behavior. These are expected to FAIL until Task 4 lands.

- [ ] **Step 1: Append the three new tests**

Append to `tests/sections/agents/test_section.py`:

```python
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
```

- [ ] **Step 2: Run the new tests to verify they fail**

Run: `uv run pytest tests/sections/agents/test_section.py -v -k "shows_all_frontmatter or empty_frontmatter or scope_key_wins"`

Expected results:
- `test_agents_render_detail_shows_all_frontmatter_keys` — FAIL on `assert "model" in text` (current impl only renders description/scope/path).
- `test_agents_render_detail_empty_frontmatter` — PASS already (existing impl handles this; we add the test to lock the behavior in).
- `test_agents_render_detail_frontmatter_scope_key_wins` — FAIL on `assert "from-yaml" in text` and/or the `count == 1` check.

That's the expected mixed result — two FAILs and one PASS. Don't worry about the PASS; it's a pinning test for behavior we want to keep.

- [ ] **Step 3: Commit**

```bash
git add tests/sections/agents/test_section.py
git commit -m "test(agents): pin new header behavior (frontmatter rows, scope collision)"
```

---

## Task 4: Rewrite `render_detail` to use frontmatter

**Files:**
- Modify: `claude_textual/sections/agents/section.py:30-41`

- [ ] **Step 1: Rewrite `render_detail`**

Replace the existing `render_detail` method in `claude_textual/sections/agents/section.py` with:

```python
    def render_detail(self, item: Item) -> RenderableType:
        if isinstance(item, ErrorItem):
            return render_error_item(item)
        assert isinstance(item, Agent)
        rows: dict[str, str] = {
            k: _format_fm_value(v) for k, v in item.frontmatter.items()
        }
        if "scope" not in rows:
            rows["scope"] = item.scope.name
        if "path" not in rows:
            rows["path"] = str(item.source_path)
        header = KeyValueDetail(rows).render()
        return stack(header, Rule(), RichMarkdown(item.body))
```

The order matters: frontmatter keys go in first (insertion order), then `scope`/`path` are appended only if absent — so the rendered table shows frontmatter rows first, then scope, then path, matching the spec.

- [ ] **Step 2: Run all agents tests**

Run: `uv run pytest tests/sections/agents/test_section.py -v`

Expected: all tests PASS, including the four `test_format_fm_value_*` tests (Task 1), the updated `test_agents_render_detail` (Task 2), and the three new render tests (Task 3).

- [ ] **Step 3: Run the full test suite**

Run: `uv run pytest`

Expected: all tests PASS. Nothing else in the repo depends on the old header shape, but the full run is the cheap sanity check.

- [ ] **Step 4: Run quality gates**

Run: `uv run poe check`

Expected: lint + format + typecheck all green. If pyright complains about the `dict[str, str]` comprehension (it shouldn't — `_format_fm_value` returns `str`), the fix is to annotate explicitly as shown above.

- [ ] **Step 5: Commit**

```bash
git add claude_textual/sections/agents/section.py
git commit -m "feat(agents): render full YAML frontmatter in detail header"
```

---

## Final verification

Before declaring the feature done:

- [ ] Run `uv run poe check` and paste the output.
- [ ] Run `uv run pytest` and paste the output.
- [ ] Manually open the app: `uv run python -m claude_textual`, navigate to the Agents tab, select an agent that has more than just `description` in its frontmatter (e.g. `model`, `tools`, `color`), and confirm every key/value appears in the header above the rule, with `scope` and `path` last.
