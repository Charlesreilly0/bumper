import pytest

from bumper.domain.hosting.repository_host_factory import repository_host


@pytest.mark.parametrize(
    ("address", "url"),
    [
        ("https://github.com/o/r", "https://github.com/o/r"),
        ("https://github.com/o/r.git/", "https://github.com/o/r"),
        ("https://user:secret@github.com/o/r", "https://github.com/o/r"),
        ("git@github.com:o/r.git", "https://github.com/o/r"),
        ("ssh://git@github.com:22/o/r.git", "https://github.com/o/r"),
        ("git@gitlab.com:g/sub/r.git", "https://gitlab.com/g/sub/r"),
        ("https://bitbucket.org/o/r", "https://bitbucket.org/o/r"),
        ("https://github.com/o", None),
        ("https://github.com/o/r/issues", None),
        ("https://github.com.example.com/o/r", None),
        ("https://git.example.com/o/r", None),
        ("/srv/git/r.git", None),
    ],
)
def test_picks_the_host(address: str, url: str | None) -> None:
    host = repository_host(address)

    assert (host.url if host else None) == url


@pytest.mark.parametrize(
    ("address", "text", "linked"),
    [
        ("https://github.com/o/r", "a (#7)", "a ([#7](https://github.com/o/r/pull/7))"),
        (
            "https://gitlab.com/o/r",
            "a (!7)",
            "a ([!7](https://gitlab.com/o/r/-/merge_requests/7))",
        ),
        (
            "https://gitlab.com/o/r",
            "a (#7)",
            "a ([#7](https://gitlab.com/o/r/-/issues/7))",
        ),
        (
            "https://bitbucket.org/o/r",
            "a (pull request #7)",
            "a ([pull request #7](https://bitbucket.org/o/r/pull-requests/7))",
        ),
        ("https://bitbucket.org/o/r", "a (#7)", "a (#7)"),
    ],
)
def test_links_references(address: str, text: str, linked: str) -> None:
    host = repository_host(address)

    assert host
    assert host.link_references(text) == linked
