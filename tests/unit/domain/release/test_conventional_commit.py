import pytest

from bumper.domain.release.conventional_commit import ConventionalCommit


def test_parse_commit():
    commit = ConventionalCommit.parse("feat(api)!: drop v1\n")

    assert commit == ConventionalCommit("feat", "drop v1", "api", True)


@pytest.mark.parametrize("footer", ["BREAKING CHANGE: gone", "BREAKING-CHANGE: gone"])
def test_breaking_footer(footer):
    assert ConventionalCommit.parse(f"fix: a\n\n{footer}").breaking


@pytest.mark.parametrize(
    "message", ["", "Merge branch 'main'", "update stuff", "feat:no space"]
)
def test_ignores_other_messages(message):
    assert ConventionalCommit.parse(message) is None
