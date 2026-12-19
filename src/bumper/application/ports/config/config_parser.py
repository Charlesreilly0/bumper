from pathlib import Path
from typing import Protocol

from bumper.domain.config.pyproject_toml import PyProjectToml


class ConfigParser(Protocol):
    def parse(self, raw_cfg: str, path: Path) -> PyProjectToml: ...

    def ignored_commits(self, raw_cfg: str, path: Path) -> tuple[str, ...]:
        """Return the hashes, or their beginnings, of commits to leave out."""
        ...

    def with_version(self, raw_cfg: str, version: str) -> str:
        """Return raw_cfg with only the version changed."""
        ...
