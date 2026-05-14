"""Parse the standard `---\nyaml\n---\nbody` skill/agent file format."""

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
