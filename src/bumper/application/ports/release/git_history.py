from pathlib import Path
from typing import Protocol

from bumper.domain.release.commit import Commit


class GitHistory(Protocol):
    def tags(self, repo: Path) -> list[str]:
        """Return the tags reachable from HEAD."""
        ...

    def is_merging(self, repo: Path) -> bool:
        """Return True while a merge is waiting to be committed."""
        ...

    def commits(self, repo: Path, since: str | None) -> list[Commit]:
        """Return full messages after the since tag, or all of them if None.

        Merge commits are left out.
        """
        ...

    def remote_url(self, repo: Path) -> str | None:
        """Return the address of the origin remote, if there is one."""
        ...
