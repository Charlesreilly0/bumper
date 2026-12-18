from dataclasses import dataclass
from typing import Any


@dataclass
class ConfigFile:
    """Represents a configuration file."""

    path: str
    content: dict[str, Any]
