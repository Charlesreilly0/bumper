import subprocess
from pathlib import Path


class GitCliHistory:
    """Reads history with the git command. Implements the GitHistory port."""

    def tags(self, repo: Path) -> list[str]:
        return self._git(repo, "tag", "--merged", "HEAD").splitlines()

    def commit_messages(self, repo: Path, since: str | None) -> list[str]:
        # A shallow clone would silently give the wrong version.
        if self._git(repo, "rev-parse", "--is-shallow-repository").strip() == "true":
            raise ValueError(f"{repo} is a shallow clone; fetch the full history")
        revisions = "HEAD" if since is None else f"refs/tags/{since}..HEAD"
        output = self._git(repo, "log", "-z", "--format=%B", revisions, "--")
        return [message for message in output.split("\0") if message]

    @staticmethod
    def _git(repo: Path, *args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            raise ValueError(f"git {args[0]} failed: {result.stderr.strip()}")
        return result.stdout
