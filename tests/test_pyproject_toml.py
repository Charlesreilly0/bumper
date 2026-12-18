import tempfile
import unittest
from pathlib import Path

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


class PyProjectTomlTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "pyproject.toml"
        self.store = FileConfigStore()
        self.parser = PyProjectTomlParser()

    def test_changes_only_the_project_version(self):
        for newline in ("\n", "\r\n"):
            original = PYPROJECT.replace("\n", newline).encode()
            self.path.write_bytes(original)
            raw_cfg = self.store.load(self.path)
            self.assertEqual(self.parser.parse(raw_cfg, self.path).version, "1.2.3")
            self.store.write(self.path, self.parser.with_version(raw_cfg, "1.2.4"))
            self.assertEqual(
                self.path.read_bytes(), original.replace(b"1.2.3", b"1.2.4")
            )

    def test_missing_version(self):
        with self.assertRaises(ValueError):
            self.parser.parse('[project]\nname = "demo"\n', self.path)


if __name__ == "__main__":
    unittest.main()
