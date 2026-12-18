import unittest

from git_repo import GitRepoTestCase

from bumper.application.use_cases.determine_version import DetermineVersion
from bumper.domain.release.conventional_commit import ConventionalCommit
from bumper.domain.release.semver_release_policy import SemVerReleasePolicy
from bumper.infrastructure.release.git_cli_history import GitCliHistory


class ConventionalCommitTest(unittest.TestCase):
    def test_parse(self):
        commit = ConventionalCommit.parse("feat(api)!: drop v1\n")
        self.assertEqual(commit, ConventionalCommit("feat", "drop v1", "api", True))
        for footer in ("BREAKING CHANGE: gone", "BREAKING-CHANGE: gone"):
            self.assertTrue(ConventionalCommit.parse(f"fix: a\n\n{footer}").breaking)

    def test_ignores_other_messages(self):
        for message in ("", "Merge branch 'main'", "update stuff", "feat:no space"):
            self.assertIsNone(ConventionalCommit.parse(message), message)


class DetermineVersionTest(GitRepoTestCase):
    def setUp(self):
        super().setUp()
        self.determine = DetermineVersion(GitCliHistory(), SemVerReleasePolicy())

    def version(self):
        return str(self.determine.execute(self.repo))

    def test_without_tags_starts_from_zero(self):
        self.commit("chore: init")
        self.assertEqual(self.version(), "0.0.0")
        self.commit("fix: a")
        self.commit("feat: b")
        self.commit("feat: c")
        self.assertEqual(self.version(), "0.1.0")

    def test_counts_only_commits_since_the_latest_release(self):
        self.commit("feat!: old")
        self.git("tag", "v1.9.0")
        self.git("tag", "v1.10.0")
        self.git("tag", "v2.0.0-rc.1")
        self.git("tag", "nightly")
        self.assertEqual(self.version(), "1.10.0")
        self.commit("fix: a")
        self.assertEqual(self.version(), "1.10.1")
        self.commit("feat: b")
        self.assertEqual(self.version(), "1.11.0")
        self.commit("refactor: c\n\nBREAKING CHANGE: gone")
        self.assertEqual(self.version(), "2.0.0")

    def test_breaking_change_below_one_bumps_minor(self):
        self.commit("chore: init")
        self.git("tag", "0.3.1")
        self.commit("feat!: a")
        self.assertEqual(self.version(), "0.4.0")

    def test_not_a_repository(self):
        with self.assertRaises(ValueError):
            self.determine.execute(self.repo / "missing")


if __name__ == "__main__":
    unittest.main()
