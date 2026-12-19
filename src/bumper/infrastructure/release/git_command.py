import os
import subprocess
from pathlib import Path


def run_git(repo: Path, *args: str, env: dict[str, str] | None = None) -> str:
    """Run git in repo and return its output, raising ValueError on failure."""
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        env={**os.environ, **env} if env else None,
    )
    if result.returncode != 0:
        # Commit hooks often report on stdout rather than stderr.
        details = f"{result.stdout}{result.stderr}".strip()
        raise ValueError(f"git {args[0]} failed: {details}")
    return result.stdout
