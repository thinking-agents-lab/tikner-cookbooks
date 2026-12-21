import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import nbformat

from scripts.check_cookbooks import problems


class CookbookTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def check(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return list(problems(path))

    def test_notebook_is_data(self):
        cell = nbformat.v4.new_code_cell("raise RuntimeError('must never run')")
        book = nbformat.v4.new_notebook(cells=[cell])
        self.assertFalse(self.check("book.ipynb", json.dumps(book)))
        cell["execution_count"] = 1
        cell["outputs"] = [nbformat.v4.new_output("stream", text="saved")]
        cell["metadata"]["execution"] = {}
        book["metadata"]["widgets"] = {}
        self.assertEqual(len(self.check("book.ipynb", json.dumps(book))), 3)
        self.assertTrue(self.check("book.ipynb", "{"))

    def test_requirements(self):
        self.assertFalse(self.check("requirements.txt", "numpy>=2  # arrays"))
        self.assertTrue(self.check("requirements.txt", "numpy=2"))

    def test_formatting_and_redaction(self):
        self.assertTrue(self.check("README.md", "space \n"))
        self.assertFalse(self.check("README.md", "hard break  \n"))
        fake = "ghp_" + "a" * 36
        errors = self.check("example.py", fake)
        self.assertTrue(errors)
        self.assertNotIn(fake, str(errors))

    def test_untracked_target_does_not_hide_broken_link(self):
        script = Path(__file__).resolve().parents[1] / "scripts/check_cookbooks.py"

        def git(*args):
            subprocess.run(["git", *args], cwd=self.root, check=True)

        git("init", "-q")
        self.check("README.md", "[guide](guide.md)\n")
        self.check("guide.md", "# Guide\n")
        git("add", "README.md")
        for expected in (1, 0):
            result = subprocess.run(
                [sys.executable, str(script)],
                cwd=self.root,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, expected, result.stderr)
            if expected:
                self.assertIn("guide.md", result.stdout)
                git("add", "guide.md")
