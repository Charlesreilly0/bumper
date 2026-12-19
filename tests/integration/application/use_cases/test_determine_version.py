from pathlib import Path

import pytest

from tests.integration.conftest import DetermineFromRepo, GitRepo


@pytest.mark.parametrize(
    ("messages", "expected"),
    [
        (["chore: init"], "0.0.0"),
        (["fix: a"], "0.0.1"),
        (["fix: a", "feat: b", "feat: c"], "0.1.0"),
    ],
)
def test_without_tags_starts_from_zero(
    repo: GitRepo,
    determine_version: DetermineFromRepo,
    messages: list[str],
    expected: str,
) -> None:
    for message in messages:
        repo.commit(message)

    assert determine_version(repo.path) == expected


@pytest.mark.parametrize(
    ("messages", "expected"),
    [
        ([], "1.10.0"),
        (["fix: a"], "1.10.1"),
        (["fix: a", "feat: b"], "1.11.0"),
        (["feat: b", "refactor: c\n\nBREAKING CHANGE: gone"], "2.0.0"),
    ],
)
def test_counts_only_commits_since_the_latest_release(
    repo: GitRepo,
    determine_version: DetermineFromRepo,
    messages: list[str],
    expected: str,
) -> None:
    repo.commit("feat!: old")
    for tag in ("v1.9.0", "v1.10.0", "v2.0.0-rc.1", "nightly"):
        repo.git("tag", tag)
    for message in messages:
        repo.commit(message)

    assert determine_version(repo.path) == expected


def test_breaking_change_below_one_bumps_minor(
    repo: GitRepo, determine_version: DetermineFromRepo
) -> None:
    repo.commit("chore: init")
    repo.git("tag", "0.3.1")
    repo.commit("feat!: a")

    assert determine_version(repo.path) == "0.4.0"


def test_not_a_repository(tmp_path: Path, determine_version: DetermineFromRepo) -> None:
    with pytest.raises(ValueError, match="failed"):
        determine_version(tmp_path / "missing")


def test_rejects_unconventional_commits(
    repo: GitRepo, determine_version: DetermineFromRepo
) -> None:
    for message in ("feat: a", "update login", "fixed it\n\nlong body"):
        repo.commit(message)

    with pytest.raises(ValueError) as error:
        determine_version(repo.path)

    assert "\n  update login" in str(error.value)
    assert "\n  fixed it\n" in str(error.value)
    assert "long body" not in str(error.value)


def test_ignores_unconventional_commits_before_the_release(
    repo: GitRepo, determine_version: DetermineFromRepo
) -> None:
    repo.commit("Initial commit")
    repo.git("tag", "v1.0.0")
    repo.commit("fix: a")

    assert determine_version(repo.path) == "1.0.1"


def test_skips_merge_commits(
    repo: GitRepo, determine_version: DetermineFromRepo
) -> None:
    repo.commit("chore: init")
    repo.git("switch", "--quiet", "--create", "feature")
    repo.commit("feat: a")
    repo.git("switch", "--quiet", "main")
    repo.git("merge", "--quiet", "--no-ff", "-m", "Merge branch 'feature'", "feature")

    assert determine_version(repo.path) == "0.1.0"
