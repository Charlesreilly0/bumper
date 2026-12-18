import re
from dataclasses import dataclass
from typing import Self

# https://www.conventionalcommits.org: type(scope)!: description
_HEADER = re.compile(
    r"(?P<type>\w+)(?:\((?P<scope>[^()\r\n]*)\))?(?P<bang>!)?: +(?P<description>\S.*)"
)
_BREAKING_FOOTER = re.compile(r"^BREAKING[ -]CHANGE: ", re.MULTILINE)


@dataclass(frozen=True)
class ConventionalCommit:
    type: str
    description: str
    scope: str | None = None
    breaking: bool = False

    @classmethod
    def parse(cls, message: str) -> Self | None:
        """Return None if the message does not follow the convention."""
        header, _, body = message.strip().partition("\n")
        match = _HEADER.fullmatch(header.rstrip())
        if match is None:
            return None
        return cls(
            type=match["type"].lower(),
            description=match["description"],
            scope=match["scope"],
            breaking=bool(match["bang"] or _BREAKING_FOOTER.search(body)),
        )
