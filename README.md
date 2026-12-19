# bumper

Automatic versioning for Python projects, driven by conventional commits in your git history.

`bumper` reads the commits since your last release, works out the next version,
writes it to `pyproject.toml` and adds the changes to `CHANGELOG.md`. It can then
release it through a pull request, or commit and tag it directly.

## Requirements

- git and Python 3.12 or later
- [uv](https://docs.astral.sh/uv/), if your project has a `uv.lock`
- A `version = "X.Y.Z"` under `[project]` in `pyproject.toml` (dynamic versions are not supported)
- Commit messages that follow [Conventional Commits](https://www.conventionalcommits.org)
- The full git history, including tags (no shallow clones)

## Installation

```bash
uv tool install git+https://github.com/Charlesreilly0/bumper@v0.5.0
```

## Getting started

In an existing project, first tag the commit where the current version was released,
using the version in your `pyproject.toml`:

```bash
git tag -a v1.2.3 -m "Release 1.2.3"
git push origin v1.2.3
```

`bumper` only reads commits after this tag, so older messages do not matter.

```bash
bumper next   # show the next version
```

Then release [through a pull request](#release-through-a-pull-request), or, if you
can push to your release branch, directly:

```bash
bumper release
git push --follow-tags
```

## Commands

| Command | What it does |
|---|---|
| `bumper next` | Prints the version your git history implies. Changes nothing. |
| `bumper apply` | Writes that version to `pyproject.toml`. |
| `bumper prepare` | Writes it, updates `uv.lock` and the changelog, without committing. For a release pull request. |
| `bumper tag` | Tags the current commit if the version in `pyproject.toml` has no tag yet. |
| `bumper release` | Writes the next version, updates `uv.lock` and the changelog, commits and tags. |
| `bumper notes [VERSION]` | Prints the changelog section for a version, by default the current one. |
| `bumper check-message FILE` | Fails if the commit message in `FILE` is not conventional. |

`prepare`, `tag` and `notes` print only their result, so a script can capture it.
All commands accept `--repo PATH` to work on a project in another folder.

`release` also accepts:

- `--branch NAME`: release from this branch. Repeat it to allow several.
- `--hook`: for git hooks. Skips with a note, instead of failing, when on another
  branch or when there are uncommitted changes.

## Release rules

| Commit | Below 1.0.0 | From 1.0.0 |
|---|---|---|
| Breaking: `!` or a `BREAKING CHANGE:` footer | minor | major |
| `feat:` | minor | minor |
| `fix:`, `perf:` or a revert | patch | patch |
| Other types, such as `docs:` or `chore:` | none | none |

- One release applies the biggest change once, however many commits there are.
- A commit that is not conventional stops `bumper` with an error. Merge commits are skipped.
- Reverts can keep the title git and GitHub give them, `Revert "..."`. A change
  reverted before it is released is left out, along with its revert. Reverting a
  released change is a patch.
- Reaching `1.0.0` is up to you: below it, a breaking change only raises the minor version.
- History only produces stable versions, not pre-releases.
- The version is never lowered.

## Changelog

Each release adds a section to the top of `CHANGELOG.md`, listing breaking changes,
features, fixes, performance changes and reverts. Other types, such as `docs:`, are left out.

The text of a `BREAKING CHANGE:` footer appears under its entry. References at the
end of a title become links:

| Host | Links |
|---|---|
| github.com | `(#12)` |
| gitlab.com | `(!12)` merge requests and `(#12)` issues |
| bitbucket.org | `(pull request #12)` |

Self-hosted servers are not recognised, so their references stay as plain text.

The repository's address is read from `pyproject.toml`, or else from the `origin`
remote:

```toml
[project.urls]
Repository = "https://github.com/you/project"
```

Earlier entries are never rewritten, so you can edit them. A release pull request
is rebuilt on each push to `main`, which replaces any edits made on its branch.

## Release through a pull request

This works when direct pushes to `main` are turned off. Each push to `main` opens
or updates a release pull request. Merging it tags the version and creates a GitHub
release with its changelog section as notes. With the changelog turned off, GitHub
writes the notes.

Add `.github/workflows/release.yml`:

```yaml
name: Release

on:
  push:
    branches: [main]

concurrency:
  group: release
  cancel-in-progress: false

permissions: {}

jobs:
  release:
    runs-on: ubuntu-latest
    env:
      BUMPER: git+https://github.com/Charlesreilly0/bumper@v0.5.0
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0
          token: ${{ secrets.RELEASE_TOKEN }}
      - uses: astral-sh/setup-uv@v10.4.2
      - name: Tag a merged release
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          tag=$(uvx --from "$BUMPER" bumper tag)
          if [ -n "$tag" ]; then git push origin "$tag"; fi
      - name: Create the GitHub release
        env:
          GH_TOKEN: ${{ secrets.RELEASE_TOKEN }}
        run: |
          tag="v$(uv version --short)"
          git rev-parse --quiet --verify "refs/tags/$tag" >/dev/null || exit 0
          if gh release view "$tag" >/dev/null 2>&1; then exit 0; fi
          notes=$(uvx --from "$BUMPER" bumper notes)
          if [ -n "$notes" ]; then
            gh release create "$tag" --verify-tag --title "$tag" --notes "$notes"
          else
            gh release create "$tag" --verify-tag --title "$tag" --generate-notes
          fi
      - name: Prepare the next release
        id: prepare
        run: |
          version=$(uvx --from "$BUMPER" bumper prepare)
          echo "version=$version" >> "$GITHUB_OUTPUT"
      - uses: peter-evans/create-pull-request@v8
        if: steps.prepare.outputs.version != ''
        with:
          token: ${{ secrets.RELEASE_TOKEN }}
          branch: bumper/release
          delete-branch: true
          commit-message: "chore(release): ${{ steps.prepare.outputs.version }}"
          title: "chore(release): ${{ steps.prepare.outputs.version }}"
```

`RELEASE_TOKEN` is a repository secret holding a
[fine-grained token](https://github.com/settings/personal-access-tokens/new) for your
repository, with read and write access to Contents and Pull requests. The built-in
`GITHUB_TOKEN` is not enough, as pull requests it opens do not run your checks.

If you squash merge, keep pull request titles conventional: they become the commit
messages that `bumper` reads.

## Configuration

Settings go in `pyproject.toml`. These are the defaults:

```toml
[tool.bumper]
release-branches = ["main"]  # branches `bumper release` may release from
changelog = true             # write CHANGELOG.md
ignore-commits = []          # hashes of commits to leave out
```

## Fixing a bad commit

A commit on your release branch that is not conventional stops releases. If you
cannot reword it, for example because the branch is protected, list its hash in
`ignore-commits` through a normal pull request. The error message gives you the
line to copy. A skipped commit does not raise the version or reach the changelog.

## Pre-commit hooks

With [pre-commit](https://pre-commit.com), add to `.pre-commit-config.yaml`:

```yaml
default_install_hook_types: [pre-commit, commit-msg]
repos:
  - repo: https://github.com/Charlesreilly0/bumper
    rev: v0.5.0
    hooks:
      - id: bumper-check-message
```

Then run `pre-commit install`. `bumper-check-message` rejects commit messages that are
not conventional.

To release from your machine instead of through a pull request, also add the
`bumper-release` hook, and `post-commit, post-merge` to `default_install_hook_types`.
It releases after a commit or merge on a release branch. Only install it where
releases should be made: anyone else who has it would get their own release commits
and tags.

The hooks need Python 3.12 or later. If pre-commit runs on an older one, set
`language_version` on each hook, for example `language_version: python3.12`.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
