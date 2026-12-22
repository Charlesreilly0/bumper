from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bumper.application.config_reader import ConfigReader
from bumper.application.ports.release.release_repository import ReleaseRepository
from bumper.application.use_cases.prepare_release import PrepareRelease
from bumper.application.use_cases.tag_release import TagRelease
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
        prepare: PrepareRelease[VersionT],
        tagger: TagRelease[VersionT],
        repository: ReleaseRepository,
        config: ConfigReader,
    ) -> None:
        self._prepare = prepare
        self._tagger = tagger
        self._repository = repository
        self._config = config

    def execute(
        self, repo: Path, config: Path, branches: Sequence[str] | None = None
    ) -> ReleaseResult:
        """Release, from the configured branches unless branches are given."""
        self._check_ready(repo, config, branches)
        try:
            prepared = self._prepare.execute(repo, config)
            if prepared.changed:
                self._repository.commit_all(repo, f"chore(release): {prepared.current}")
        except (OSError, ValueError):
            # The tree was clean before, so this only removes our own edits.
            self._repository.discard_changes(repo)
            raise
        tag = self._tagger.execute(repo, config)
        return ReleaseResult(tag, committed=prepared.changed)

    def _check_ready(
        self, repo: Path, config: Path, branches: Sequence[str] | None
    ) -> None:
        if self._repository.is_releasing():
            raise ReleaseNotReadyError("A release is already running")

        if not branches:
            branches = self._config.read(config).release_branches
        current = self._repository.current_branch(repo)
        if current not in branches:
            raise ReleaseNotReadyError(
                f"Releases are made from {', '.join(branches)}, "
                f"not {current or 'a detached HEAD'}"
            )

        if not self._repository.is_clean(repo):
            raise ReleaseNotReadyError("Commit or stash your changes before releasing")
