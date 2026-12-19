from dataclasses import dataclass

from bumper.domain.config.config_file import ConfigFile


@dataclass
class PyProjectToml(ConfigFile):
    """Represents a pyproject.toml file as described in PEP 518."""

    version: str
    release_branches: tuple[str, ...] = ("main",)
    changelog: bool = True
    repository_url: str | None = None
