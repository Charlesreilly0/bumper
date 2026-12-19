from pathlib import Path
from typing import Protocol


class ReleaseRepository(Protocol):
    def current_branch(self, repo: Path) -> str:
        """Return the branch name, or an empty string if HEAD is detached."""
        ...

    def is_releasing(self) -> bool:
        """Return True inside a release, such as in a hook its commit set off."""
        ...

    def is_clean(self, repo: Path) -> bool: ...

    def tag_exists(self, repo: Path, tag: str) -> bool: ...

    def commit_all(self, repo: Path, message: str) -> None:
        """Commit every change to tracked files."""
        ...

    def discard_changes(self, repo: Path) -> None:
        """Put tracked files back as they were in the last commit."""
        ...

    def create_tag(self, repo: Path, tag: str, message: str) -> None: ...
