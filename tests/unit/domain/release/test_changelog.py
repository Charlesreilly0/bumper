from datetime import date

import pytest

from bumper.domain.hosting.repository_host import RepositoryHost
from bumper.domain.hosting.repository_host_factory import repository_host
from bumper.domain.release.changelog import (
    add_section,
    changelog_section,
    release_notes,
)
from bumper.domain.release.conventional_commit import ConventionalCommit

SECTION = "## 1.1.0 (2026-01-02)\n"


@pytest.mark.parametrize(
    ("messages", "body"),
    [
        (["feat: a"], "### Features\n\n- a"),
        (["fix(cli): a", "fix: b"], "### Fixes\n\n- **cli:** a\n- b"),
        (["perf: a"], "### Performance\n\n- a"),
        (['Revert "feat: a"'], "### Reverts\n\n- feat: a"),
        (["chore!: a"], "### Breaking changes\n\n- a"),
        (
            ["fix: c", "docs: d", "feat: b", "feat!: a"],
            "### Breaking changes\n\n- a\n\n### Features\n\n- b\n\n### Fixes\n\n- c",
        ),
    ],
)
def test_groups_changes(messages: list[str], body: str) -> None:
    commits = [commit for m in messages if (commit := ConventionalCommit.parse(m))]

    section = changelog_section("1.1.0", date(2026, 1, 2), commits)

    assert section == f"{SECTION}\n{body}\n"


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("", f"# Changelog\n\n{SECTION}"),
        ("# Changes\n\nIntro.\n", f"# Changes\n\nIntro.\n\n{SECTION}"),
        ("# C\n\n## 1.0.0\n", f"# C\n\n{SECTION}\n## 1.0.0\n"),
        (
            "## [Unreleased]\n\n## [v1.0.0]\n",
            f"## [Unreleased]\n\n{SECTION}\n## [v1.0.0]\n",
        ),
    ],
    ids=["new", "no-versions", "above-earlier", "below-unreleased"],
)
def test_adds_the_newest_version_first(before: str, after: str) -> None:
    assert add_section(before, SECTION) == after


@pytest.mark.parametrize(
    ("host", "entry"),
    [
        (None, "- a (#7)"),
        (
            repository_host("https://github.com/o/r"),
            "- a ([#7](https://github.com/o/r/pull/7))",
        ),
    ],
)
def test_links_pull_requests(host: RepositoryHost | None, entry: str) -> None:
    commit = ConventionalCommit(type="feat", description="a (#7)")

    section = changelog_section("1.1.0", date(2026, 1, 2), [commit], host)

    assert section.endswith(f"{entry}\n")


def test_explains_breaking_changes() -> None:
    commit = ConventionalCommit(
        type="feat", description="a", breaking=True, breaking_note="Use b.\n\nNot c."
    )

    section = changelog_section("1.1.0", date(2026, 1, 2), [commit])

    assert section.endswith("- a\n\n  Use b.\n\n  Not c.\n")


def test_keeps_windows_line_endings() -> None:
    changelog = "# C\r\n\r\n## 1.0.0\r\n"

    added = add_section(changelog, SECTION)

    assert added == "# C\r\n\r\n## 1.1.0 (2026-01-02)\r\n\r\n## 1.0.0\r\n"


CHANGELOG = """# Changelog

## [v1.1.0] - 2026-01-02

### Features

- a

## 1.0.0 (2026-01-01)

- b

## 0.9.0-rc.1

## 0.8.0
"""


@pytest.mark.parametrize(
    ("version", "notes"),
    [
        ("1.1.0", "### Features\n\n- a"),
        ("1.0.0", "- b"),
        ("0.9.0", None),  # Only its release candidate is there.
        ("0.8.0", None),  # A heading with nothing under it.
        ("2.0.0", None),
    ],
)
def test_finds_the_notes_for_a_version(version: str, notes: str | None) -> None:
    assert release_notes(CHANGELOG, version) == notes
    assert release_notes(CHANGELOG.replace("\n", "\r\n"), version) == notes
