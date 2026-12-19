from pathlib import Path
from typing import Protocol


class GitHistory(Protocol):
    def tags(self, repo: Path) -> list[str]:
        """Return the tags reachable from HEAD."""
        ...

    def is_merging(self, repo: Path) -> bool:
        """Return True while a merge is waiting to be committed."""
        ...

    def commit_messages(self, repo: Path, since: str | None) -> list[str]:
        """Return full messages after the since tag, or all of them if None.

        Merge commits are left out.
        """
        ...

    def web_url(self, repo: Path) -> str | None:
        """Return the repository's address in a browser, if it has a known one."""
        ...
