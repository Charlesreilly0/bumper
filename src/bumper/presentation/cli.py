import argparse
import sys
from pathlib import Path

from bumper.application.config_reader import ConfigReader
from bumper.application.use_cases.apply_version import ApplyVersion
from bumper.application.use_cases.check_message import CheckMessage
from bumper.application.use_cases.determine_version import DetermineVersion
from bumper.application.use_cases.prepare_release import PrepareRelease
from bumper.application.use_cases.read_release_notes import ReadReleaseNotes
from bumper.application.use_cases.release import (
    Release,
    ReleaseNotReadyError,
    ReleaseResult,
)
from bumper.application.use_cases.tag_release import TagRelease
from bumper.application.use_cases.write_changelog import WriteChangelog
from bumper.domain.release.semver_release_policy import SemVerReleasePolicy
from bumper.infrastructure.config.file_config_store import FileConfigStore
from bumper.infrastructure.config.pyproject_toml_parser import PyProjectTomlParser
from bumper.infrastructure.config.uv_lock_updater import UvLockUpdater
from bumper.infrastructure.release.commit_message_file import read_commit_message
from bumper.infrastructure.release.git_cli_history import GitCliHistory
from bumper.infrastructure.release.git_cli_repository import GitCliRepository


def main(argv: list[str] | None = None) -> int:
    args = _arguments().parse_args(argv)
    policy = SemVerReleasePolicy()
    store, toml = FileConfigStore(), PyProjectTomlParser()
    reader = ConfigReader(store, toml)
    determine = DetermineVersion(GitCliHistory(), policy, store, toml)
    try:
        if args.command == "check-message":
            message = read_commit_message(args.file)
            CheckMessage(GitCliHistory()).execute(args.repo, message)
            return 0
        if args.command == "next":
            print(determine.execute(args.repo).version)
            return 0

        repository = GitCliRepository()
        apply = ApplyVersion(determine, policy, store, toml, store)
        changelog = WriteChangelog(store, reader, store, GitCliHistory())
        config = args.repo / "pyproject.toml"
        # These print only their result, so that CI can capture it.
        if args.command == "notes":
            read_notes = ReadReleaseNotes(store, reader)
            notes = read_notes.execute(args.repo, config, args.version)
            print(notes) if notes else print("No notes", file=sys.stderr)
            return 0
        if args.command == "tag":
            tagger = TagRelease(policy, repository, reader)
            tag = tagger.execute(args.repo, config)
            print(tag) if tag else print("Nothing to tag", file=sys.stderr)
            return 0
        prepare = PrepareRelease(apply, policy, repository, UvLockUpdater(), changelog)
        if args.command == "prepare":
            prepared = prepare.execute(args.repo, config)
            if prepared.changed:
                print(prepared.current)
            else:
                print("Nothing to release", file=sys.stderr)
            return 0
        if args.command == "release":
            tagger = TagRelease(policy, repository, reader)
            release = Release(prepare, tagger, repository, reader)
            try:
                released = release.execute(args.repo, config, args.branch)
            except ReleaseNotReadyError as reason:
                if not args.hook:
                    raise
                print(f"bumper: release skipped: {reason}")
                return 0
            _report_release(released)
            return 0
        result = apply.execute(args.repo, config)
    except (OSError, ValueError) as error:
        print(f"bumper: error: {error}", file=sys.stderr)
        return 1

    if result.changed:
        print(f"{result.previous} -> {result.current}")
    else:
        print(f"{result.current} is already up to date")
    return 0


def _report_release(result: ReleaseResult) -> None:
    if result.tag is None:
        print("Nothing to release")
    elif result.committed:
        print(f"Released {result.tag}")
    else:
        print(f"Tagged the current commit as {result.tag}")


def _arguments() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--repo",
        type=Path,
        default=Path(),
        help="folder holding pyproject.toml (default: current folder)",
    )
    parser = argparse.ArgumentParser(
        prog="bumper", description="Version a project from its git history."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "next", parents=[common], help="show the version git history implies"
    )
    commands.add_parser(
        "apply", parents=[common], help="write that version to pyproject.toml"
    )
    commands.add_parser(
        "prepare",
        parents=[common],
        help="write that version and the lock file for a release pull request",
    )
    commands.add_parser(
        "tag",
        parents=[common],
        help="tag the current commit if its version has no tag",
    )
    notes = commands.add_parser(
        "notes",
        parents=[common],
        help="show what the changelog says about a version",
    )
    notes.add_argument(
        "version", nargs="?", help="version to show (default: the current one)"
    )
    release = commands.add_parser(
        "release", parents=[common], help="write, commit and tag that version"
    )
    release.add_argument(
        "--branch",
        action="append",
        help="branch to release from, repeatable "
        "(default: [tool.bumper] release-branches, else main)",
    )
    release.add_argument(
        "--hook",
        action="store_true",
        help="for git hooks: skip quietly when not ready to release",
    )
    check = commands.add_parser(
        "check-message",
        parents=[common],
        help="check a commit message, for a commit-msg hook",
    )
    check.add_argument("file", type=Path, help="file holding the message")
    return parser


if __name__ == "__main__":
    sys.exit(main())
