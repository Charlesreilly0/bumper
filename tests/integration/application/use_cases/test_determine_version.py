import pytest


@pytest.mark.parametrize(
    ("messages", "expected"),
    [
        (["chore: init"], "0.0.0"),
        (["fix: a"], "0.0.1"),
        (["fix: a", "feat: b", "feat: c"], "0.1.0"),
    ],
)
def test_without_tags_starts_from_zero(repo, determine_version, messages, expected):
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
    repo, determine_version, messages, expected
):
    repo.commit("feat!: old")
    for tag in ("v1.9.0", "v1.10.0", "v2.0.0-rc.1", "nightly"):
        repo.git("tag", tag)
    for message in messages:
        repo.commit(message)

    assert determine_version(repo.path) == expected


def test_breaking_change_below_one_bumps_minor(repo, determine_version):
    repo.commit("chore: init")
    repo.git("tag", "0.3.1")
    repo.commit("feat!: a")

    assert determine_version(repo.path) == "0.4.0"


def test_not_a_repository(tmp_path, determine_version):
    with pytest.raises(ValueError, match="failed"):
        determine_version(tmp_path / "missing")
