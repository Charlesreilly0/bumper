from collections.abc import Iterable

from bumper.domain.release.conventional_commit import ConventionalCommit
from bumper.domain.release.release_policy import ReleasePolicy
from bumper.domain.versioning.semver import SemVer, SemVerPart, VersionCore

_PATCH_TYPES = frozenset({"fix", "perf", "revert"})


class SemVerReleasePolicy(ReleasePolicy[SemVer]):
    """Tags such as v1.2.3 are releases; feat, fix, perf and revert commits raise them.

    Below 1.0.0 a breaking change bumps the minor version, so reaching 1.0.0
    is always a manual decision.
    """

    @property
    def initial_version(self) -> SemVer:
        return SemVer(VersionCore(0, 0, 0))

    def parse_version(self, text: str) -> SemVer:
        return SemVer.parse(text)

    def is_older(self, version: SemVer, other: SemVer) -> bool:
        return _order(version) < _order(other)

    def tag_for(self, version: SemVer) -> str:
        return f"v{version}"

    def latest_release(self, tags: Iterable[str]) -> tuple[str, SemVer] | None:
        releases = []
        for tag in tags:
            try:
                version = SemVer.parse(tag.removeprefix("v"))
            except ValueError:
                continue  # Not a version tag.
            if version.prerelease is None:
                releases.append((tag, version))
        return max(releases, key=lambda release: _order(release[1]), default=None)

    def next_version(
        self, current: SemVer, commits: Iterable[ConventionalCommit]
    ) -> SemVer:
        commits = list(commits)
        if any(commit.breaking for commit in commits):
            part = SemVerPart.MINOR if current.core.major == 0 else SemVerPart.MAJOR
        elif any(commit.type == "feat" for commit in commits):
            part = SemVerPart.MINOR
        elif any(commit.type in _PATCH_TYPES for commit in commits):
            part = SemVerPart.PATCH
        else:
            return current
        return current.bump(part)


def _order(version: SemVer) -> tuple[int, int, int, bool]:
    # A pre-release comes before its release. Pre-releases of the same version
    # are not ordered, because releases are never pre-releases.
    core = version.core
    return core.major, core.minor, core.patch, version.prerelease is None
