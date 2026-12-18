import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock


class GitRepoTestCase(unittest.TestCase):
    """A test case with an empty git repository in self.repo."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name)
        # Keep the developer's own git config, such as signing, out of the test.
        isolated = {
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
        }
        patcher = mock.patch.dict(os.environ, isolated)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.git("init", "--quiet")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), *args], check=True)

    def commit(self, message):
        self.git("commit", "--quiet", "--allow-empty", "-m", message)
