from pathlib import Path

import pytest

from tests.integration.conftest import DetermineFromRepo, GitRepo


@pytest.mark.parametrize(
    ("messages", "expected"),
    [
        (["chore: init"], "0.0.0"),
        (["fix: a"], "0.0.1"),
        (["fix: a", "feat: b", "feat: c"], "0.1.0"),
        (['Revert "feat: a"'], "0.0.1"),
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


@pytest.mark.parametrize(
    ("released", "tag", "message", "expected"),
    [
        ("chore: init", "0.3.1", "feat!: a", "0.4.0"),
        ("Initial commit", "v1.0.0", "fix: a", "1.0.1"),
    ],
    ids=["breaking-below-one", "unconventional-before-release"],
)
def test_bumps_from_a_tag(
    repo: GitRepo,
    determine_version: DetermineFromRepo,
    released: str,
    tag: str,
    message: str,
    expected: str,
) -> None:
    repo.commit(released)
    repo.git("tag", tag)
    repo.commit(message)

    assert determine_version(repo.path) == expected


def test_not_a_repository(tmp_path: Path, determine_version: DetermineFromRepo) -> None:
    with pytest.raises(ValueError, match="failed"):
        determine_version(tmp_path / "missing")


@pytest.mark.parametrize(
    ("message", "header"),
    [("update login", "update login"), ("fixed it\n\nlong body", "fixed it")],
)
def test_rejects_unconventional_commits(
    repo: GitRepo, determine_version: DetermineFromRepo, message: str, header: str
) -> None:
    repo.commit("feat: a")
    repo.commit(message)

    with pytest.raises(ValueError, match=f"  [0-9a-f]{{12}} {header}\n") as error:
        determine_version(repo.path)

    assert "long body" not in str(error.value)


def test_skips_ignored_commits(
    repo: GitRepo, determine_version: DetermineFromRepo
) -> None:
    repo.commit("feat: a")
    repo.commit("update login")
    with pytest.raises(ValueError, match="ignore-commits") as error:
        determine_version(repo.path)
    # The error gives the setting to copy.
    setting = str(error.value).splitlines()[-1].strip()
    (repo.path / "pyproject.toml").write_text(f"[tool.bumper]\n{setting}\n")

    assert determine_version(repo.path) == "0.1.0"


@pytest.mark.parametrize(
    ("reverts", "expected"),
    [(1, "0.0.1"), (2, "0.1.0")],
    ids=["reverted", "reapplied"],
)
def test_cancels_what_git_reverts(
    repo: GitRepo, determine_version: DetermineFromRepo, reverts: int, expected: str
) -> None:
    repo.commit("fix: b")
    (repo.path / "a.txt").write_text("a")
    repo.git("add", "a.txt")
    repo.commit("feat: a")
    for _ in range(reverts):
        repo.git("revert", "--no-edit", "HEAD")

    assert determine_version(repo.path) == expected


def test_skips_merge_commits(
    repo: GitRepo, determine_version: DetermineFromRepo
) -> None:
    repo.commit("chore: init")
    repo.git("switch", "--quiet", "--create", "feature")
    repo.commit("feat: a")
    repo.git("switch", "--quiet", "main")
    repo.git("merge", "--quiet", "--no-ff", "-m", "Merge branch 'feature'", "feature")

    assert determine_version(repo.path) == "0.1.0"
