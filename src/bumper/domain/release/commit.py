from dataclasses import dataclass


@dataclass(frozen=True)
class Commit:
    """A commit as git records it, whether or not it follows the convention."""

    sha: str
    message: str
