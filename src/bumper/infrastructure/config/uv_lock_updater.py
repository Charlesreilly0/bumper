import subprocess
from pathlib import Path


class UvLockUpdater:
    """Updates uv.lock. Implements the LockUpdater port."""

    def update(self, repo: Path) -> None:
        if not (repo / "uv.lock").exists():
            return
        result = subprocess.run(
            ["uv", "--directory", str(repo), "lock"],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            raise ValueError(f"uv lock failed: {result.stderr.strip()}")
