from pathlib import Path
from typing import Protocol


class ConfigWriter(Protocol):
    def write(self, path: Path, raw_cfg: str) -> None: ...
