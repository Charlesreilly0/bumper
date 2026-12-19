from pathlib import Path

from bumper.application.ports.config.config_loader import ConfigLoader
from bumper.application.ports.config.config_parser import ConfigParser
from bumper.application.use_cases.write_changelog import CHANGELOG
from bumper.domain.release.changelog import release_notes


class ReadReleaseNotes:
    """Finds what the changelog says about a version."""

    def __init__(self, loader: ConfigLoader, parser: ConfigParser) -> None:
        self._loader = loader
        self._parser = parser

    def execute(
        self, repo: Path, config: Path, version: str | None = None
    ) -> str | None:
        """Return the notes for a version, by default the config file's."""
        if version is None:
            version = self._parser.parse(self._loader.load(config), config).version
        try:
            changelog = self._loader.load(repo / CHANGELOG)
        except FileNotFoundError:
            return None
        return release_notes(changelog, version.removeprefix("v"))
