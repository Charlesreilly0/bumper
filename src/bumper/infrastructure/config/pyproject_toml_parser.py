import re
import tomllib
from pathlib import Path
from typing import Any

from bumper.domain.config.pyproject_toml import PyProjectToml

# Labels under [project.urls] that name the source repository, compared without
# case, spaces or punctuation.
_REPOSITORY_LABELS = ("repository", "source", "sourcecode", "github")
_COMMIT_HASH = re.compile(r"[0-9a-fA-F]{7,64}")
# The version line inside the [project] table, before the next table starts.
_PROJECT_VERSION = re.compile(
    r"""
    (?P<before>
        ^\[project\][ \t]*(?:\#.*)?\r?\n
        (?:(?![ \t]*\[).*\n)*?
        [ \t]*version[ \t]*=[ \t]*(?P<quote>["'])
    )
    [^"'\r\n]*
    (?P=quote)
    """,
    re.MULTILINE | re.VERBOSE,
)


def _settings(content: dict[str, Any]) -> dict[str, Any]:
    """The [tool.bumper] table."""
    settings: dict[str, Any] = content.get("tool", {}).get("bumper", {})
    return settings


class PyProjectTomlParser:
    """Parses pyproject.toml text. Implements the ConfigParser port."""

    def parse(self, raw_cfg: str, path: Path) -> PyProjectToml:
        content = tomllib.loads(raw_cfg)
        version = content.get("project", {}).get("version")
        if not isinstance(version, str):
            raise ValueError(f"{path} has no [project] version")  # noqa: TRY004
        return PyProjectToml(
            version=version,
            release_branches=self._release_branches(content, path),
            changelog=self._changelog(content, path),
            repository_url=self._repository_url(content),
        )

    @staticmethod
    def _changelog(content: dict[str, Any], path: Path) -> bool:
        enabled = _settings(content).get("changelog", True)
        if not isinstance(enabled, bool):
            raise ValueError(f"{path}: [tool.bumper] changelog must be true or false")  # noqa: TRY004
        return enabled

    @staticmethod
    def _release_branches(content: dict[str, Any], path: Path) -> tuple[str, ...]:
        branches = _settings(content).get("release-branches", ["main"])
        if not (
            isinstance(branches, list)
            and branches
            and all(isinstance(branch, str) and branch for branch in branches)
        ):
            raise ValueError(
                f"{path}: [tool.bumper] release-branches must be a list of names"
            )
        return tuple(branches)

    @staticmethod
    def _repository_url(content: dict[str, Any]) -> str | None:
        urls = content.get("project", {}).get("urls", {})
        labelled = {
            re.sub(r"[\W_]", "", label).lower(): url for label, url in urls.items()
        }
        for label in _REPOSITORY_LABELS:
            if isinstance(url := labelled.get(label), str):
                return url
        return None

    def ignored_commits(self, raw_cfg: str, path: Path) -> tuple[str, ...]:
        hashes = _settings(tomllib.loads(raw_cfg)).get("ignore-commits", [])
        if not (
            isinstance(hashes, list)
            and all(
                isinstance(sha, str) and _COMMIT_HASH.fullmatch(sha) for sha in hashes
            )
        ):
            raise ValueError(
                f"{path}: [tool.bumper] ignore-commits must be a list of commit "
                "hashes, each at least 7 characters"
            )
        return tuple(sha.lower() for sha in hashes)

    def with_version(self, raw_cfg: str, version: str) -> str:
        # Edit the text in place so comments and formatting survive.
        updated, count = _PROJECT_VERSION.subn(
            lambda m: f"{m['before']}{version}{m['quote']}", raw_cfg, count=1
        )
        expected = tomllib.loads(raw_cfg)
        expected.get("project", {})["version"] = version
        if count != 1 or tomllib.loads(updated) != expected:
            raise ValueError("Could not safely update the [project] version")
        return updated
