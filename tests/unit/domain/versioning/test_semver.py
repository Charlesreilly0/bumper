import pytest

from bumper.domain.versioning.semver import (
    Build,
    PreRelease,
    SemVer,
    SemVerPart,
    VersionCore,
)


def bump(text: str, parts: str) -> str:
    return str(SemVer.parse(text).bump(*map(SemVerPart, parts.split())))


@pytest.mark.parametrize(
    ("text", "parts", "expected"),
    [
        ("1.2.3", "major", "2.0.0"),
        ("1.2.3", "minor", "1.3.0"),
        ("1.2.3", "patch", "1.2.4"),
        ("1.2.3+build.5", "patch", "1.2.4"),
        ("1.2.3-rc.1", "patch", "1.2.3"),
        ("1.2.3-rc.1", "minor", "1.3.0"),
        ("1.3.0-rc.1", "minor", "1.3.0"),
        ("1.3.0-rc.1", "major", "2.0.0"),
        ("2.0.0-rc.1+build.5", "major", "2.0.0"),
        ("1.2.3-rc.1", "rc", "1.2.3-rc.2"),
        ("1.2.3-rc", "rc", "1.2.3-rc.1"),
        ("1.2.3-b2", "beta", "1.2.3-b3"),
        ("1.2.3-alpha.4", "beta", "1.2.3-beta.1"),
        ("1.2.3-rc.1+build.5", "rc", "1.2.3-rc.2"),
        ("1.2.3-rc.2", "stable", "1.2.3"),
        ("1.2.3", "minor rc", "1.3.0-rc.1"),
        ("1.2.3-rc.2", "major beta", "2.0.0-beta.1"),
        ("1.2.3", "build", "1.2.3+build.1"),
        ("1.2.3-rc.1+build.09", "build", "1.2.3-rc.1+build.10"),
    ],
)
def test_bump(text: str, parts: str, expected: str) -> None:
    assert bump(text, parts) == expected


@pytest.mark.parametrize(
    ("text", "parts"),
    [
        ("1.2.3", ""),
        ("1.2.3", "rc"),
        ("1.2.3", "stable"),
        ("1.2.3-rc.1", "beta"),
        ("1.2.3-dev.1", "alpha"),
        ("1.3.0-rc.2", "minor rc"),
        ("1.2.3+abc", "build"),
    ],
)
def test_rejects_impossible_bumps(text: str, parts: str) -> None:
    with pytest.raises(ValueError):
        bump(text, parts)


@pytest.mark.parametrize(
    "text",
    [
        "1.2.3",
        "1.2.3-rc.1",
        "1.2.3+build.5",
        "1.2.3-rc.1+build.5",
        "1.2.3-alpha",
        "1.2.3-b2",
        "1.2.3-dev.1",
        "1.2.3-rc.1.dev.2",
    ],
)
def test_parse_round_trips(text: str) -> None:
    assert str(SemVer.parse(text)) == text


def test_suffixes_default_to_none() -> None:
    version = SemVer.parse("1.2.3")

    assert version.prerelease is None
    assert version.build is None


@pytest.mark.parametrize(
    "text",
    [
        "1.2",
        "1.2.3rc1",
        "v1.2.3",
        "01.2.3",
        "1.2.3-",
        "1.2.3+",
        "1.2.3-foo",
        "1.2.3-rc.1.foo",
        "1.2.3-1",
        "1.2.3-post.1",
        "1.2.3+a--b",
    ],
)
def test_rejects_unsupported_format(text: str) -> None:
    with pytest.raises(ValueError):
        SemVer.parse(text)


@pytest.mark.parametrize(
    ("cls", "args"),
    [
        (VersionCore, (-1, 2, 3)),
        (PreRelease, ("foo",)),
        (PreRelease, ("",)),
        (PreRelease, ("rc.1+build",)),
        (Build, ("a--b",)),
    ],
)
def test_constructors_validate(cls: type, args: tuple[object, ...]) -> None:
    with pytest.raises(ValueError):
        cls(*args)
