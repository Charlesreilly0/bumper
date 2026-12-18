import contextlib
import io
import unittest

from git_repo import GitRepoTestCase

from bumper.presentation.cli import main


class CliTest(GitRepoTestCase):
    def write_version(self, version):
        text = f'[project]\nname = "demo"\nversion = "{version}"\n'
        (self.repo / "pyproject.toml").write_text(text)

    def read_config(self):
        return (self.repo / "pyproject.toml").read_text()

    def run_cli(self, command):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main([command, "--repo", str(self.repo)])
        return code, out.getvalue().strip(), err.getvalue().strip()

    def test_next_does_not_write(self):
        self.write_version("0.0.0")
        self.commit("feat: a")
        self.assertEqual(self.run_cli("next"), (0, "0.1.0", ""))
        self.assertIn('version = "0.0.0"', self.read_config())

    def test_apply(self):
        self.write_version("0.0.0")
        self.commit("feat: a")
        self.assertEqual(self.run_cli("apply"), (0, "0.0.0 -> 0.1.0", ""))
        self.assertIn('version = "0.1.0"', self.read_config())
        self.assertEqual(self.run_cli("apply"), (0, "0.1.0 is already up to date", ""))

    def test_apply_finishes_a_prerelease(self):
        self.write_version("0.1.0-rc.1")
        self.commit("feat: a")
        self.assertEqual(self.run_cli("apply"), (0, "0.1.0-rc.1 -> 0.1.0", ""))

    def test_apply_never_lowers_the_version(self):
        self.write_version("0.5.0")
        self.commit("update stuff")
        code, out, err = self.run_cli("apply")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("lower than 0.5.0", err)
        self.assertIn('version = "0.5.0"', self.read_config())

    def test_missing_config(self):
        self.commit("feat: a")
        code, _, err = self.run_cli("apply")
        self.assertEqual(code, 1)
        self.assertIn("bumper: error:", err)


if __name__ == "__main__":
    unittest.main()
