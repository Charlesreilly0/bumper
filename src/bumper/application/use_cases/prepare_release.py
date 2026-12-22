from pathlib import Path
from typing import Any

from bumper.application.ports.config.lock_updater import LockUpdater
from bumper.application.ports.release.release_repository import ReleaseRepository
from bumper.application.use_cases.apply_version import AppliedVersion, ApplyVersion
from bumper.application.use_cases.write_changelog import WriteChangelog
from bumper.domain.release.release_policy import ReleasePolicy
from bumper.domain.versioning.version import Version


class PrepareRelease[VersionT: Version[Any]]:
    """Makes the changes for a release, without committing them."""

    def __init__(
        self,
        apply: ApplyVersion[VersionT],
        policy: ReleasePolicy[VersionT],
        repository: ReleaseRepository,
        lock: LockUpdater,
        changelog: WriteChangelog,
    ) -> None:
        self._apply = apply
        self._policy = policy
        self._repository = repository
        self._lock = lock
        self._changelog = changelog

    def execute(self, repo: Path, config: Path) -> AppliedVersion[VersionT]:
        result = self._apply.execute(repo, config)
        if result.changed:
            tag = self._policy.tag_for(result.current)
            if self._repository.tag_exists(repo, tag):
                raise ValueError(f"Tag {tag} already exists on another commit")
            self._lock.update(repo)
            self._changelog.execute(repo, config, result)
        return result
