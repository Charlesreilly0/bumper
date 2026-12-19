from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bumper.application.ports.release.git_history import GitHistory
from bumper.domain.release.conventional_commit import ConventionalCommit
from bumper.domain.release.release_policy import ReleasePolicy
from bumper.domain.versioning.version import Version


@dataclass(frozen=True)
class ProposedRelease[VersionT: Version[Any]]:
    version: VersionT
    commits: tuple[ConventionalCommit, ...]  # Those since the latest release.


class DetermineVersion[VersionT: Version[Any]]:
    def __init__(self, history: GitHistory, policy: ReleasePolicy[VersionT]) -> None:
        self._history = history
        self._policy = policy

    def execute(self, repo: Path) -> ProposedRelease[VersionT]:
        release = self._policy.latest_release(self._history.tags(repo))
        tag, current = release or (None, self._policy.initial_version)
        messages = self._history.commit_messages(repo, since=tag)
        commits = self._parse(messages)
        version = self._policy.next_version(current, commits)
        return ProposedRelease(version, tuple(commits))

    @staticmethod
    def _parse(messages: list[str]) -> list[ConventionalCommit]:
        """Parse every message, since skipping one could hide a real change."""
        commits, invalid = [], []
        for message in messages:
            commit = ConventionalCommit.parse(message)
            if commit is None:
                invalid.append(message.strip().partition("\n")[0])
            else:
                commits.append(commit)

        if invalid:
            listed = "".join(f"\n  {header}" for header in invalid)
            raise ValueError(
                f"These commits are not conventional commits:{listed}\n"
                "Reword them, or tag a release that includes them."
            )
        return commits
