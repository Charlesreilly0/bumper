from dataclasses import dataclass


@dataclass
class PyProjectToml:
    """The settings bumper reads from a pyproject.toml file."""

    version: str
    release_branches: tuple[str, ...] = ("main",)
    changelog: bool = True
    repository_url: str | None = None
