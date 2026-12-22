from pathlib import Path

from bumper.application.config_reader import ConfigReader
from bumper.application.ports.config.config_loader import ConfigLoader
from bumper.application.use_cases.write_changelog import CHANGELOG
from bumper.domain.release.changelog import release_notes


class ReadReleaseNotes:
    """Finds what the changelog says about a version."""

    def __init__(self, loader: ConfigLoader, reader: ConfigReader) -> None:
        self._loader = loader
        self._reader = reader

    def execute(self, repo: Path, version: str | None = None) -> str | None:
        """Return the notes for a version, by default the config file's."""
        if version is None:
            version = self._reader.read(repo).version
        try:
            changelog = self._loader.load(repo / CHANGELOG)
        except FileNotFoundError:
            return None
        return release_notes(changelog, version.removeprefix("v"))
