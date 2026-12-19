from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

from bumper.application.ports.config.config_loader import ConfigLoader
from bumper.application.ports.config.config_parser import ConfigParser
from bumper.application.ports.config.config_writer import ConfigWriter
from bumper.application.ports.release.git_history import GitHistory
from bumper.application.use_cases.apply_version import AppliedVersion
from bumper.domain.hosting.repository_host_factory import repository_host
from bumper.domain.release.changelog import add_section, changelog_section
from bumper.domain.versioning.version import Version

CHANGELOG = "CHANGELOG.md"


class WriteChangelog:
    """Adds the new version to the changelog, unless the project turns it off."""

    def __init__(
        self,
        loader: ConfigLoader,
        parser: ConfigParser,
        writer: ConfigWriter,
        history: GitHistory,
        today: Callable[[], date] = date.today,
    ) -> None:
        self._loader = loader
        self._parser = parser
        self._writer = writer
        self._history = history
        self._today = today

    def execute[VersionT: Version[Any]](
        self, repo: Path, config: Path, release: AppliedVersion[VersionT]
    ) -> None:
        settings = self._parser.parse(self._loader.load(config), config)
        if not settings.changelog:
            return
        address = settings.repository_url or self._history.remote_url(repo)
        path = repo / CHANGELOG
        try:
            changelog = self._loader.load(path)
        except FileNotFoundError:
            changelog = ""
        section = changelog_section(
            str(release.current),
            self._today(),
            release.commits,
            repository_host(address) if address else None,
        )
        self._writer.write(path, add_section(changelog, section))
