import re
from collections.abc import Sequence
from datetime import date

from bumper.domain.release.conventional_commit import ConventionalCommit

_TITLE = "# Changelog"
# The heading of an earlier version, such as "## 1.2.0" or "## [v1.2.0]".
_VERSION_HEADING = re.compile(r"^## \[?v?\d", re.MULTILINE)
# GitHub adds "(#12)" to the title of a squashed pull request.
_PULL_REQUEST = re.compile(r"\(#(\d+)\)")
# Only GitHub, as other hosts address pull requests differently.
_GITHUB_ADDRESS = re.compile(
    r"(?:https://(?:[^@/]*@)?|ssh://git@|git@)github\.com[:/]"
    r"(?P<path>[\w.-]+/[\w.-]+?)(?:\.git)?/?"
)
_BREAKING = "Breaking changes"
_HEADINGS = {"feat": "Features", "fix": "Fixes", "perf": "Performance"}


def github_url(address: str) -> str | None:
    """Return the browser address of a GitHub repository, or None for others."""
    match = _GITHUB_ADDRESS.fullmatch(address)
    # Rebuilt from the path alone, as an address can hold an access token.
    return f"https://github.com/{match['path']}" if match else None


def changelog_section(
    version: str,
    released: date,
    commits: Sequence[ConventionalCommit],
    repository_url: str | None = None,
) -> str:
    """Describe one release, listing only the changes that affect users.

    Pull request numbers become links if the repository's address is given.
    """
    groups: dict[str, list[str]] = {
        heading: [] for heading in (_BREAKING, *_HEADINGS.values())
    }
    for commit in commits:
        heading = _BREAKING if commit.breaking else _HEADINGS.get(commit.type)
        if heading:
            groups[heading].append(_entry(commit, repository_url))

    blocks = [f"## {version} ({released.isoformat()})"]
    for heading, entries in groups.items():
        if entries:
            blocks += [f"### {heading}", "\n".join(entries)]
    return "\n\n".join(blocks) + "\n"


def _entry(commit: ConventionalCommit, repository_url: str | None) -> str:
    scope = f"**{commit.scope}:** " if commit.scope else ""
    description = commit.description
    if repository_url:
        link = rf"([#\1]({repository_url}/pull/\1))"
        description = _PULL_REQUEST.sub(link, description)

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
