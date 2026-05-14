"""`python -m claude_textual` entry point."""

from claude_textual.app import ClaudeTextualApp


def main() -> None:
    ClaudeTextualApp().run()


if __name__ == "__main__":
    main()
