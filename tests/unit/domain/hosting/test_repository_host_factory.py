import pytest

from bumper.domain.hosting.bitbucket import Bitbucket
from bumper.domain.hosting.github import GitHub
from bumper.domain.hosting.gitlab import GitLab
from bumper.domain.hosting.repository_host import RepositoryHost
from bumper.domain.hosting.repository_host_factory import repository_host


@pytest.mark.parametrize(
    ("address", "host"),
    [
        ("https://github.com/o/r", GitHub("https://github.com/o/r")),
        ("https://github.com/o/r.git/", GitHub("https://github.com/o/r")),
        ("https://user:secret@github.com/o/r", GitHub("https://github.com/o/r")),
        ("git@github.com:o/r.git", GitHub("https://github.com/o/r")),
        ("ssh://git@github.com:22/o/r.git", GitHub("https://github.com/o/r")),
        ("git@gitlab.com:g/sub/r.git", GitLab("https://gitlab.com/g/sub/r")),
        ("https://bitbucket.org/o/r", Bitbucket("https://bitbucket.org/o/r")),
        ("https://github.com/o", None),
        ("https://github.com/o/r/issues", None),
        ("https://github.com.example.com/o/r", None),
        ("https://git.example.com/o/r", None),
        ("/srv/git/r.git", None),
    ],
)
def test_picks_the_host(address: str, host: RepositoryHost | None) -> None:
    assert repository_host(address) == host


@pytest.mark.parametrize(
    ("host", "text", "linked"),
    [
        (GitHub("u"), "a (#7)", "a ([#7](u/pull/7))"),
        (GitLab("u"), "a (!7)", "a ([!7](u/-/merge_requests/7))"),
        (GitLab("u"), "a (#7)", "a ([#7](u/-/issues/7))"),
        (
            Bitbucket("u"),
            "a (pull request #7)",
            "a ([pull request #7](u/pull-requests/7))",
        ),
        (Bitbucket("u"), "a (#7)", "a (#7)"),
    ],
)
def test_links_references(host: RepositoryHost, text: str, linked: str) -> None:
    assert host.link_references(text) == linked
