from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bumper.application.config_reader import CONFIG
from bumper.application.ports.config.config_loader import ConfigLoader
from bumper.application.ports.config.config_parser import ConfigParser
from bumper.application.ports.release.git_history import GitHistory
from bumper.domain.release.commit import Commit
from bumper.domain.release.conventional_commit import ConventionalCommit
from bumper.domain.release.release_policy import ReleasePolicy
from bumper.domain.release.revert import without_reverted
from bumper.domain.versioning.version import Version


@dataclass(frozen=True)
class ProposedRelease[VersionT: Version[Any]]:
    version: VersionT
    commits: tuple[ConventionalCommit, ...]  # Those since the latest release.


class DetermineVersion[VersionT: Version[Any]]:
    def __init__(
        self,
        history: GitHistory,
        policy: ReleasePolicy[VersionT],
        loader: ConfigLoader,
        parser: ConfigParser,
    ) -> None:
        self._history = history
        self._policy = policy
        self._loader = loader
        self._parser = parser

    def execute(self, repo: Path) -> ProposedRelease[VersionT]:
        release = self._policy.latest_release(self._history.tags(repo))
        tag, current = release or (None, self._policy.initial_version)
        ignored = self._ignored(repo)
        listed = [
            commit
            for commit in self._history.commits(repo, since=tag)
            if not commit.sha.startswith(ignored)
        ]
        commits = self._parse(without_reverted(listed))
        version = self._policy.next_version(current, commits)
        return ProposedRelease(version, tuple(commits))

    def _ignored(self, repo: Path) -> tuple[str, ...]:
        config = repo / CONFIG
        try:
            raw_cfg = self._loader.load(config)
        except FileNotFoundError:
            return ()
        return self._parser.ignored_commits(raw_cfg, config)

    @staticmethod
    def _parse(commits: list[Commit]) -> list[ConventionalCommit]:
        """Parse every message, since skipping one could hide a real change."""
        parsed, invalid = [], []
        for commit in commits:
            if conventional := ConventionalCommit.parse(commit.message):
                parsed.append(conventional)
            else:
                invalid.append(commit)

        if invalid:
            listed = "".join(
                f"\n  {commit.sha[:12]} {commit.message.strip().partition(chr(10))[0]}"
                for commit in invalid
            )
            hashes = ", ".join(f'"{commit.sha[:12]}"' for commit in invalid)
            raise ValueError(
                f"These commits are not conventional commits:{listed}\n"
                "Reword them, tag a release that includes them, or skip them by "
                "adding this under [tool.bumper] in pyproject.toml:\n"
                f"  ignore-commits = [{hashes}]"
            )
        return parsed
