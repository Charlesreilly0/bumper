from pathlib import Path


class FileConfigStore:
    """Reads and writes config files. Implements ConfigLoader and ConfigWriter."""

    def load(self, path: Path) -> str:
        # newline="" keeps the file's own line endings.
        return path.read_text(encoding="utf-8", newline="")

    def write(self, path: Path, raw_cfg: str) -> None:
        path.write_text(raw_cfg, encoding="utf-8", newline="")
