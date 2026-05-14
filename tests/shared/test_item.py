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
