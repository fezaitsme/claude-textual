# claude-textual — Design

A Textual TUI that gives at-a-glance insight into Claude Code's local state: installed Skills, Agents, Plugins, and MCP servers — both global (`~/.claude/`) and project-local (`<cwd>/.claude/`).

## Goals

- Browse Skills, Agents, Plugins, and MCPs in one tool, distinguishing global / project-local / plugin-contributed sources.
- Read-only viewing in v1, with one mutation: press `e` to open the underlying file in `$EDITOR`.
- Extensible: adding a fifth, sixth, or tenth section is a folder copy with no edits to central code.
- Familiar to lazygit / vim users: hjkl navigation, hotkey-per-section, suspendable editor flow.

## Non-goals (v1)

- Enabling/disabling, installing, or uninstalling anything from inside the TUI.
- A daemon, background watcher, or filesystem notifications. Refresh is on-demand (`r`).
- Cross-tab features (global search, unified refresh). Designed-around but not built.

## Inputs

| Source | Where | Used for |
|---|---|---|
| `~/.claude/skills/<name>/SKILL.md` | global skills | Skills tab (G) |
| `<cwd>/.claude/skills/<name>/SKILL.md` | project skills | Skills tab (L) |
| `<plugin-path>/skills/<name>/SKILL.md` | plugin-contributed skills | Skills tab (P) |
| `~/.claude/agents/*.md` | global agents | Agents tab (G) |
| `<cwd>/.claude/agents/*.md` | project agents | Agents tab (L) |
| `~/.claude/plugins/installed_plugins.json` | plugin index | Plugins tab |
| Each plugin's `package.json` / install path | metadata + contribution counts | Plugins tab |
| `~/.claude.json` (`mcpServers`, `enabledMcpjsonServers`, `disabledMcpjsonServers`) | user + per-project MCPs | MCPs tab (U / P) |
| `<cwd>/.mcp.json` | project-local MCP definitions | MCPs tab (L) |

Project scope is resolved from `$PWD` at launch (walk up to the first `.claude/` directory).

## Architecture

Vertical-slice layout with a `Section` protocol and auto-registration.

```
claude_textual/
  __main__.py                 # `python -m claude_textual`
  app.py                      # ClaudeTextualApp(App); auto-discovers sections
  shared/
    section.py                # Section protocol, Item base, Scope enum
    paths.py                  # ~/.claude, project .claude, .claude.json, .mcp.json
    detail_widgets.py         # MarkdownDetail, KeyValueDetail (reusable)
    style.tcss                # shared stylesheet
  sections/
    __init__.py               # iter_modules() target for auto-registration
    skills/
      __init__.py             # exports SECTION = SkillsSection()
      section.py              # SkillsSection implementing Section protocol
      discovery.py            # load_skills() -> list[Skill]
      model.py                # @dataclass Skill(Item)
    agents/   {same shape}
    plugins/  {same shape}
    mcps/     {same shape}
tests/
  conftest.py
  shared/
    test_paths.py
    test_section_registry.py
  sections/
    skills/test_discovery.py
    skills/test_section.py
    agents/test_discovery.py
    agents/test_section.py
    plugins/test_discovery.py
    plugins/test_section.py
    mcps/test_discovery.py
    mcps/test_section.py
  test_edit_flow.py
```

### The `Section` protocol

```python
class Section(Protocol):
    name: str                                    # tab label, e.g. "Skills"
    tab_id: str                                  # stable id, e.g. "skills"
    hotkey: str                                  # "1", "2", ...
    def discover(self) -> Sequence[Item]: ...
    def render_detail(self, item: Item) -> RenderableType: ...
    def edit_path(self, item: Item) -> Path | None: ...
```

`Item` is the shared base:

```python
@dataclass
class Item:
    name: str
    scope: Scope
    source_path: Path
    @property
    def display_prefix(self) -> str: ...   # "G" | "L" | "P" | "U" | "!"
```

### Auto-registration

`app.py` does:

```python
sections = [
    importlib.import_module(f"claude_textual.sections.{m.name}").SECTION
    for m in pkgutil.iter_modules(sections_pkg.__path__)
]
sections.sort(key=lambda s: s.hotkey)
```

A new section = one new folder under `sections/` exporting a `SECTION` constant. No edits to `app.py`.

### UI shape — `TabbedContent` (one list per tab)

Top tab bar with the four sections. Each `TabPane` contains a generic `SectionPane` widget that wraps any `Section`: ListView on the left, detail pane on the right.

```
┌─ claude-textual ─────────────────────────────────────────────────────────┐
│ [Skills (16)]  Agents (2)   Plugins (3)   MCPs (4)                       │
├──────────────────────────────────────────────────────────────────────────┤
│ ┌─ Skills ─────────────┬─ textual-tui [GLOBAL] ────────────────────────┐ │
│ │ G  graphify          │ description: Builds modern, interactive TUIs… │ │
│ │ G  grill-me          │ path:        ~/.claude/skills/textual-tui     │ │
│ │ G ▶textual-tui       │ ────────────────────────────────────────────── │ │
│ │ G  tdd-python        │ # Textual TUI                                  │ │
│ │ L  my-project-skill  │ You build Python TUIs with Textual…           │ │
│ │ P  brainstorming     │                                                │ │
│ └──────────────────────┴────────────────────────────────────────────────┘ │
│ h/l switch tab │ j/k move │ enter focus detail │ e edit │ / filter │ ?   │
└──────────────────────────────────────────────────────────────────────────┘
```

## Per-section behavior

**Skills.** Scans `~/.claude/skills/*/SKILL.md` (Global), `<cwd>/.claude/skills/*/SKILL.md` (Local), and each installed plugin's `skills/*/SKILL.md` (Plugin). Frontmatter is YAML between leading `---` fences (the standard Claude Code skill format). Item carries: name, scope, source path, parsed frontmatter dict, raw body. Detail = key/value header (`description`, `scope`, `path`) + rendered markdown body. `edit_path` returns `SKILL.md`.

**Agents.** Scans `~/.claude/agents/*.md` and `<cwd>/.claude/agents/*.md`. Same shape as Skills minus the directory layer. Detail shows frontmatter + body. `edit_path` returns the agent's `.md` file.

**Plugins.** Reads `~/.claude/plugins/installed_plugins.json`, cross-references each install path's `package.json` / `plugin.json` and counts what each plugin contributes (skills, agents, commands, hooks, MCPs). Detail shows: marketplace, version, install path, install date, contribution breakdown. `edit_path` returns `None` (plugins are installed, not edited).

**MCPs.** Reads `~/.claude.json` (user-scope `mcpServers` plus per-project blocks keyed by cwd) and `<cwd>/.mcp.json` if present. Item carries: name, scope (User/Project/Plugin), transport (stdio/sse/http), command/args/env, enabled flag (resolved from `enabledMcpjsonServers`/`disabledMcpjsonServers`). Detail shows command, env (every value rendered as `******` — we don't try to detect which are secrets), source-file path. `edit_path` returns the source JSON file.

## Keybindings

Owned by `App` unless noted.

| Key | Action |
|---|---|
| `j` / `k` | down / up in focused list *(SectionPane)* |
| `g` / `G` | top / bottom of list *(SectionPane)* |
| `ctrl+d` / `ctrl+u` | half-page down / up *(SectionPane)* |
| `h` / `l` | previous / next tab when list is focused; `h` in the detail pane returns focus to the list instead of switching tabs |
| `1`–`9` | jump to tab by `Section.hotkey` |
| `enter` | focus detail pane (so `j`/`k` scroll markdown) |
| `esc` | return focus to list |
| `e` | open focused item's `edit_path` in `$EDITOR` |
| `r` | refresh current section |
| `/` | filter current list (incremental) |
| `?` | show keymap modal |
| `q` | quit |

## Data flow

**Startup.** `app.py` auto-discovers sections, builds `TabbedContent` with empty `SectionPane`s, activates the first tab, and triggers that section's `discover()` in a worker. Other tabs stay empty until visited.

**Tab activation.** First time a tab is activated, its `SectionPane` runs `section.discover()` as a `@work(thread=True)` worker. While running, a `LoadingIndicator` shows. On completion, items are bound to the `ListView` and item 0 is highlighted (which triggers `render_detail`). Subsequent activations are instant — items are cached on the pane.

**Selection change (`j`/`k`).** `ListView.Highlighted` fires; `SectionPane` calls `section.render_detail(item)` synchronously and swaps the result into the detail container. No I/O — data is already in memory.

**Edit (`e`).** `App` reads `section.edit_path(focused_item)`. If `None`, flash a footer message. Otherwise `app.suspend()` → `subprocess.run([editor, path])` → resume → refresh current tab.

**Refresh (`r`).** Discard the section's cached items, re-run `discover()` in a worker, re-highlight the same item by name if still present (else index 0).

**Filter (`/`).** Footer input filters in-memory items by substring match against `name` and frontmatter `description`. No re-discovery.

**State ownership.**
- Items: each `SectionPane` owns its cache.
- Focused item: `ListView`'s reactive.
- Active tab: `TabbedContent`'s reactive.
- No global `AppState`.

## Error handling

Principle: one bad source must never break the rest of the TUI.

**Discovery.** Never raises. Per-item parse failures yield an `ErrorItem` (subclass of `Item`, `display_prefix = "!"`, `name = source path`). `render_detail` on an `ErrorItem` shows exception type, message, and traceback. A whole-source failure (e.g. unreadable directory) becomes a single `ErrorItem` at the top of the list.

**Paths.** `shared/paths.py` returns `Path` objects that may not exist. Never raises. Callers handle missing.

**Rendering.** `render_detail` is a pure function of an in-memory `Item`. If it raises, that's a programmer bug — Textual's standard error screen is acceptable.

**App-level actions.** Wrapped to show a `Notification` toast on failure:
- `e` with no `$EDITOR` set → "Set $EDITOR (or $VISUAL) to edit files."
- `e` on item where `edit_path` returns `None` → "This item is not editable."
- `e` editor returns non-zero → "$EDITOR exited with status N." Refresh anyway.
- `r` worker fails outright → notify and keep the stale list.

**Deliberately not handled.** Concurrent edits while the TUI runs (recovery is `r`). Unicode/encoding errors (surface as `ErrorItem`s). Schema migrations in `~/.claude.json` (future-us problem).

## Testing

Layered, lowest-cost first:

1. **Discovery tests** (most code under test) — pure Python, no Textual. Build a fake filesystem with `tmp_path`, monkeypatch `paths.user_claude_dir` / `paths.project_claude_dir`, assert the items returned by `discover()`. Happy path + missing source + malformed YAML/JSON + broken plugin install path per section.

2. **Section-protocol conformance test** — parametrized over every registered section. Asserts `name`/`tab_id`/`hotkey` are non-empty; hotkeys/tab_ids are unique across the registry; `discover()` returns a `Sequence[Item]`; `render_detail(item)` returns a renderable; `edit_path(item)` returns `Path | None`. Adding a new section gets covered automatically.

3. **Pilot-driven UI smoke tests** — one or two `App.run_test()` pilots per section: switch to the tab, wait for the worker, press `j` a few times, assert detail content updates. Plus a pilot that proves `ErrorItem` renders.

4. **Edit-flow test** — monkeypatches `app.suspend()` and `subprocess.run`, presses `e`, asserts the right path was passed to `$EDITOR` and that a refresh follows on return.

Deliberately skipped: snapshot/pixel tests, end-to-end against the developer's real `~/.claude`, performance tests.

### Test layout

```
tests/
  conftest.py                          # `fake_world` fixture: tmp_path tree
  shared/
    test_paths.py
    test_section_registry.py
  sections/
    skills/test_discovery.py
    skills/test_section.py             # pilot
    agents/test_discovery.py
    agents/test_section.py
    plugins/test_discovery.py
    plugins/test_section.py
    mcps/test_discovery.py
    mcps/test_section.py
  test_edit_flow.py
```

Implementation order per section: discovery tests → discovery code → protocol conformance passes → render_detail → pilot smoke → edit-flow integration.

## Open questions left for implementation

None blocking. Decisions deferred:
- Exact rendered-markdown styling — adopt Textual `Markdown` defaults; revisit if unreadable.
- Filter scope (substring vs. fuzzy) — start with substring; upgrade if it feels weak.
