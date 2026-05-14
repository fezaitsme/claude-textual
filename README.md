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

## Dev tasks

    uv run poe lint         # ruff check
    uv run poe lint-fix     # ruff check --fix
    uv run poe format       # ruff format
    uv run poe typecheck    # pyright
    uv run poe check        # all of the above
