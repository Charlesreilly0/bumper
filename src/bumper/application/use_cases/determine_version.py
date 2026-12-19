from pathlib import Path
from typing import Any

from bumper.application.ports.release.git_history import GitHistory
from bumper.domain.release.conventional_commit import ConventionalCommit
from bumper.domain.release.release_policy import ReleasePolicy
from bumper.domain.versioning.version import Version


class DetermineVersion[VersionT: Version[Any]]:
    def __init__(self, history: GitHistory, policy: ReleasePolicy[VersionT]) -> None:
        self._history = history
        self._policy = policy

    def execute(self, repo: Path) -> VersionT:
        release = self._policy.latest_release(self._history.tags(repo))
        tag, current = release or (None, self._policy.initial_version)
        messages = self._history.commit_messages(repo, since=tag)
        commits = filter(None, map(ConventionalCommit.parse, messages))
        return self._policy.next_version(current, commits)
