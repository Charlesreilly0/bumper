import re
from dataclasses import dataclass


@dataclass(frozen=True)
class RepositoryHost:
    """A repository on a hosting service, which knows the addresses of its pages."""

    url: str
    # Each reference as written in a title, and the link to put in its place.
    # The link may use {url} and the groups of the reference.
    references: tuple[tuple[re.Pattern[str], str], ...]

    def link_references(self, text: str) -> str:
        """Return text with references, such as "(#12)", turned into links."""
        for pattern, link in self.references:
            # The address is built from word characters, so it holds no backslash.
            text = pattern.sub(link.replace("{url}", self.url), text)
        return text
