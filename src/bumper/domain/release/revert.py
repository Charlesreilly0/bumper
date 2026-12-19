import re
from collections.abc import Callable, Sequence

from bumper.domain.release.commit import Commit

# Titles such as 'Revert "feat: a" (#4)', or a conventional "revert: a".
_TITLE = re.compile(
    r'(?:(?P<verb>Revert|Reapply) "(?P<subject>.+)"(?: \([#!]\d+\))*'
    r"|revert(?:\([^()]*\))?!?: .*)"
)
# Git names the commit it reverts. GitHub's revert button names the pull request.
_HASH = re.compile(r"^This reverts commit ([0-9a-f]{7,64})", re.MULTILINE)
_PULL_REQUEST = re.compile(r"^Reverts (?:[\w./-]+)?([#!]\d+)\b", re.MULTILINE)
_NUMBER_SUFFIX = re.compile(r" \([#!]\d+\)$")


def without_reverted(commits: Sequence[Commit]) -> list[Commit]:
    """Leave out each revert along with what it reverts, if both are listed.

    Commits are newest first. Working in that order means that a reverted revert
    no longer cancels anything, so what it had reverted counts again.
    """
    cancelled: set[str] = set()
    for index, commit in enumerate(commits):
        if commit.sha in cancelled:
            continue
        targets = _targets(commit, commits[index + 1 :])
        # Keep a revert that also undoes something not listed, such as a change
        # that has already been released.
        if targets and all(targets):
            cancelled.add(commit.sha)
            cancelled.update(target.sha for target in targets if target)
    return [commit for commit in commits if commit.sha not in cancelled]


def _targets(commit: Commit, older: Sequence[Commit]) -> list[Commit | None]:
    """Find what a commit reverts, with None for each that is not listed."""
    header, _, body = commit.message.strip().partition("\n")
    title = _TITLE.fullmatch(header.rstrip())
    if title is None:
        return []

    if hashes := _HASH.findall(body):
        return [_first(older, _has_hash(sha)) for sha in hashes]
    if numbers := _PULL_REQUEST.findall(body):
        return [_first(older, _has_number(number)) for number in numbers]
    if subject := title["subject"]:
        # "Reapply" undoes the revert of its subject.
        if title["verb"] == "Reapply":
            subject = f'Revert "{subject}"'
        return [_first(older, _is_titled(subject))]
    return []


def _has_hash(sha: str) -> Callable[[Commit], bool]:
    return lambda commit: commit.sha.startswith(sha)


def _has_number(number: str) -> Callable[[Commit], bool]:
    return lambda commit: _header(commit).endswith(f"({number})")


def _is_titled(title: str) -> Callable[[Commit], bool]:
    return lambda commit: (
        title in (_header(commit), _NUMBER_SUFFIX.sub("", _header(commit)))
    )


def _header(commit: Commit) -> str:
    return commit.message.strip().partition("\n")[0].rstrip()


def _first(
    commits: Sequence[Commit], matches: Callable[[Commit], bool]
) -> Commit | None:
    return next((commit for commit in commits if matches(commit)), None)
