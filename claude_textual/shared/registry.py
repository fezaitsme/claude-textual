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
        mod = importlib.import_module(f"claude_textual.sections.{module_info.name}")
        section = getattr(mod, "SECTION", None)
        if section is None:
            continue
        discovered.append(section)
    discovered.sort(key=lambda s: s.hotkey)
    return discovered
