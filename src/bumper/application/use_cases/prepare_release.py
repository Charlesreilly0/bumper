from pathlib import Path
from typing import Any

from bumper.application.ports.config.lock_updater import LockUpdater
from bumper.application.use_cases.apply_version import AppliedVersion, ApplyVersion
from bumper.application.use_cases.write_changelog import WriteChangelog
from bumper.domain.versioning.version import Version


class PrepareRelease[VersionT: Version[Any]]:
    """Makes the changes for a release pull request, without committing them."""

    def __init__(
        self,
        apply: ApplyVersion[VersionT],
        lock: LockUpdater,
        changelog: WriteChangelog,
    ) -> None:
        self._apply = apply
        self._lock = lock
        self._changelog = changelog

    def execute(self, repo: Path, config: Path) -> AppliedVersion[VersionT]:
        result = self._apply.execute(repo, config)
        if result.changed:
            self._lock.update(repo)
            self._changelog.execute(repo, config, result)
        return result
