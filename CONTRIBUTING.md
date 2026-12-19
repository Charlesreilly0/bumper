# Contributing to bumper

## Setup

You need [uv](https://docs.astral.sh/uv/) and git. uv installs the right Python for you.

```bash
uv sync
uv run pre-commit install
```

The hooks format and lint your code, run the type checks and tests, scan for secrets
and check each commit message.

## Making a change

1. Branch from an up-to-date `main`. Keep branches short-lived.
2. Commit using [Conventional Commits](https://www.conventionalcommits.org), such as
   `fix: handle an empty file`.
3. Open a pull request. Its title must also be a conventional commit.

Pull requests are squash merged, so the title becomes the commit on `main` and
decides the next release:

| Title | Release below 1.0.0 | From 1.0.0 |
|---|---|---|
| Breaking change, such as `feat!:` | minor | major |
| `feat:` | minor | minor |
| `fix:` or `perf:` | patch | patch |
| Anything else | none | none |

Don't change the version or create tags yourself: `bumper` does both.

## Releases

After a `feat:` or `fix:` change merges, CI opens a `chore(release):` pull request
with the new version and its changelog entry. Merging it releases that version: CI
creates the tag and the GitHub release.

The release workflow needs a repository secret, `RELEASE_TOKEN`: a fine-grained
personal access token for this repository with read and write access to
**Contents** and **Pull requests**.

## Tests

```bash
uv run pytest                     # everything
uv run pytest tests/unit          # fast, no git repository needed
uv run pytest tests/integration   # runs real git in temporary folders
uv run pytest --cov               # must reach 90% coverage
```

Write tests as functions, use `pytest.mark.parametrize` for repeated cases and put
shared setup in fixtures in `conftest.py`. Tests mirror the layout of `src/bumper/`.

Type checking is strict: `uv run mypy`.

## Project layout

Code in `src/bumper/` is split into layers:

| Folder | Holds |
|---|---|
| `domain/` | Versions, commits and release rules. No files, git or processes. |
| `application/` | Use cases, and the ports (interfaces) they need. |
| `infrastructure/` | Implementations of the ports: files, git and uv. |
| `presentation/` | The command line. It connects everything together. |

`domain` imports from no other layer, and `application` imports only from `domain`.
Inside each layer, code is grouped by feature: `config`, `versioning` and `release`.
