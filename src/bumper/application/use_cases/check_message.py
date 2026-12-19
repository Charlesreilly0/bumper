from pathlib import Path

from bumper.application.ports.release.git_history import GitHistory
from bumper.domain.release.conventional_commit import ConventionalCommit

# Git removes these when rebasing, so they are fine to commit for now.
_TEMPORARY = ("fixup! ", "squash! ", "amend! ")


class CheckMessage:
    """Rejects a commit message that would later stop a release."""

    def __init__(self, history: GitHistory) -> None:
        self._history = history

    def execute(self, repo: Path, message: str) -> None:
        if ConventionalCommit.parse(message) or message.startswith(_TEMPORARY):
            return
        # Releases leave merge commits out, so their messages do not matter.
        if self._history.is_merging(repo):
            return
        header = message.strip().partition("\n")[0]
        raise ValueError(
            f"Not a conventional commit: {header!r}\n"
            "Expected type(scope): description, such as 'fix: handle empty file'."
        )
