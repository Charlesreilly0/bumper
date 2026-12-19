import re
from collections.abc import Sequence
from datetime import date

from bumper.domain.hosting.repository_host import RepositoryHost
from bumper.domain.release.conventional_commit import ConventionalCommit

_TITLE = "# Changelog"
# The heading of an earlier version, such as "## 1.2.0" or "## [v1.2.0]".
_VERSION_HEADING = re.compile(r"^## \[?v?\d", re.MULTILINE)
_BREAKING = "Breaking changes"
_HEADINGS = {
    "feat": "Features",
    "fix": "Fixes",
    "perf": "Performance",
    "revert": "Reverts",
}


def changelog_section(
    version: str,
    released: date,
    commits: Sequence[ConventionalCommit],
    host: RepositoryHost | None = None,
) -> str:
    """Describe one release, listing only the changes that affect users.

    References to pull requests become links if the host is given.
    """
    groups: dict[str, list[str]] = {
        heading: [] for heading in (_BREAKING, *_HEADINGS.values())
    }
    for commit in commits:
        heading = _BREAKING if commit.breaking else _HEADINGS.get(commit.type)
        if heading:
            groups[heading].append(_entry(commit, host))

    blocks = [f"## {version} ({released.isoformat()})"]
    for heading, entries in groups.items():
        if entries:
            blocks += [f"### {heading}", "\n".join(entries)]
    return "\n\n".join(blocks) + "\n"


def release_notes(changelog: str, version: str) -> str | None:
    """Return a version's section without its heading, if it has one."""
    text = "\n".join(changelog.splitlines())
    # Not followed by more of a version, so that 1.0.0 does not find 1.0.0-rc.1.
    heading = rf"^## \[?v?{re.escape(version)}(?![\w.+-]).*$"
    found = re.search(heading, text, re.MULTILINE)
    if found is None:
        return None
    section = re.split(r"^## ", text[found.end() :], maxsplit=1, flags=re.MULTILINE)
    return section[0].strip() or None


def _entry(commit: ConventionalCommit, host: RepositoryHost | None) -> str:
    scope = f"**{commit.scope}:** " if commit.scope else ""
    description = commit.description
    if host:
        description = host.link_references(description)

    entry = f"- {scope}{description}"
    if commit.breaking_note:
        # Indented, so that it stays part of this list item.
        lines = commit.breaking_note.splitlines()
        note = "\n".join(f"  {line}".rstrip() for line in lines)
        entry = f"{entry}\n\n{note}"
    return entry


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
