import re
from dataclasses import dataclass

from bumper.domain.hosting.repository_host import RepositoryHost

# GitLab writes merge requests as "!12" and issues as "#12".
_REFERENCE = re.compile(r"\((?P<mark>[!#])(?P<number>\d+)\)")
_PAGES = {"!": "merge_requests", "#": "issues"}


@dataclass(frozen=True)
class GitLab(RepositoryHost):
    url: str

    def link_references(self, text: str) -> str:
        return _REFERENCE.sub(self._link, text)

    def _link(self, match: re.Match[str]) -> str:
        mark, number = match["mark"], match["number"]
        return f"([{mark}{number}]({self.url}/-/{_PAGES[mark]}/{number}))"
