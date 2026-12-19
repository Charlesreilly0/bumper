import pytest

from tests.integration.conftest import CheckCommitMessage, GitRepo


@pytest.mark.parametrize(
    ("message", "code"),
    [
        ("feat: a", 0),
        ("# a comment\n\nfix(api): a\n# another", 0),
        ("fixup! feat: a", 0),
        ('Revert "feat: a"', 0),
        ("update login", 1),
        ("# feat: a comment only", 1),
        ("# ------------------------ >8 ------------------------\nfeat: diff", 1),
    ],
)
def test_check_message(
    check_message: CheckCommitMessage, message: str, code: int
) -> None:
    assert check_message(message) == code


def test_allows_any_merge_message(
    repo: GitRepo, check_message: CheckCommitMessage
) -> None:
    repo.commit("chore: init")
    repo.git("switch", "--quiet", "--create", "feature")
    repo.commit("feat: a")
    repo.git("switch", "--quiet", "main")
    repo.git("merge", "--quiet", "--no-ff", "--no-commit", "feature")

    assert check_message("Merge branch 'feature'") == 0
