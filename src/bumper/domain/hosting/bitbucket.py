import re
from dataclasses import dataclass

from bumper.domain.hosting.repository_host import RepositoryHost

# Bitbucket writes "(pull request #12)". A bare "(#12)" may mean something else.
_PULL_REQUEST = re.compile(r"\(pull request #(\d+)\)")


@dataclass(frozen=True)
class Bitbucket(RepositoryHost):
    url: str

    def link_references(self, text: str) -> str:
        link = rf"([pull request #\1]({self.url}/pull-requests/\1))"
        return _PULL_REQUEST.sub(link, text)
