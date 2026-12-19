from pathlib import Path
from typing import Any

from bumper.application.ports.config.config_loader import ConfigLoader
from bumper.application.ports.config.config_parser import ConfigParser
from bumper.application.ports.release.release_repository import ReleaseRepository
from bumper.domain.release.release_policy import ReleasePolicy
from bumper.domain.versioning.version import Version


class TagRelease[VersionT: Version[Any]]:
    """Tags the current commit if the config file's version has no tag yet."""

    def __init__(
        self,
        policy: ReleasePolicy[VersionT],
        repository: ReleaseRepository,
        loader: ConfigLoader,
        parser: ConfigParser,
    ) -> None:
        self._policy = policy
        self._repository = repository
        self._loader = loader
        self._parser = parser

    def execute(self, repo: Path, config: Path) -> str | None:
        """Return the new tag, or None if there was nothing to tag."""
        raw_cfg = self._loader.load(config)
        version = self._policy.parse_version(
            self._parser.parse(raw_cfg, config).version
        )
        tag = self._policy.tag_for(version)
        if version == self._policy.initial_version:
            return None
        if self._repository.tag_exists(repo, tag):
            return None
        self._repository.create_tag(repo, tag, f"Release {version}")
        return tag
