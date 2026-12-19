from pathlib import Path

import pytest

from bumper.infrastructure.config.file_config_store import FileConfigStore
from bumper.infrastructure.config.pyproject_toml_parser import PyProjectTomlParser

PYPROJECT = """[tool.other]
version = "9.9.9"

[project]  # metadata
name = "demo"
classifiers = [
    "Private :: Do Not Upload",
]
version = "1.2.3"  # keep me
"""


@pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
def test_changes_only_the_project_version(tmp_path: Path, newline: str) -> None:
    path = tmp_path / "pyproject.toml"
    original = PYPROJECT.replace("\n", newline).encode()
    path.write_bytes(original)
    store, parser = FileConfigStore(), PyProjectTomlParser()

    raw_cfg = store.load(path)
    assert parser.parse(raw_cfg, path).version == "1.2.3"
    store.write(path, parser.with_version(raw_cfg, "1.2.4"))

    assert path.read_bytes() == original.replace(b"1.2.3", b"1.2.4")


def test_missing_version() -> None:
    with pytest.raises(ValueError, match="has no"):
        PyProjectTomlParser().parse('[project]\nname = "demo"\n', Path("p.toml"))


@pytest.mark.parametrize(
    ("settings", "branches"),
    [
        ("", ("main",)),
        ("[tool.bumper]\n", ("main",)),
        ('[tool.bumper]\nrelease-branches = ["trunk", "1.x"]\n', ("trunk", "1.x")),
    ],
)
def test_release_branches(settings: str, branches: tuple[str, ...]) -> None:
    raw_cfg = '[project]\nversion = "1.0.0"\n' + settings

    parsed = PyProjectTomlParser().parse(raw_cfg, Path("p.toml"))

    assert parsed.release_branches == branches


@pytest.mark.parametrize("value", ['"main"', "[]", "[1]", '[""]'])
def test_rejects_invalid_release_branches(value: str) -> None:
    raw_cfg = f'[project]\nversion = "1.0.0"\n[tool.bumper]\nrelease-branches = {value}'

    with pytest.raises(ValueError, match="release-branches"):
        PyProjectTomlParser().parse(raw_cfg, Path("p.toml"))


@pytest.mark.parametrize(
    ("settings", "enabled"),
    [("", True), ("[tool.bumper]\nchangelog = false\n", False)],
)
def test_changelog_setting(settings: str, enabled: bool) -> None:
    raw_cfg = '[project]\nversion = "1.0.0"\n' + settings

    assert PyProjectTomlParser().parse(raw_cfg, Path("p.toml")).changelog is enabled


def test_rejects_invalid_changelog_setting() -> None:
    raw_cfg = '[project]\nversion = "1.0.0"\n[tool.bumper]\nchangelog = "no"'

    with pytest.raises(ValueError, match="true or false"):
        PyProjectTomlParser().parse(raw_cfg, Path("p.toml"))


@pytest.mark.parametrize(
    ("urls", "found"),
    [
        ("", None),
        ('Homepage = "h"', None),
        ('Repository = "r"', "r"),
        ('"Source Code" = "s"', "s"),
        ('GitHub = "g"\nrepository = "r"', "r"),
    ],
)
def test_repository_url(urls: str, found: str | None) -> None:
    raw_cfg = f'[project]\nversion = "1.0.0"\n[project.urls]\n{urls}\n'

    parsed = PyProjectTomlParser().parse(raw_cfg, Path("p.toml"))

    assert parsed.repository_url == found


@pytest.mark.parametrize(
    ("settings", "ignored"),
    [("", ()), ('[tool.bumper]\nignore-commits = ["ABC1234"]', ("abc1234",))],
)
def test_ignored_commits(settings: str, ignored: tuple[str, ...]) -> None:
    parser = PyProjectTomlParser()

    assert parser.ignored_commits(settings, Path("p.toml")) == ignored


@pytest.mark.parametrize("value", ['"abc1234"', '["abc"]', '["not-a-hash"]', "[1]"])
def test_rejects_invalid_ignored_commits(value: str) -> None:
    raw_cfg = f"[tool.bumper]\nignore-commits = {value}"

    with pytest.raises(ValueError, match="ignore-commits"):
        PyProjectTomlParser().ignored_commits(raw_cfg, Path("p.toml"))
