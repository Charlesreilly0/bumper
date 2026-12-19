import subprocess
from collections.abc import Callable

import pytest

from tests.integration.conftest import GitRepo, RunCli, WritePyproject


def output(repo: GitRepo, *args: str) -> str:
    command = ["git", "-C", str(repo.path), *args]
    return subprocess.run(
        command, check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def project(repo: GitRepo, write_pyproject: WritePyproject) -> Callable[[str], None]:
    """Commit a pyproject.toml at a version, followed by a feature."""

    def create(version: str) -> None:
        write_pyproject(version)
        repo.git("add", "pyproject.toml")
        repo.commit("chore: init")
        repo.commit("feat: a")

    return create


def test_release_commits_and_tags(
    repo: GitRepo, run_cli: RunCli, project: Callable[[str], None]
) -> None:
    project("0.0.0")

    assert run_cli("release") == (0, "Released v0.1.0", "")
    assert output(repo, "log", "-1", "--format=%s") == "chore(release): 0.1.0"
    assert output(repo, "cat-file", "-t", "v0.1.0") == "tag"
    assert output(repo, "status", "--porcelain") == ""
    assert run_cli("release") == (0, "Nothing to release", "")


def test_first_release_only_needs_a_tag(
    repo: GitRepo, run_cli: RunCli, project: Callable[[str], None]
) -> None:
    project("0.1.0")
    head = output(repo, "rev-parse", "HEAD")

    assert run_cli("release") == (0, "Tagged the current commit as v0.1.0", "")
    assert output(repo, "rev-parse", "v0.1.0^{commit}") == head


def test_nothing_to_release_at_the_initial_version(
    repo: GitRepo, run_cli: RunCli, write_pyproject: WritePyproject
) -> None:
    write_pyproject("0.0.0")
    repo.git("add", "pyproject.toml")
    repo.commit("chore: init")

    assert run_cli("release") == (0, "Nothing to release", "")
    assert output(repo, "tag") == ""


def test_release_updates_the_lock_file(
    repo: GitRepo, run_cli: RunCli, project: Callable[[str], None]
) -> None:
    project("0.0.0")
    subprocess.run(["uv", "--directory", str(repo.path), "lock"], check=True)
    repo.git("add", "uv.lock")
    repo.commit("build: lock")

    assert run_cli("release")[0] == 0
    assert 'version = "0.1.0"' in (repo.path / "uv.lock").read_text()
    assert output(repo, "status", "--porcelain") == ""


@pytest.mark.parametrize(
    ("setup", "error"),
    [
        (["switch", "--quiet", "--create", "feature"], "not feature"),
        (["checkout", "--quiet", "--detach"], "not a detached HEAD"),
        (["rm", "--quiet", "--cached", "pyproject.toml"], "Commit or stash"),
    ],
)
def test_release_refuses(
    repo: GitRepo,
    run_cli: RunCli,
    project: Callable[[str], None],
    setup: list[str],
    error: str,
) -> None:
    project("0.0.0")
    repo.git(*setup)

    code, _, err = run_cli("release")

    assert code == 1
    assert error in err
    assert output(repo, "tag") == ""


def test_failed_commit_leaves_the_tree_clean(
    repo: GitRepo, run_cli: RunCli, project: Callable[[str], None]
) -> None:
    project("0.0.0")
    hook = repo.path / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\necho blocked\nexit 1\n")
    hook.chmod(0o755)

    code, _, err = run_cli("release")

    assert code == 1
    assert "blocked" in err
    assert output(repo, "status", "--porcelain") == ""
    assert output(repo, "tag") == ""
