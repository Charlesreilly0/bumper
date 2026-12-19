import re
from collections.abc import Sequence
from datetime import date

from bumper.domain.release.conventional_commit import ConventionalCommit

_TITLE = "# Changelog"
# The heading of an earlier version, such as "## 1.2.0" or "## [v1.2.0]".
_VERSION_HEADING = re.compile(r"^## \[?v?\d", re.MULTILINE)
_BREAKING = "Breaking changes"
_HEADINGS = {"feat": "Features", "fix": "Fixes", "perf": "Performance"}


def changelog_section(
    version: str, released: date, commits: Sequence[ConventionalCommit]
) -> str:
    """Describe one release, listing only the changes that affect users."""
    groups: dict[str, list[str]] = {
        heading: [] for heading in (_BREAKING, *_HEADINGS.values())
    }
    for commit in commits:
        heading = _BREAKING if commit.breaking else _HEADINGS.get(commit.type)
        if heading:
            scope = f"**{commit.scope}:** " if commit.scope else ""
            groups[heading].append(f"- {scope}{commit.description}")

    blocks = [f"## {version} ({released.isoformat()})"]
    for heading, entries in groups.items():
        if entries:
            blocks += [f"### {heading}", "\n".join(entries)]
    return "\n\n".join(blocks) + "\n"


def add_section(changelog: str, section: str) -> str:
    """Put a section above earlier versions, leaving the rest as it was."""
    newline = "\r\n" if "\r\n" in changelog else "\n"
    section = section.replace("\n", newline)
    if not changelog.strip():
        return f"{_TITLE}{newline * 2}{section}"

    earlier = _VERSION_HEADING.search(changelog)
    if earlier is None:
        return f"{changelog.rstrip()}{newline * 2}{section}"
    return (
        changelog[: earlier.start()] + section + newline + changelog[earlier.start() :]
    )
