import re
from collections.abc import Callable

from bumper.domain.hosting.bitbucket import Bitbucket
from bumper.domain.hosting.github import GitHub
from bumper.domain.hosting.gitlab import GitLab
from bumper.domain.hosting.repository_host import RepositoryHost

# https://host/path, ssh://git@host/path or git@host:path
_ADDRESS = re.compile(
    r"(?:https://(?:[^@/]*@)?|ssh://git@|git@)(?P<domain>[\w.-]+)(?::\d+)?[:/]"
    r"(?P<path>[\w./-]+?)(?:\.git)?/?"
)
# Each domain's host, and whether its repositories can sit in nested groups.
_HOSTS: dict[str, tuple[Callable[[str], RepositoryHost], bool]] = {
    "github.com": (GitHub, False),
    "gitlab.com": (GitLab, True),
    "bitbucket.org": (Bitbucket, False),
}


def repository_host(address: str) -> RepositoryHost | None:
    """Return the host of a repository's address, or None if it is not known."""
    match = _ADDRESS.fullmatch(address)
    if match is None or match["domain"] not in _HOSTS:
        return None
    host, nested = _HOSTS[match["domain"]]
    parts = match["path"].split("/")
    if len(parts) < 2 or (len(parts) > 2 and not nested):
        return None
    # Rebuilt from its parts, as an address can hold an access token.
    return host(f"https://{match['domain']}/{match['path']}")
