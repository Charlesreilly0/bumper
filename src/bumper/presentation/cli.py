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
from bumper.domain.versioning.semver import SemVer
from bumper.infrastructure.config.file_config_store import FileConfigStore
from bumper.infrastructure.config.pyproject_toml_parser import PyProjectTomlParser
from bumper.infrastructure.config.uv_lock_updater import UvLockUpdater
from bumper.infrastructure.release.commit_message_file import read_commit_message
from bumper.infrastructure.release.git_cli_history import GitCliHistory
from bumper.infrastructure.release.git_cli_repository import GitCliRepository


def main(argv: list[str] | None = None) -> int:
    args = _arguments().parse_args(argv)
    try:
        return int(args.run(args))
    except (OSError, ValueError) as error:
        print(f"bumper: error: {error}", file=sys.stderr)
        return 1


_POLICY = SemVerReleasePolicy()


def _determine() -> DetermineVersion[SemVer]:
    return DetermineVersion(
        GitCliHistory(), _POLICY, FileConfigStore(), PyProjectTomlParser()
    )


def _apply() -> ApplyVersion[SemVer]:
    store = FileConfigStore()
    return ApplyVersion(_determine(), _POLICY, store, PyProjectTomlParser(), store)


def _prepare() -> PrepareRelease[SemVer]:
    store, toml = FileConfigStore(), PyProjectTomlParser()
    changelog = WriteChangelog(store, ConfigReader(store, toml), store, GitCliHistory())
    return PrepareRelease(
        _apply(), _POLICY, GitCliRepository(), UvLockUpdater(), changelog
    )


def _tag() -> TagRelease[SemVer]:
    reader = ConfigReader(FileConfigStore(), PyProjectTomlParser())
    return TagRelease(_POLICY, GitCliRepository(), reader)


def _check_message(args: argparse.Namespace) -> int:
    message = read_commit_message(args.file)
    CheckMessage(GitCliHistory()).execute(args.repo, message)
    return 0


def _next(args: argparse.Namespace) -> int:
    print(_determine().execute(args.repo).version)
    return 0


def _apply_version(args: argparse.Namespace) -> int:
    result = _apply().execute(args.repo)
    if result.changed:
        print(f"{result.previous} -> {result.current}")
    else:
        print(f"{result.current} is already up to date")
    return 0


# The next three print only their result, so that CI can capture it.
def _notes(args: argparse.Namespace) -> int:
    store = FileConfigStore()
    reader = ConfigReader(store, PyProjectTomlParser())
    notes = ReadReleaseNotes(store, reader).execute(args.repo, args.version)
    print(notes) if notes else print("No notes", file=sys.stderr)
    return 0


def _tag_current_commit(args: argparse.Namespace) -> int:
    tag = _tag().execute(args.repo)
    print(tag) if tag else print("Nothing to tag", file=sys.stderr)
    return 0


def _prepare_release(args: argparse.Namespace) -> int:
    prepared = _prepare().execute(args.repo)
    if prepared.changed:
        print(prepared.current)
    else:
        print("Nothing to release", file=sys.stderr)
    return 0


def _release(args: argparse.Namespace) -> int:
    reader = ConfigReader(FileConfigStore(), PyProjectTomlParser())
    release = Release(_prepare(), _tag(), GitCliRepository(), reader)
    try:
        released = release.execute(args.repo, args.branch)
    except ReleaseNotReadyError as reason:
        if not args.hook:
            raise
        print(f"bumper: release skipped: {reason}")
        return 0
    _report_release(released)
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
    ).set_defaults(run=_next)
    commands.add_parser(
        "apply", parents=[common], help="write that version to pyproject.toml"
    ).set_defaults(run=_apply_version)
    commands.add_parser(
        "prepare",
        parents=[common],
        help="write that version and the lock file for a release pull request",
    ).set_defaults(run=_prepare_release)
    commands.add_parser(
        "tag",
        parents=[common],
        help="tag the current commit if its version has no tag",
    ).set_defaults(run=_tag_current_commit)
    notes = commands.add_parser(
        "notes",
        parents=[common],
        help="show what the changelog says about a version",
    )
    notes.add_argument(
        "version", nargs="?", help="version to show (default: the current one)"
    )
    notes.set_defaults(run=_notes)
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
    release.set_defaults(run=_release)
    check = commands.add_parser(
        "check-message",
        parents=[common],
        help="check a commit message, for a commit-msg hook",
    )
    check.add_argument("file", type=Path, help="file holding the message")
    check.set_defaults(run=_check_message)
    return parser


if __name__ == "__main__":
    sys.exit(main())
