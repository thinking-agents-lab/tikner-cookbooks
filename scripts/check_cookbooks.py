"""Validate tracked cookbook inputs without importing or running examples."""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import nbformat
from packaging.requirements import InvalidRequirement, Requirement

SECRET = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|"
    r"\bgh[pousr]_[A-Za-z0-9]{36,}\b|"
    r"""(?i:\b(?:api_key|access_token|password)\s*=\s*['"][^'"\s]{16,}['"])"""
)


def problems(path):
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".ipynb":
        try:
            book = json.loads(text)
            if not isinstance(book, dict) or book.get("nbformat") != 4:
                yield "expected notebook format 4"
                return
            nbformat.validate(book)
        except (
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            nbformat.ValidationError,
        ):
            yield "invalid notebook JSON or schema"
            return
        if "widgets" in book["metadata"]:
            yield "remove saved widget state"
        for index, cell in enumerate(book["cells"], 1):
            if cell.get("outputs") or cell.get("execution_count") is not None:
                yield f"cell {index}: clear output and execution count"
            if {"execution", "ExecuteTime", "collapsed", "scrolled"} & cell[
                "metadata"
            ].keys():
                yield f"cell {index}: remove transient metadata"
            if SECRET.search("".join(cell["source"])):
                yield f"cell {index}: possible credential"
    for number, line in enumerate(text.splitlines(), 1):
        if SECRET.search(line):
            yield f"line {number}: possible credential"
        if path.suffix.lower() == ".md" and line[len(line.rstrip()) :] not in {
            "",
            "  ",
        }:
            yield f"line {number}: trailing whitespace"
        if path.match("requirements*.txt"):
            spec = re.split(r"\s+#", line, 1)[0].strip()
            if spec and not spec.startswith("#"):
                try:
                    Requirement(spec)
                except InvalidRequirement:
                    yield f"line {number}: expected a PEP 508 requirement"


def main():
    tracked = subprocess.check_output(["git", "ls-files", "-z"])
    failed = False
    # Only tracked targets should satisfy a link. Avoid copying large datasets.
    with tempfile.TemporaryDirectory() as folder:
        for name in os.fsdecode(tracked).split("\0"):
            if not name:
                continue
            path = Path(name)
            if path.is_symlink() or not path.is_file():
                continue
            target = Path(folder) / path
            target.parent.mkdir(parents=True, exist_ok=True)
            if path.suffix.lower() in {".md", ".mdown", ".markdown"}:
                target.write_bytes(path.read_bytes())
            else:
                target.touch()
            if path.suffix.lower() in {".md", ".ipynb", ".py"} or path.match(
                "requirements*.txt"
            ):
                for problem in problems(path):
                    failed = True
                    print(f"{name}: {problem}")
        links = subprocess.run(
            [sys.executable, "-m", "packready", "check-links", folder], check=False
        )
        return int(failed or links.returncode != 0)


if __name__ == "__main__":
    sys.exit(main())
