from pathlib import Path
from typing import Protocol


class ConfigLoader(Protocol):
    def load(self, path: Path) -> str: ...
