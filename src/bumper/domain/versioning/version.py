from abc import abstractmethod
from enum import StrEnum
from typing import Protocol, Self


class Version[PartT: StrEnum](Protocol):
    """A version format. PartT names the parts that can be bumped."""

    @classmethod
    @abstractmethod
    def parse(cls, text: str) -> Self:
        """Raise ValueError if text is not in this format."""

    @abstractmethod
    def bump(self, *parts: PartT) -> Self:
        """Return the next version, leaving this one unchanged."""

    @abstractmethod
    def __str__(self) -> str:
        """Return the text to write back to the config file."""
