import re
from dataclasses import dataclass

from bumper.domain.hosting.repository_host import RepositoryHost

# GitHub adds "(#12)" to the title of a squashed pull request.
_PULL_REQUEST = re.compile(r"\(#(\d+)\)")


@dataclass(frozen=True)
class GitHub(RepositoryHost):
    url: str

    def link_references(self, text: str) -> str:
        return _PULL_REQUEST.sub(rf"([#\1]({self.url}/pull/\1))", text)
