from abc import abstractmethod
from collections.abc import Iterable
from typing import Any, Protocol

from bumper.domain.release.conventional_commit import ConventionalCommit
from bumper.domain.versioning.version import Version


class ReleasePolicy[VersionT: Version[Any]](Protocol):
    """Decides which version a set of commits leads to."""

    @property
    @abstractmethod
    def initial_version(self) -> VersionT:
        """The version to start from when nothing has been released."""

    @abstractmethod
    def parse_version(self, text: str) -> VersionT:
        """Raise ValueError if text is not a version this policy understands."""

    @abstractmethod
    def is_older(self, version: VersionT, other: VersionT) -> bool:
        """Return True if version comes before other."""

    @abstractmethod
    def tag_for(self, version: VersionT) -> str:
        """Return the tag name that marks a release of this version."""

    @abstractmethod
    def latest_release(self, tags: Iterable[str]) -> tuple[str, VersionT] | None:
        """Return the tag and version of the newest release, if there is one."""

    @abstractmethod
    def next_version(
        self, current: VersionT, commits: Iterable[ConventionalCommit]
    ) -> VersionT:
        """Return current unchanged if no commit calls for a release."""
