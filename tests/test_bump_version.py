import tempfile
import unittest
from pathlib import Path

from bumper.application.use_cases.bump_version import BumpVersion
from bumper.domain.versioning.semver import (
    Build,
    PreRelease,
    SemVer,
    SemVerPart,
    VersionCore,
)
from bumper.infrastructure.config.file_config_store import FileConfigStore
from bumper.infrastructure.config.pyproject_toml_parser import PyProjectTomlParser

PYPROJECT = """[tool.other]
version = "9.9.9"

[project]  # metadata
name = "demo"
classifiers = [
    "Private :: Do Not Upload",
]
version = "1.2.3"  # keep me
"""


class SemVerTest(unittest.TestCase):
    def test_bump(self):
        expected = {"major": "2.0.0", "minor": "1.3.0", "patch": "1.2.4"}
        for part, result in expected.items():
            self.assertEqual(
                str(SemVer.parse("1.2.3").bump(SemVerPart(part))),
                result,
            )

    def test_suffixes_round_trip(self):
        for text in (
            "1.2.3",
            "1.2.3-rc.1",
            "1.2.3+build.5",
            "1.2.3-rc.1+build.5",
            "1.2.3-alpha",
            "1.2.3-b2",
            "1.2.3-dev.1",
            "1.2.3-rc.1.dev.2",
        ):
            self.assertEqual(str(SemVer.parse(text)), text)
        version = SemVer.parse("1.2.3")
        self.assertIsNone(version.prerelease)
        self.assertIsNone(version.build)

    def test_constructors_validate(self):
        invalid = (
            (VersionCore, (-1, 2, 3)),
            (PreRelease, ("foo",)),
            (PreRelease, ("",)),
            (PreRelease, ("rc.1+build",)),
            (Build, ("a--b",)),
        )
        for cls, args in invalid:
            with self.assertRaises(ValueError, msg=(cls, args)):
                cls(*args)

    def test_bump_with_suffixes(self):
        cases = (
            ("1.2.3+build.5", "patch", "1.2.4"),
            ("1.2.3-rc.1", "patch", "1.2.3"),
            ("1.2.3-rc.1", "minor", "1.3.0"),
            ("1.3.0-rc.1", "minor", "1.3.0"),
            ("1.3.0-rc.1", "major", "2.0.0"),
            ("2.0.0-rc.1+build.5", "major", "2.0.0"),
        )
        for text, part, result in cases:
            bumped = SemVer.parse(text).bump(SemVerPart(part))
            self.assertEqual(str(bumped), result, (text, part))

    def test_bump_suffixes(self):
        cases = (
            ("1.2.3-rc.1", "rc", "1.2.3-rc.2"),
            ("1.2.3-rc", "rc", "1.2.3-rc.1"),
            ("1.2.3-b2", "beta", "1.2.3-b3"),
            ("1.2.3-alpha.4", "beta", "1.2.3-beta.1"),
            ("1.2.3-rc.1+build.5", "rc", "1.2.3-rc.2"),
            ("1.2.3-rc.2", "stable", "1.2.3"),
            ("1.2.3", "minor rc", "1.3.0-rc.1"),
            ("1.2.3-rc.2", "major beta", "2.0.0-beta.1"),
            ("1.2.3", "build", "1.2.3+build.1"),
            ("1.2.3-rc.1+build.09", "build", "1.2.3-rc.1+build.10"),
        )
        for text, parts, result in cases:
            bumped = SemVer.parse(text).bump(*map(SemVerPart, parts.split()))
            self.assertEqual(str(bumped), result, (text, parts))

    def test_rejects_impossible_bumps(self):
        cases = (
            ("1.2.3", ""),
            ("1.2.3", "rc"),
            ("1.2.3", "stable"),
            ("1.2.3-rc.1", "beta"),
            ("1.2.3-dev.1", "alpha"),
            ("1.3.0-rc.2", "minor rc"),
            ("1.2.3+abc", "build"),
        )
        for text, parts in cases:
            with self.assertRaises(ValueError, msg=(text, parts)):
                SemVer.parse(text).bump(*map(SemVerPart, parts.split()))

    def test_rejects_unsupported_format(self):
        for text in (
            "1.2",
            "1.2.3rc1",
            "v1.2.3",
            "01.2.3",
            "1.2.3-",
            "1.2.3+",
            "1.2.3-foo",
            "1.2.3-rc.1.foo",
            "1.2.3-1",
            "1.2.3-post.1",
            "1.2.3+a--b",
        ):
            with self.assertRaises(ValueError):
                SemVer.parse(text)


class BumpSemVerTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "pyproject.toml"
        store = FileConfigStore()
        self.bump = BumpVersion(store, PyProjectTomlParser(), store, SemVer)

    def test_changes_only_the_project_version(self):
        for newline in ("\n", "\r\n"):
            original = PYPROJECT.replace("\n", newline).encode()
            self.path.write_bytes(original)
            self.assertEqual(
                str(self.bump.execute(self.path, SemVerPart.PATCH)), "1.2.4"
            )
            self.assertEqual(
                self.path.read_bytes(), original.replace(b"1.2.3", b"1.2.4")
            )

    def test_missing_version_leaves_file_alone(self):
        self.path.write_text('[project]\nname = "demo"\n')
        with self.assertRaises(ValueError):
            self.bump.execute(self.path, SemVerPart.PATCH)
        self.assertEqual(self.path.read_text(), '[project]\nname = "demo"\n')


if __name__ == "__main__":
    unittest.main()
