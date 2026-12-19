import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

from bumper.application.use_cases.determine_version import DetermineVersion
from bumper.domain.release.semver_release_policy import SemVerReleasePolicy
from bumper.infrastructure.config.file_config_store import FileConfigStore
from bumper.infrastructure.config.pyproject_toml_parser import PyProjectTomlParser
from bumper.infrastructure.release.git_cli_history import GitCliHistory
from bumper.presentation.cli import main

WritePyproject = Callable[[str], Path]
DetermineFromRepo = Callable[[Path], str]
RunCli = Callable[..., tuple[int, str, str]]
CheckCommitMessage = Callable[[str], int]


@dataclass
class GitRepo:
    path: Path

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.path), *args], check=True)

    def commit(self, message: str) -> None:
        self.git("commit", "--quiet", "--allow-empty", "-m", message)


@pytest.fixture(autouse=True)
def no_inherited_git_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    """Git hooks export variables that would point tests at the real repository.

    The tests also run inside a release's own commit, which sets BUMPER_RELEASING.
    """
    inherited = ("GIT_", "BUMPER_")
    for name in [name for name in os.environ if name.startswith(inherited)]:
        monkeypatch.delenv(name)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    """An empty git repository."""
    # Keep the developer's own git config, such as signing, out of the test.
    isolated = {
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    isolated["UV_OFFLINE"] = "1"
    for name, value in isolated.items():
        monkeypatch.setenv(name, value)
    repo = GitRepo(tmp_path)
    repo.git("init", "--quiet", "--initial-branch=main")
    return repo


@pytest.fixture
def write_pyproject(tmp_path: Path) -> WritePyproject:
    """Write a pyproject.toml at the given version and return its path."""

    def write(version: str) -> Path:
        config = tmp_path / "pyproject.toml"
        config.write_text(f'[project]\nname = "demo"\nversion = "{version}"\n')
        return config

    return write


@pytest.fixture
def determine_version() -> DetermineFromRepo:
    """Work out a folder's version from its git history."""
    use_case = DetermineVersion(
        GitCliHistory(),
        SemVerReleasePolicy(),
        FileConfigStore(),
        PyProjectTomlParser(),
    )
    return lambda path: str(use_case.execute(path).version)


@pytest.fixture
def run_cli(repo: GitRepo, capsys: pytest.CaptureFixture[str]) -> RunCli:
    """Run a bumper command on the repository: (exit code, stdout, stderr)."""

    def run(command: str, *options: str) -> tuple[int, str, str]:
        code = main([command, "--repo", str(repo.path), *options])
        out, err = capsys.readouterr()
        return code, out.strip(), err.strip()

    return run


@pytest.fixture
def check_message(repo: GitRepo, tmp_path: Path) -> CheckCommitMessage:
    """Run check-message on a message and return the exit code."""

    def check(message: str) -> int:
        path = tmp_path / "COMMIT_EDITMSG"
        path.write_text(message)
        return main(["check-message", str(path), "--repo", str(repo.path)])

    return check
