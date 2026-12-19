import re
from dataclasses import dataclass
from typing import Self

# https://www.conventionalcommits.org: type(scope)!: description
_HEADER = re.compile(
    r"(?P<type>\w+)(?:\((?P<scope>[^()\r\n]*)\))?(?P<bang>!)?: +(?P<description>\S.*)"
)
_BREAKING_FOOTER = re.compile(r"^BREAKING[ -]CHANGE: ", re.MULTILINE)
# A footer's text runs until the next footer, or the rule GitHub puts before
# its own footers when it squashes commits.
_BREAKING_NOTE = re.compile(
    r"""
    ^BREAKING[ -]CHANGE:\ (?P<text>.*?)
    (?=^(?:BREAKING[ ]CHANGE|[\w-]+)(?::\ |\ \#) | ^-{3,}$ | \Z)
    """,
    re.MULTILINE | re.DOTALL | re.VERBOSE,
)


@dataclass(frozen=True)
class ConventionalCommit:
    type: str
    description: str
    scope: str | None = None
    breaking: bool = False
    breaking_note: str | None = None  # What the footer says, if there is one.

    @classmethod
    def parse(cls, message: str) -> Self | None:
        """Return None if the message does not follow the convention."""
        header, _, body = "\n".join(message.strip().splitlines()).partition("\n")
        match = _HEADER.fullmatch(header.rstrip())
        if match is None:
            return None
        notes = [note["text"].strip() for note in _BREAKING_NOTE.finditer(body)]
        return cls(
            type=match["type"].lower(),
            description=match["description"],
            scope=match["scope"],
            breaking=bool(match["bang"] or _BREAKING_FOOTER.search(body)),
            breaking_note="\n\n".join(filter(None, notes)) or None,
        )
