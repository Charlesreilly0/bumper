from pathlib import Path

from bumper.application.ports.config.config_loader import ConfigLoader
from bumper.application.ports.config.config_parser import ConfigParser
from bumper.domain.config.pyproject_toml import PyProjectToml


class ConfigReader:
    """Reads the settings from a config file."""

    def __init__(self, loader: ConfigLoader, parser: ConfigParser) -> None:
        self._loader = loader
        self._parser = parser

    def read(self, config: Path) -> PyProjectToml:
        return self._parser.parse(self._loader.load(config), config)
