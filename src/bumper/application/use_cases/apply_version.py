from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bumper.application.config_reader import CONFIG
from bumper.application.ports.config.config_loader import ConfigLoader
from bumper.application.ports.config.config_parser import ConfigParser
from bumper.application.ports.config.config_writer import ConfigWriter
from bumper.application.use_cases.determine_version import DetermineVersion
from bumper.domain.release.conventional_commit import ConventionalCommit
from bumper.domain.release.release_policy import ReleasePolicy
from bumper.domain.versioning.version import Version


@dataclass(frozen=True)
class AppliedVersion[VersionT: Version[Any]]:
    previous: VersionT
    current: VersionT
    commits: tuple[ConventionalCommit, ...] = ()  # What changed it.

    @property
    def changed(self) -> bool:
        return self.previous != self.current


class ApplyVersion[VersionT: Version[Any]]:
    """Writes the version that git history implies into the config file."""

    def __init__(
        self,
        determine: DetermineVersion[VersionT],
        policy: ReleasePolicy[VersionT],
        loader: ConfigLoader,
        parser: ConfigParser,
        writer: ConfigWriter,
    ) -> None:
        self._determine = determine
        self._policy = policy
        self._loader = loader
        self._parser = parser
        self._writer = writer

    def execute(self, repo: Path) -> AppliedVersion[VersionT]:
        config = repo / CONFIG
        raw_cfg = self._loader.load(config)
        current = self._policy.parse_version(
            self._parser.parse(raw_cfg, config).version
        )
        release = self._determine.execute(repo)
        proposed = release.version

        if self._policy.is_older(proposed, current):
            raise ValueError(
                f"Git history gives {proposed}, which is lower than {current} "
                f"in {config}. Is a release tag missing?"
            )
        if not self._policy.is_older(current, proposed):
            return AppliedVersion(current, current)

        self._writer.write(config, self._parser.with_version(raw_cfg, str(proposed)))
        return AppliedVersion(current, proposed, release.commits)
