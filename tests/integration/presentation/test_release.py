import subprocess
import sys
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


def test_release_commits_the_changelog(
    repo: GitRepo, run_cli: RunCli, project: Callable[[str], None]
) -> None:
    project("0.0.0")
    run_cli("release")
    repo.commit("fix: b")

    assert run_cli("release") == (0, "Released v0.1.1", "")

    changelog = output(repo, "show", "v0.1.1:CHANGELOG.md")
    assert changelog.index("## 0.1.1") < changelog.index("## 0.1.0")
    assert "### Fixes\n\n- b" in changelog
    assert changelog.count("- a") == 1


@pytest.mark.parametrize(
    ("remote", "setting", "pages"),
    [
        (None, None, None),
        ("git@github.com:o/r.git", None, "github.com/o/r/pull"),
        (None, "https://github.com/a/b", "github.com/a/b/pull"),
        ("git@github.com:o/r.git", "https://github.com/a/b", "github.com/a/b/pull"),
        ("git@github.com:o/r.git", "https://git.example.com/a/b", None),
    ],
    ids=["neither", "remote", "pyproject", "pyproject-wins", "unknown-host"],
)
def test_changelog_links_to_the_repository(
    repo: GitRepo,
    run_cli: RunCli,
    write_pyproject: WritePyproject,
    remote: str | None,
    setting: str | None,
    pages: str | None,
) -> None:
    config = write_pyproject("0.0.0")
    if setting:
        urls = f'[project.urls]\nRepository = "{setting}"\n'
        config.write_text(config.read_text() + urls)
    repo.git("add", "pyproject.toml")
    repo.commit("fix: b (#7)")
    if remote:
        repo.git("remote", "add", "origin", remote)

    assert run_cli("release")[0] == 0

    link = f"([#7](https://{pages}/7))" if pages else "(#7)"
    assert f"- b {link}\n" in (repo.path / "CHANGELOG.md").read_text()


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ([], "### Fixes\n\n- b"),
        (["0.1.0"], "### Features\n\n- a"),
        (["v0.1.0"], "### Features\n\n- a"),
    ],
    ids=["current", "earlier", "tag-name"],
)
def test_notes(
    repo: GitRepo,
    run_cli: RunCli,
    project: Callable[[str], None],
    options: list[str],
    expected: str,
) -> None:
    project("0.0.0")
    run_cli("release")
    repo.commit("fix: b")
    run_cli("release")

    assert run_cli("notes", *options) == (0, expected, "")


def test_no_notes_without_a_changelog(
    run_cli: RunCli, write_pyproject: WritePyproject
) -> None:
    write_pyproject("1.0.0")

    assert run_cli("notes") == (0, "", "No notes")


def test_changelog_can_be_turned_off(
    repo: GitRepo, run_cli: RunCli, write_pyproject: WritePyproject
) -> None:
    config = write_pyproject("0.0.0")
    config.write_text(config.read_text() + "[tool.bumper]\nchangelog = false\n")
    repo.git("add", "pyproject.toml")
    repo.commit("feat: a")

    assert run_cli("release") == (0, "Released v0.1.0", "")
    assert not (repo.path / "CHANGELOG.md").exists()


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


@pytest.mark.parametrize(
    ("setup", "reason"),
    [
        (["switch", "--quiet", "--create", "feature"], "not feature"),
        (["rm", "--quiet", "--cached", "pyproject.toml"], "Commit or stash"),
    ],
)
def test_hook_mode_skips_instead_of_failing(
    repo: GitRepo,
    run_cli: RunCli,
    project: Callable[[str], None],
    setup: list[str],
    reason: str,
) -> None:
    project("0.0.0")
    repo.git(*setup)

    code, out, err = run_cli("release", "--hook")

    assert (code, err) == (0, "")
    assert out.startswith("bumper: release skipped:")
    assert reason in out


def test_hook_mode_still_reports_real_errors(
    repo: GitRepo, run_cli: RunCli, project: Callable[[str], None]
) -> None:
    project("0.0.0")
    repo.commit("update login")

    code, _, err = run_cli("release", "--hook")

    assert code == 1
    assert "update login" in err


@pytest.mark.parametrize(
    ("options", "settings"),
    [
        (["--branch", "trunk"], ""),
        (["--branch", "other", "--branch", "trunk"], ""),
        ([], '[tool.bumper]\nrelease-branches = ["main", "trunk"]\n'),
    ],
    ids=["option", "repeated-option", "pyproject"],
)
def test_release_branches_are_configurable(
    repo: GitRepo,
    run_cli: RunCli,
    write_pyproject: WritePyproject,
    options: list[str],
    settings: str,
) -> None:
    config = write_pyproject("0.0.0")
    config.write_text(config.read_text() + settings)
    repo.git("add", "pyproject.toml")
    repo.commit("feat: a")
    repo.git("switch", "--quiet", "--create", "trunk")

    assert run_cli("release", *options) == (0, "Released v0.1.0", "")


def test_release_skips_itself_inside_its_own_commit(
    repo: GitRepo, run_cli: RunCli, project: Callable[[str], None]
) -> None:
    project("0.0.0")
    log = repo.path / ".git" / "post-commit.log"
    script = repo.path / ".git" / "hooks" / "post-commit"
    command = f"{sys.executable} -m bumper.presentation.cli release --hook"
    script.write_text(f"#!/bin/sh\n{command} > '{log}'\n")
    script.chmod(0o755)

    assert run_cli("release") == (0, "Released v0.1.0", "")
    assert "already running" in log.read_text()


def test_release_refuses_while_another_is_running(
    repo: GitRepo,
    run_cli: RunCli,
    project: Callable[[str], None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project("0.0.0")
    monkeypatch.setenv("BUMPER_RELEASING", "1")

    code, _, err = run_cli("release")

    assert code == 1
    assert "already running" in err
    assert output(repo, "tag") == ""


def test_release_refuses_a_tag_on_another_commit(
    repo: GitRepo, run_cli: RunCli, project: Callable[[str], None]
) -> None:
    project("0.0.0")
    # Not reachable from main, so history still gives 0.1.0.
    repo.git("switch", "--quiet", "--create", "other")
    repo.commit("feat: b")
    repo.git("tag", "v0.1.0")
    repo.git("switch", "--quiet", "main")

    code, _, err = run_cli("release")

    assert code == 1
    assert "Tag v0.1.0 already exists on another commit" in err
    assert output(repo, "status", "--porcelain") == ""
    assert output(repo, "log", "--format=%s", "-1") == "feat: a"
