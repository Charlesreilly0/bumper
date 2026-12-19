from pathlib import Path
from typing import Protocol


class LockUpdater(Protocol):
    def update(self, repo: Path) -> None:
        """Bring any lock file in line with the config file."""
        ...
