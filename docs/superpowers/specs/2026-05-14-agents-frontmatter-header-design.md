# Agents: render full YAML frontmatter in detail header

## Goal

In the Agents detail pane, surface every YAML frontmatter key/value in the
header (in file order), followed by `scope` and `path`. No row is duplicated —
`description` appears once, via the frontmatter loop, not as a separate
hardcoded row.

## Motivation

Today the header shows a fixed three-row table: `description`, `scope`, `path`.
Any other frontmatter fields the agent author included (`model`, `tools`,
`color`, etc.) are silently dropped from the detail view. Showing all
frontmatter makes the detail pane a faithful inspector of the file the user is
about to edit.

## Scope

- **In scope:** `claude_textual/sections/agents/section.py` —
  `AgentsSection.render_detail` and a small private value-formatter.
- **In scope:** unit tests in `tests/sections/agents/test_section.py`.
- **Out of scope:** Skills, MCPs, Plugins sections. They keep their current
  three-row headers. If the value-formatter proves useful there later, it can
  be promoted to `shared/`.

## Design

### Header construction

`render_detail` builds the header row dict like this:

1. Start with an empty `dict[str, str]`.
2. For each `(key, value)` in `item.frontmatter.items()` (insertion order —
   YAML parser already returns keys in file order), add `key → format(value)`.
3. Append `"scope" → item.scope.name` only if `"scope"` is not already a key.
4. Append `"path" → str(item.source_path)` only if `"path"` is not already a
   key.
5. Pass the dict to `KeyValueDetail(...).render()` exactly as today.

The collision check in steps 3–4 means a frontmatter key named `scope` or
`path` wins, and the header doesn't show two rows with the same label.

### Value formatter

A private module-level helper in `agents/section.py`:

```python
def _format_fm_value(v: object) -> str:
    if isinstance(v, str):
        return v
    if isinstance(v, list) and all(not isinstance(x, (list, dict)) for x in v):
        return ", ".join(str(x) for x in v)
    return str(v)
```

- `str` → returned as-is.
- `list` of scalars → comma-joined.
- `bool` / `int` / `float` / `None` → `str(v)` (`"True"`, `"3"`, `"None"`).
- Anything else (nested dict, list-of-lists, etc.) → `str(v)`. This is the
  rare-and-ugly fallback; real agent frontmatter is overwhelmingly flat.

`isinstance(v, bool)` is a subclass of `int`, but since we route via `str(v)`
for both cases, the order doesn't matter.

### Edge cases

| Case | Behavior |
|------|----------|
| `frontmatter` is `{}` | Header is just `scope` + `path`. No crash, no blank rows. |
| `frontmatter["scope"]` exists | Frontmatter value wins; the derived `scope` row is skipped. |
| `frontmatter["path"]` exists | Frontmatter value wins; the derived `path` row is skipped. |
| `description` is `None` in the YAML | Renders as `"None"` — a faithful reflection of the file. |
| List containing a nested list/dict | Falls through to `str(v)` (Python repr). Acceptable; real agents don't do this. |

### What does NOT change

- `Agent` model — `frontmatter: dict` is already there and already populated by
  `discovery._load_one`.
- `KeyValueDetail` — still used unchanged.
- `edit_path`, `discover`, section identity (`name` / `tab_id` / `hotkey`).
- ErrorItem rendering path.

## Testing

Modify `tests/sections/agents/test_section.py::test_agents_render_detail` and
add new cases:

1. **Update the existing test.** Today it builds an Agent with
   `description="..."` but `frontmatter={}`. Under the new design the
   description is rendered from the frontmatter dict, not from the Agent's
   `description` attribute. Move the description into the `frontmatter` dict
   (matching how `discovery._load_one` actually populates real Agents). The
   existing assertions (`description in text`, `path in text`, `body text in
   text`) then keep passing for the right reason.
2. **Rich frontmatter.** Build an `Agent` whose `frontmatter` has
   `description`, `model: "opus"`, `tools: ["Read", "Grep", "Glob"]`,
   `color: "blue"`. Assert each value appears in the rendered text, including
   `"Read, Grep, Glob"` (joined, not Python list repr).
3. **Empty frontmatter.** `frontmatter={}` still renders without error and
   still shows `scope` and `path`. (Description happens to be absent from the
   header in this synthetic case — that's fine; real Agents always have
   description in the frontmatter dict if it's set.)
4. **Key collision.** `frontmatter={"scope": "from-yaml"}` results in exactly
   one `scope:` row, and its value is `"from-yaml"`, not the enum name.

## Quality gates

`uv run poe check` and `uv run pytest` must pass before the change is
considered done.
