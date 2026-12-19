from pathlib import Path
from typing import Protocol


class GitHistory(Protocol):
    def tags(self, repo: Path) -> list[str]:
        """Return the tags reachable from HEAD."""
        ...

    def commit_messages(self, repo: Path, since: str | None) -> list[str]:
        """Return full messages after the since tag, or all of them if None.

        Merge commits are left out.
        """
        ...
