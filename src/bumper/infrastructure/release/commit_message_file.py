from pathlib import Path

# Git cuts everything below this line, which "git commit --verbose" adds.
_SCISSORS = "# ------------------------ >8 ------------------------"


def read_commit_message(path: Path) -> str:
    """Read the message git passes to a commit-msg hook, without comments."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.partition(_SCISSORS)[0].splitlines()
    return "\n".join(line for line in lines if not line.startswith("#")).strip()
