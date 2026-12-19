import re
from pathlib import Path

from bumper.infrastructure.release.git_command import run_git

# Only GitHub, as other hosts address pull requests differently.
_GITHUB_REMOTE = re.compile(
    r"(?:https://(?:[^@/]*@)?|ssh://git@|git@)github\.com[:/]"
    r"(?P<path>[\w.-]+/[\w.-]+?)(?:\.git)?/?"
)


class GitCliHistory:
    """Reads history with the git command. Implements the GitHistory port."""

    def tags(self, repo: Path) -> list[str]:
        return run_git(repo, "tag", "--merged", "HEAD").splitlines()

    def is_merging(self, repo: Path) -> bool:
        merge_head = run_git(repo, "rev-parse", "--git-path", "MERGE_HEAD").strip()
        return (repo / merge_head).exists()

    def commit_messages(self, repo: Path, since: str | None) -> list[str]:
        # A shallow clone would silently give the wrong version.
        if run_git(repo, "rev-parse", "--is-shallow-repository").strip() == "true":
            raise ValueError(f"{repo} is a shallow clone; fetch the full history")
        revisions = "HEAD" if since is None else f"refs/tags/{since}..HEAD"
        output = run_git(
            repo, "log", "--no-merges", "-z", "--format=%B", revisions, "--"
        )
        return [message for message in output.split("\0") if message]

    def web_url(self, repo: Path) -> str | None:
        if "origin" not in run_git(repo, "remote").splitlines():
            return None
        remote = run_git(repo, "remote", "get-url", "origin").strip()
        match = _GITHUB_REMOTE.fullmatch(remote)
        # Rebuilt from the path alone, as a remote can hold an access token.
        return f"https://github.com/{match['path']}" if match else None
