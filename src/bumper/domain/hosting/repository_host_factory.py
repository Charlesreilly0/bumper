import re

from bumper.domain.hosting.repository_host import RepositoryHost

# https://host/path, ssh://git@host/path or git@host:path
_ADDRESS = re.compile(
    r"(?:https://(?:[^@/]*@)?|ssh://git@|git@)(?P<domain>[\w.-]+)(?::\d+)?[:/]"
    r"(?P<path>[\w./-]+?)(?:\.git)?/?"
)
# Each domain's references, and whether its repositories can sit in nested groups.
# GitHub adds "(#12)" to the title of a squashed pull request. GitLab writes
# merge requests as "!12" and issues as "#12". Bitbucket writes "(pull request
# #12)", and a bare "(#12)" may mean something else.
_HOSTS: dict[str, tuple[tuple[tuple[re.Pattern[str], str], ...], bool]] = {
    "github.com": (
        ((re.compile(r"\(#(\d+)\)"), r"([#\1]({url}/pull/\1))"),),
        False,
    ),
    "gitlab.com": (
        (
            (re.compile(r"\(!(\d+)\)"), r"([!\1]({url}/-/merge_requests/\1))"),
            (re.compile(r"\(#(\d+)\)"), r"([#\1]({url}/-/issues/\1))"),
        ),
        True,
    ),
    "bitbucket.org": (
        (
            (
                re.compile(r"\(pull request #(\d+)\)"),
                r"([pull request #\1]({url}/pull-requests/\1))",
            ),
        ),
        False,
    ),
}


def repository_host(address: str) -> RepositoryHost | None:
    """Return the host of a repository's address, or None if it is not known."""
    match = _ADDRESS.fullmatch(address)
    if match is None or match["domain"] not in _HOSTS:
        return None
    references, nested = _HOSTS[match["domain"]]
    parts = match["path"].split("/")
    if len(parts) < 2 or (len(parts) > 2 and not nested):
        return None
    # Rebuilt from its parts, as an address can hold an access token.
    return RepositoryHost(f"https://{match['domain']}/{match['path']}", references)
