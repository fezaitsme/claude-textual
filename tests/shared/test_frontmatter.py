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
