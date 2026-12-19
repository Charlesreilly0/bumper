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


@pytest.mark.parametrize(
    ("header", "kind", "description"),
    [
        ('Revert "feat: a"', "revert", "feat: a"),
        ('Revert "feat: a (#3)" (#4)', "revert", "feat: a (#3) (#4)"),
        ('Revert "update login"', "revert", "update login"),
        ('Revert "Revert "feat: a""', "revert", 'Revert "feat: a"'),
        ('Reapply "feat: a" (#5)', "feat", "a (#5)"),
        ('Reapply "update login"', "revert", "update login"),
    ],
)
def test_reads_reverts(header: str, kind: str, description: str) -> None:
    commit = ConventionalCommit.parse(header)

    assert commit is not None
    assert (commit.type, commit.description) == (kind, description)


@pytest.mark.parametrize("header", ['Revert "', "Revert feat: a", 'Revert "a" now'])
def test_rejects_other_revert_titles(header: str) -> None:
    assert ConventionalCommit.parse(header) is None
