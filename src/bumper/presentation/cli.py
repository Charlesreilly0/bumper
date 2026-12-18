import argparse
import sys
from pathlib import Path

from bumper.application.use_cases.apply_version import ApplyVersion
from bumper.application.use_cases.determine_version import DetermineVersion
from bumper.domain.release.semver_release_policy import SemVerReleasePolicy
from bumper.infrastructure.config.file_config_store import FileConfigStore
from bumper.infrastructure.config.pyproject_toml_parser import PyProjectTomlParser
from bumper.infrastructure.release.git_cli_history import GitCliHistory


def main(argv: list[str] | None = None) -> int:
    args = _arguments().parse_args(argv)
    policy = SemVerReleasePolicy()
    determine = DetermineVersion(GitCliHistory(), policy)
    try:
        if args.command == "next":
            print(determine.execute(args.repo))
            return 0

        store = FileConfigStore()
        apply = ApplyVersion(determine, policy, store, PyProjectTomlParser(), store)
        result = apply.execute(args.repo, args.repo / "pyproject.toml")
    except (OSError, ValueError) as error:
        print(f"bumper: error: {error}", file=sys.stderr)
        return 1

    if result.changed:
        print(f"{result.previous} -> {result.current}")
    else:
        print(f"{result.current} is already up to date")
    return 0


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
    return parser
