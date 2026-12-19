from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bumper.application.ports.config.config_loader import ConfigLoader
from bumper.application.ports.config.config_parser import ConfigParser
from bumper.application.ports.config.lock_updater import LockUpdater
from bumper.application.ports.release.release_repository import ReleaseRepository
from bumper.application.use_cases.apply_version import AppliedVersion, ApplyVersion
from bumper.application.use_cases.write_changelog import WriteChangelog
from bumper.domain.release.release_policy import ReleasePolicy
from bumper.domain.versioning.version import Version


class ReleaseNotReadyError(ValueError):
    """The repository is not in a state to release from."""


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
        loader: ConfigLoader,
        parser: ConfigParser,
        changelog: WriteChangelog,
    ) -> None:
        self._apply = apply
        self._policy = policy
        self._repository = repository
        self._lock = lock
        self._loader = loader
        self._parser = parser
        self._changelog = changelog

    def execute(
        self, repo: Path, config: Path, branches: Sequence[str] | None = None
    ) -> ReleaseResult:
        """Release, from the configured branches unless branches are given."""
        self._check_ready(repo, config, branches)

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
            self._commit(repo, config, tag, result)

        self._repository.create_tag(repo, tag, f"Release {version}")
        return ReleaseResult(tag, committed=result.changed)

    def _check_ready(
        self, repo: Path, config: Path, branches: Sequence[str] | None
    ) -> None:
        if self._repository.is_releasing():
            raise ReleaseNotReadyError("A release is already running")

        if not branches:
            raw_cfg = self._loader.load(config)
            branches = self._parser.parse(raw_cfg, config).release_branches
        current = self._repository.current_branch(repo)
        if current not in branches:
            raise ReleaseNotReadyError(
                f"Releases are made from {', '.join(branches)}, "
                f"not {current or 'a detached HEAD'}"
            )

        if not self._repository.is_clean(repo):
            raise ReleaseNotReadyError("Commit or stash your changes before releasing")

    def _commit(
        self, repo: Path, config: Path, tag: str, result: AppliedVersion[VersionT]
    ) -> None:
        try:
            if self._repository.tag_exists(repo, tag):
                raise ValueError(f"Tag {tag} already exists on another commit")
            self._lock.update(repo)
            self._changelog.execute(repo, config, result)
            self._repository.commit_all(repo, f"chore(release): {result.current}")
        except (OSError, ValueError):
            # The tree was clean before, so this only removes our own edits.
            self._repository.discard_changes(repo)
            raise
