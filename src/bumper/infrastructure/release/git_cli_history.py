from pathlib import Path

from bumper.domain.release.commit import Commit
from bumper.infrastructure.release.git_command import run_git


class GitCliHistory:
    """Reads history with the git command. Implements the GitHistory port."""

    def tags(self, repo: Path) -> list[str]:
        return run_git(repo, "tag", "--merged", "HEAD").splitlines()

    def is_merging(self, repo: Path) -> bool:
        merge_head = run_git(repo, "rev-parse", "--git-path", "MERGE_HEAD").strip()
        return (repo / merge_head).exists()

    def commits(self, repo: Path, since: str | None) -> list[Commit]:
        # A shallow clone would silently give the wrong version.
        if run_git(repo, "rev-parse", "--is-shallow-repository").strip() == "true":
            raise ValueError(f"{repo} is a shallow clone; fetch the full history")
        revisions = "HEAD" if since is None else f"refs/tags/{since}..HEAD"
        output = run_git(
            repo, "log", "--no-merges", "-z", "--format=%H%n%B", revisions, "--"
        )
        records = (record.partition("\n") for record in output.split("\0") if record)
        return [Commit(sha, message) for sha, _, message in records]

    def remote_url(self, repo: Path) -> str | None:
        if "origin" not in run_git(repo, "remote").splitlines():
            return None
        return run_git(repo, "remote", "get-url", "origin").strip()
