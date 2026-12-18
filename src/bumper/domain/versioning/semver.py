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
# Pre-release stages in release order. Aliases share a rank.
_RANKS = {
    "alpha": 0,
    "a": 0,
    "beta": 1,
    "b": 1,
    "rc": 2,
    "c": 2,
    "pre": 2,
    "preview": 2,
}
_STAGE = re.compile(
    r"(?P<label>[a-z]+)(?:(?P<sep>[.-]?)(?P<number>\d+))?", re.IGNORECASE
)
_CORE = re.compile(rf"({_NUMBER})\.({_NUMBER})\.({_NUMBER})", re.ASCII)
# Only splits the text apart. Each type validates its own value.
_PARTS = re.compile(r"(?P<core>[^-+]*)(?:-(?P<prerelease>[^+]*))?(?:\+(?P<build>.*))?")


class SemVerPart(StrEnum):
    MAJOR = "major"
    MINOR = "minor"
    PATCH = "patch"
    ALPHA = "alpha"
    BETA = "beta"
    RC = "rc"
    STABLE = "stable"
    BUILD = "build"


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
            case _:
                raise ValueError(f"{part} is not part of MAJOR.MINOR.PATCH")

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

    def advance(self, stage: SemVerPart) -> Self:
        """Return the next pre-release at this stage or a later one."""
        match = _STAGE.fullmatch(self.value)
        if match is None or match["label"].lower() not in _RANKS:
            raise ValueError(f"Cannot bump dev release {self.value!r} to {stage}")
        current, target = _RANKS[match["label"].lower()], _RANKS[stage]
        if target < current:
            raise ValueError(f"Moving from {self.value!r} to {stage} goes backwards")
        if target > current:
            return type(self)(f"{stage}.1")
        number = int(match["number"] or 0) + 1
        sep = "." if match["number"] is None else match["sep"]
        return type(self)(f"{match['label']}{sep}{number}")


@dataclass(frozen=True)
class Build(VersionSuffix):
    """Build metadata, such as +build.5."""

    prefix = "+"
    pattern = re.compile(r"[0-9a-z]+(?:[.-][0-9a-z]+)*", re.ASCII | re.IGNORECASE)

    def advance(self) -> Self:
        """Return this build with its trailing number increased."""
        match = re.fullmatch(r"(.*?)(\d+)", self.value, re.ASCII)
        if match is None:
            raise ValueError(f"Build {self.value!r} does not end in a number")
        head, number = match.groups()
        return type(self)(f"{head}{int(number) + 1:0{len(number)}}")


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

    def bump(self, *parts: SemVerPart) -> Self:
        """Return the next version, applying each part in turn.

        MAJOR, MINOR, PATCH and STABLE give a release with no suffix. A
        pre-release is finished rather than skipped: a patch bump turns
        1.2.3-rc.1 into 1.2.3.

        ALPHA, BETA and RC move a pre-release forward and drop any build. To
        start one, raise the version in the same call: MINOR, RC turns 1.2.3
        into 1.3.0-rc.1.

        BUILD changes only the build.
        """
        if not parts:
            raise ValueError("Nothing to bump")
        version = self
        for part in parts:
            version = version._bump_part(part, raised=version.core != self.core)
        return version

    def _bump_part(self, part: SemVerPart, *, raised: bool) -> Self:
        cls, core = type(self), self.core
        match part:
            case SemVerPart.BUILD:
                build = self.build.advance() if self.build else Build("build.1")
                return cls(core, self.prerelease, build)
            case SemVerPart.ALPHA | SemVerPart.BETA | SemVerPart.RC:
                if self.prerelease is not None:
                    return cls(core, self.prerelease.advance(part))
                if not raised:
                    raise ValueError(
                        f"{self} is already released: "
                        f"bump major, minor or patch along with {part}"
                    )
                return cls(core, PreRelease(f"{part}.1"))
            case SemVerPart.STABLE:
                if self.prerelease is None:
                    raise ValueError(f"{self} is already stable")
                return cls(core)

        finishes_prerelease = self.prerelease is not None and (
            part == SemVerPart.PATCH
            or (part == SemVerPart.MINOR and core.patch == 0)
            or (part == SemVerPart.MAJOR and core.minor == core.patch == 0)
        )
        return cls(core if finishes_prerelease else core.bump(part))

    def __str__(self) -> str:
        return f"{self.core}{self.prerelease or ''}{self.build or ''}"
