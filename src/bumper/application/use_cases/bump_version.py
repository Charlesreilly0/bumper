from enum import StrEnum
from pathlib import Path

from bumper.application.ports.config.config_loader import ConfigLoader
from bumper.application.ports.config.config_parser import ConfigParser
from bumper.application.ports.config.config_writer import ConfigWriter
from bumper.domain.versioning.version import Version


class BumpVersion[PartT: StrEnum]:
    def __init__(
        self,
        loader: ConfigLoader,
        parser: ConfigParser,
        writer: ConfigWriter,
        version_type: type[Version[PartT]],
    ) -> None:
        self._loader = loader
        self._parser = parser
        self._writer = writer
        self._version_type = version_type

    def execute(self, path: Path, *parts: PartT) -> Version[PartT]:
        raw_cfg = self._loader.load(path)
        current = self._version_type.parse(self._parser.parse(raw_cfg, path).version)
        new = current.bump(*parts)
        self._writer.write(path, self._parser.with_version(raw_cfg, str(new)))
        return new
