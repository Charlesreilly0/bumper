from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bumper.application.ports.config.lock_updater import LockUpdater
from bumper.application.ports.release.release_repository import ReleaseRepository
from bumper.application.use_cases.apply_version import ApplyVersion
from bumper.domain.release.release_policy import ReleasePolicy
from bumper.domain.versioning.version import Version


@dataclass(frozen=True)
class ReleaseResult:
    tag: str | None  # None when there was nothing to release.
    committed: bool = False


class Release[VersionT: Version[Any]]:
    """Writes, commits and tags the version that git history implies."""

    def __init__(
        self,
        apply: ApplyVersion[VersionT],
        policy: ReleasePolicy[VersionT],
        repository: ReleaseRepository,
        lock: LockUpdater,
    ) -> None:
        self._apply = apply
        self._policy = policy
        self._repository = repository
        self._lock = lock

    def execute(self, repo: Path, config: Path, branch: str) -> ReleaseResult:
        current_branch = self._repository.current_branch(repo)
        if current_branch != branch:
            raise ValueError(
                f"Releases are made from {branch}, "
                f"not {current_branch or 'a detached HEAD'}"
            )
        if not self._repository.is_clean(repo):
            raise ValueError("Commit or stash your changes before releasing")

        result = self._apply.execute(repo, config)
        version = result.current
        tag = self._policy.tag_for(version)

        if not result.changed:
            # A first release can already have the right version but no tag.
            if version == self._policy.initial_version:
                return ReleaseResult(None)
            if self._repository.tag_exists(repo, tag):
                return ReleaseResult(None)
        else:
            self._commit(repo, tag, f"chore(release): {version}")

        self._repository.create_tag(repo, tag, f"Release {version}")
        return ReleaseResult(tag, committed=result.changed)

    def _commit(self, repo: Path, tag: str, message: str) -> None:
        try:
            if self._repository.tag_exists(repo, tag):
                raise ValueError(f"Tag {tag} already exists on another commit")
            self._lock.update(repo)
            self._repository.commit_all(repo, message)
        except OSError, ValueError:
            # The tree was clean before, so this only removes our own edits.
            self._repository.discard_changes(repo)
            raise
