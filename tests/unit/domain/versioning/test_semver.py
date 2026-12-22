import pytest

from bumper.domain.versioning.semver import (
    Build,
    PreRelease,
    SemVer,
    SemVerPart,
    VersionCore,
)


@pytest.mark.parametrize(
    ("text", "part", "expected"),
    [
        ("1.2.3", SemVerPart.MAJOR, "2.0.0"),
        ("1.2.3", SemVerPart.MINOR, "1.3.0"),
        ("1.2.3", SemVerPart.PATCH, "1.2.4"),
        ("1.2.3+build.5", SemVerPart.PATCH, "1.2.4"),
        ("1.2.3-rc.1", SemVerPart.PATCH, "1.2.3"),
        ("1.2.3-rc.1", SemVerPart.MINOR, "1.3.0"),
        ("1.3.0-rc.1", SemVerPart.MINOR, "1.3.0"),
        ("1.3.0-rc.1", SemVerPart.MAJOR, "2.0.0"),
        ("2.0.0-rc.1+build.5", SemVerPart.MAJOR, "2.0.0"),
    ],
)
def test_bump(text: str, part: SemVerPart, expected: str) -> None:
    assert str(SemVer.parse(text).bump(part)) == expected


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
