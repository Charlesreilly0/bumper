import pytest

from bumper.domain.release.commit import Commit
from bumper.domain.release.revert import without_reverted


def history(*messages: str) -> list[Commit]:
    """Commits given oldest first, returned as git lists them: newest first."""
    commits = [Commit(f"{n}" * 40, message) for n, message in enumerate(messages, 1)]
    return commits[::-1]


@pytest.mark.parametrize(
    ("messages", "left"),
    [
        (["feat: a", f'Revert "feat: a"\n\nThis reverts commit {"1" * 40}.'], []),
        (["feat: a (#3)", 'Revert "feat: a" (#4)\n\nReverts o/r#3'], []),
        (["feat: a (#3)", "revert: a (#4)\n\nReverts o/r#3"], []),
        (["feat: a (#3)", 'Revert "feat: a" (#4)'], []),
        (["update login", 'Revert "update login"'], []),
        # The revert is reverted, so the change counts again.
        (["feat: a", 'Revert "feat: a"', 'Revert "Revert "feat: a""'], [1]),
        (["feat: a", 'Revert "feat: a"', 'Reapply "feat: a"'], [1]),
        # Only the newest of two commits with the same title is cancelled.
        (["fix: a", "fix: a", 'Revert "fix: a"'], [1]),
    ],
)
def test_cancels_reverted_changes(messages: list[str], left: list[int]) -> None:
    remaining = without_reverted(history(*messages))

    assert [int(commit.sha[0]) for commit in remaining] == left


@pytest.mark.parametrize(
    "messages",
    [
        ['Revert "feat: released"'],
        ['Revert "feat: a"', "feat: a"],  # A revert cannot undo a later commit.
        # A reference that is not listed wins over a matching title.
        ["feat: a", f'Revert "feat: a"\n\nThis reverts commit {"9" * 40}.'],
        ["feat: a (#3)", 'Revert "feat: a" (#4)\n\nReverts o/r#9'],
        # Part of it was released already, so the revert still matters.
        ["feat: a (#3)", "revert: both (#4)\n\nReverts o/r#3\nReverts o/r#9"],
        ["feat: a (#3)", "fix: b\n\nReverts #3"],  # Not a revert.
        ["feat: a", "revert: a"],  # Nothing says what it reverts.
    ],
)
def test_keeps_other_commits(messages: list[str]) -> None:
    commits = history(*messages)

    assert without_reverted(commits) == commits
