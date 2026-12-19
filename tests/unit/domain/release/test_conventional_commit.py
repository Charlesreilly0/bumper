import pytest

from bumper.domain.release.conventional_commit import ConventionalCommit


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("fix: a", ConventionalCommit("fix", "a")),
        ("FEAT(api): a\n", ConventionalCommit("feat", "a", "api")),
        ("feat(api)!: a", ConventionalCommit("feat", "a", "api", True)),
        ("fix: a\n\nBREAKING CHANGE: b", ConventionalCommit("fix", "a", breaking=True)),
        ("fix: a\n\nBREAKING-CHANGE: b", ConventionalCommit("fix", "a", breaking=True)),
        ("", None),
        ("Merge branch 'main'", None),
        ("update stuff", None),
        ("feat:no space", None),
    ],
)
def test_parse(message: str, expected: ConventionalCommit | None) -> None:
    assert ConventionalCommit.parse(message) == expected
