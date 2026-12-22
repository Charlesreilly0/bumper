import subprocess
from pathlib import Path

import pytest

from tests.integration.conftest import GitRepo, RunCli, WritePyproject


def git_output(repo: GitRepo, *args: str) -> str:
    command = ["git", "-C", str(repo.path), *args]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def commit_config(repo: GitRepo, config: Path, message: str) -> None:
    repo.git("add", config.name)
    repo.commit(message)


def test_release_through_a_pull_request(
    repo: GitRepo, run_cli: RunCli, write_pyproject: WritePyproject
) -> None:
    config = write_pyproject("0.1.0")
    commit_config(repo, config, "chore: init")
    repo.git("tag", "v0.1.0")
    repo.commit("feat: a")
    head = git_output(repo, "rev-parse", "HEAD")

    # On main: nothing to tag yet, so propose the next version.
    assert run_cli("tag") == (0, "", "Nothing to tag")
    assert run_cli("prepare") == (0, "0.2.0", "")
    assert "## 0.2.0" in (repo.path / "CHANGELOG.md").read_text()
    assert git_output(repo, "rev-parse", "HEAD") == head

    # The pull request is squash merged, and main is checked again.
    repo.git("add", "CHANGELOG.md")
    commit_config(repo, config, "chore(release): 0.2.0 (#1)")
    assert run_cli("tag") == (0, "v0.2.0", "")
    assert run_cli("prepare") == (0, "", "Nothing to release")
    assert git_output(repo, "rev-parse", "v0.2.0^{commit}") == git_output(
        repo, "rev-parse", "HEAD"
    )


@pytest.mark.parametrize(("version", "tags"), [("0.0.0", []), ("1.0.0", ["v1.0.0"])])
def test_nothing_to_tag(
    repo: GitRepo,
    run_cli: RunCli,
    write_pyproject: WritePyproject,
    version: str,
    tags: list[str],
) -> None:
    commit_config(repo, write_pyproject(version), "chore: init")
    for tag in tags:
        repo.git("tag", tag)

    assert run_cli("tag") == (0, "", "Nothing to tag")


def test_prepare_updates_the_lock_file(
    repo: GitRepo, run_cli: RunCli, write_pyproject: WritePyproject
) -> None:
    config = write_pyproject("0.0.0")
    subprocess.run(["uv", "--directory", str(repo.path), "lock"], check=True)
    repo.git("add", "uv.lock")
    commit_config(repo, config, "feat: a")

    assert run_cli("prepare")[:2] == (0, "0.1.0")
    assert 'version = "0.1.0"' in (repo.path / "uv.lock").read_text()


def test_prepare_refuses_a_tag_on_another_commit(
    repo: GitRepo, run_cli: RunCli, write_pyproject: WritePyproject
) -> None:
    config = write_pyproject("0.0.0")
    commit_config(repo, config, "feat: a")
    # Not reachable from main, so history still gives 0.1.0.
    repo.git("switch", "--quiet", "--create", "other")
    repo.commit("feat: b")
    repo.git("tag", "v0.1.0")
    repo.git("switch", "--quiet", "main")

    code, _, err = run_cli("prepare")

    assert code == 1
    assert "Tag v0.1.0 already exists on another commit" in err
    assert not (repo.path / "CHANGELOG.md").exists()
