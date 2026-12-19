import os
from pathlib import Path

from bumper.infrastructure.release.git_command import run_git

_RELEASING = "BUMPER_RELEASING"


class GitCliRepository:
    """Changes a repository with git. Implements the ReleaseRepository port."""

    def current_branch(self, repo: Path) -> str:
        return run_git(repo, "branch", "--show-current").strip()

    def is_releasing(self) -> bool:
        return _RELEASING in os.environ

    def is_clean(self, repo: Path) -> bool:
        return not run_git(repo, "status", "--porcelain").strip()

    def tag_exists(self, repo: Path, tag: str) -> bool:
        return bool(run_git(repo, "tag", "--list", tag).strip())

    def commit_all(self, repo: Path, message: str) -> None:
        # Includes a new changelog. The tree was clean, so these are all ours.
        run_git(repo, "add", "--all")
        # Git hands this on to the hooks that the commit runs.
        run_git(repo, "commit", "--message", message, env={_RELEASING: "1"})

    def discard_changes(self, repo: Path) -> None:
        run_git(repo, "restore", "--staged", "--worktree", "--", ":/")

    def create_tag(self, repo: Path, tag: str, message: str) -> None:
        # Annotated, so that git push --follow-tags sends it.
        run_git(repo, "tag", "--annotate", tag, "--message", message)
