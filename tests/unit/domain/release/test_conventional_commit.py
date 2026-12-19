import pytest

from bumper.domain.release.conventional_commit import ConventionalCommit


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("fix: a", ConventionalCommit("fix", "a")),
        ("FEAT(api): a\n", ConventionalCommit("feat", "a", "api")),
        ("feat(api)!: a", ConventionalCommit("feat", "a", "api", True)),
        (
            "fix: a\n\nBREAKING CHANGE: b",
            ConventionalCommit("fix", "a", breaking=True, breaking_note="b"),
        ),
        (
            "fix: a\n\nBREAKING-CHANGE: b",
            ConventionalCommit("fix", "a", breaking=True, breaking_note="b"),
        ),
        ("", None),
        ("Merge branch 'main'", None),
        ("update stuff", None),
        ("feat:no space", None),
    ],
)
def test_parse(message: str, expected: ConventionalCommit | None) -> None:
    assert ConventionalCommit.parse(message) == expected


@pytest.mark.parametrize(
    ("body", "note"),
    [
        ("Some detail.", None),
        ("BREAKING CHANGE: use b", "use b"),
        ("BREAKING-CHANGE: use b\r\ninstead", "use b\ninstead"),
        ("Detail.\n\nBREAKING CHANGE: use b\n\nnot c\nRefs: #1", "use b\n\nnot c"),
        ("BREAKING CHANGE: use b\nCloses #1", "use b"),
        ("BREAKING CHANGE: use b\n\n---------\n\nCo-authored-by: A", "use b"),
        ("BREAKING CHANGE: b\nBREAKING CHANGE: c", "b\n\nc"),
    ],
)
def test_reads_the_breaking_change_note(body: str, note: str | None) -> None:
    commit = ConventionalCommit.parse(f"feat: a\n\n{body}")

    assert commit is not None
    assert commit.breaking_note == note
