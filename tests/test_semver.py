import unittest

from bumper.domain.versioning.semver import (
    Build,
    PreRelease,
    SemVer,
    SemVerPart,
    VersionCore,
)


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


if __name__ == "__main__":
    unittest.main()
