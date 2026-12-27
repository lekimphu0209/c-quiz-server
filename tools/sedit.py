"""Surgical file editor: applies exact string replacements from a JSON spec.

Usage: python tools/sedit.py edits.json
edits.json: [{"file": "path", "old": "...", "new": "...", "count": 1}, ...]
Paths are relative to the project root (parent of tools/). Exits nonzero if
any 'old' string is not found exactly once (or 'count' times when given).
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    with open(sys.argv[1], "r", encoding="utf-8") as fh:
        edits = json.load(fh)
    failures = []
    for spec in edits:
        path = os.path.join(ROOT, spec["file"])
        with open(path, "r", encoding="utf-8") as fh:
            content = fh.read()
        expected = spec.get("count", 1)
        found = content.count(spec["old"])
        if found != expected:
            failures.append("%s: expected %d occurrence(s), found %d" % (spec["file"], expected, found))
            continue
        content = content.replace(spec["old"], spec["new"])
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(content)
        print("edited %s" % spec["file"])
    if failures:
        for failure in failures:
            print("FAIL " + failure)
        sys.exit(1)


if __name__ == "__main__":
    main()
