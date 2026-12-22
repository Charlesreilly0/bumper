import re
from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar, Self

from bumper.domain.versioning.version import Version

# Semantic Versioning (https://semver.org), with suffixes limited to the ones
# Python packaging (PEP 440) also accepts.
_NUMBER = r"(?:0|[1-9]\d*)"
_PRE = rf"(?:alpha|beta|preview|pre|rc|a|b|c)(?:[.-]?{_NUMBER})?"
_DEV = rf"dev(?:[.-]?{_NUMBER})?"
_CORE = re.compile(rf"({_NUMBER})\.({_NUMBER})\.({_NUMBER})", re.ASCII)
# Only splits the text apart. Each type validates its own value.
_PARTS = re.compile(r"(?P<core>[^-+]*)(?:-(?P<prerelease>[^+]*))?(?:\+(?P<build>.*))?")


class SemVerPart(StrEnum):
    MAJOR = "major"
    MINOR = "minor"
    PATCH = "patch"


@dataclass(frozen=True)
class VersionCore:
    """The MAJOR.MINOR.PATCH numbers of a version."""

    major: int
    minor: int
    patch: int

    def __post_init__(self) -> None:
        if min(self.major, self.minor, self.patch) < 0:
            raise ValueError(f"Version numbers cannot be negative: {self!r}")

    @classmethod
    def parse(cls, text: str) -> Self:
        match = _CORE.fullmatch(text)
        if match is None:
            raise ValueError(f"Expected MAJOR.MINOR.PATCH, got {text!r}")
        return cls(*map(int, match.groups()))

    def bump(self, part: SemVerPart) -> Self:
        match part:
            case SemVerPart.MAJOR:
                return type(self)(self.major + 1, 0, 0)
            case SemVerPart.MINOR:
                return type(self)(self.major, self.minor + 1, 0)
            case SemVerPart.PATCH:
                return type(self)(self.major, self.minor, self.patch + 1)

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


@dataclass(frozen=True)
class VersionSuffix:
    """Base for the optional parts that follow the version core."""

    value: str

    prefix: ClassVar[str]
    pattern: ClassVar[re.Pattern[str]]

    def __post_init__(self) -> None:
        if self.pattern.fullmatch(self.value) is None:
            raise ValueError(f"Invalid {type(self).__name__}: {self.value!r}")

    def __str__(self) -> str:
        return f"{self.prefix}{self.value}"


@dataclass(frozen=True)
class PreRelease(VersionSuffix):
    """A version that comes before its release, such as -rc.1."""

    prefix = "-"
    pattern = re.compile(rf"{_PRE}(?:[.-]?{_DEV})?|{_DEV}", re.ASCII | re.IGNORECASE)


@dataclass(frozen=True)
class Build(VersionSuffix):
    """Build metadata, such as +build.5."""

    prefix = "+"
    pattern = re.compile(r"[0-9a-z]+(?:[.-][0-9a-z]+)*", re.ASCII | re.IGNORECASE)


@dataclass(frozen=True)
class SemVer(Version[SemVerPart]):
    """A MAJOR.MINOR.PATCH[-PRERELEASE][+BUILD] version."""

    core: VersionCore
    prerelease: PreRelease | None = None
    build: Build | None = None

    @classmethod
    def parse(cls, text: str) -> Self:
        match = _PARTS.fullmatch(text)
        if match is None:
            raise ValueError(f"Expected a semantic version, got {text!r}")
        prerelease, build = match["prerelease"], match["build"]
        return cls(
            VersionCore.parse(match["core"]),
            None if prerelease is None else PreRelease(prerelease),
            None if build is None else Build(build),
        )

    def bump(self, part: SemVerPart) -> Self:
        """Return the next release, which has no suffix.

        A pre-release is finished rather than skipped: a patch bump turns
        1.2.3-rc.1 into 1.2.3, and a minor bump turns 1.3.0-rc.1 into 1.3.0.
        """
        core = self.core
        finishes_prerelease = self.prerelease is not None and (
            part == SemVerPart.PATCH
            or (part == SemVerPart.MINOR and core.patch == 0)
            or (part == SemVerPart.MAJOR and core.minor == core.patch == 0)
        )
        return type(self)(core if finishes_prerelease else core.bump(part))

    def __str__(self) -> str:
        return f"{self.core}{self.prerelease or ''}{self.build or ''}"
