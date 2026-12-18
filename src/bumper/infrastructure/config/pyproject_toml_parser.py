import re
import tomllib
from pathlib import Path

from bumper.domain.config.pyproject_toml import PyProjectToml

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


class PyProjectTomlParser:
    """Parses pyproject.toml text. Implements the ConfigParser port."""

    def parse(self, raw_cfg: str, path: Path) -> PyProjectToml:
        content = tomllib.loads(raw_cfg)
        version = content.get("project", {}).get("version")
        if not isinstance(version, str):
            raise ValueError(f"{path} has no [project] version")  # noqa: TRY004
        return PyProjectToml(path=str(path), content=content, version=version)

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
