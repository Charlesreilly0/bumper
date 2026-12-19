from abc import abstractmethod
from typing import Protocol


class RepositoryHost(Protocol):
    """A service hosting a repository, which knows the addresses of its pages."""

    @abstractmethod
    def link_references(self, text: str) -> str:
        """Return text with references, such as "(#12)", turned into links."""
