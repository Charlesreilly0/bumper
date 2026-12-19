import re
from dataclasses import dataclass, replace
from typing import Self

# https://www.conventionalcommits.org: type(scope)!: description
_HEADER = re.compile(
    r"(?P<type>\w+)(?:\((?P<scope>[^()\r\n]*)\))?(?P<bang>!)?: +(?P<description>\S.*)"
)
_BREAKING_FOOTER = re.compile(r"^BREAKING[ -]CHANGE: ", re.MULTILINE)
# The titles git and GitHub give a revert, and the revert of a revert. GitHub
# adds the number of each pull request after the closing quote.
_REVERT = re.compile(
    r'(?P<verb>Revert|Reapply) "(?P<subject>.+)"(?P<numbers>(?: \([#!]\d+\))*)'
)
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
        commit = cls._parse_header(header.rstrip())
        if commit is None:
            return None
        notes = [note["text"].strip() for note in _BREAKING_NOTE.finditer(body)]
        return replace(
            commit,
            breaking=commit.breaking or bool(_BREAKING_FOOTER.search(body)),
            breaking_note="\n\n".join(filter(None, notes)) or None,
        )

    @classmethod
    def _parse_header(cls, header: str) -> Self | None:
        if revert := _REVERT.fullmatch(header):
            subject, numbers = revert["subject"], revert["numbers"]
            # Reapplying a change counts the same as making it.
            if revert["verb"] == "Reapply" and (again := cls._parse_header(subject)):
                return replace(again, description=again.description + numbers)
            return cls(type="revert", description=subject + numbers)

        match = _HEADER.fullmatch(header)
        if match is None:
            return None
        return cls(
            type=match["type"].lower(),
            description=match["description"],
            scope=match["scope"],
            breaking=bool(match["bang"]),
        )
