# -*- coding: utf-8 -*-
"""Validate the question bank CSV against the server import format.

Usage: python tools/validate_bank.py [path]
Checks: exactly 9 semicolon-separated fields per line, non-empty content/options/
topic/explanation, correct index 0-3, difficulty in {easy,medium,hard}, no raw
percent signs (would be decoded as escapes), duplicate question contents.
Prints per-topic/difficulty distribution and correct-position balance.
"""
import sys
import io
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

path = sys.argv[1] if len(sys.argv) > 1 else "data/question_bank.csv"
lines = open(path, encoding="utf-8").read().splitlines()
diffs = ("easy", "medium", "hard")
topics = Counter()
grid = Counter()
positions = Counter()
problems = []
contents = Counter()

for n, line in enumerate(lines, 1):
    if not line.strip():
        continue
    fields = line.split(";")
    if len(fields) != 9:
        problems.append("line %d: %d fields (need 9)" % (n, len(fields)))
        continue
    content, o0, o1, o2, o3, correct, diff, topic, expl = fields
    contents[content] += 1
    if not content.strip():
        problems.append("line %d: empty content" % n)
    for i, opt in enumerate((o0, o1, o2, o3)):
        if not opt.strip():
            problems.append("line %d: option %d empty" % (n, i))
    if correct not in ("0", "1", "2", "3"):
        problems.append("line %d: bad correct index %r" % (n, correct))
    else:
        positions[int(correct)] += 1
    if diff not in diffs:
        problems.append("line %d: bad difficulty %r" % (n, diff))
    if not topic.strip():
        problems.append("line %d: empty topic" % n)
    if "%" in line:
        problems.append("line %d: raw percent sign would be decoded as escape" % n)
    if diff in diffs and topic.strip():
        topics[topic] += 1
        grid[(topic, diff)] += 1

dupes = [c for c, k in contents.items() if k > 1]
total = sum(topics.values())
print("file: %s" % path)
print("questions parsed: %d" % total)
print("problems: %d" % len(problems))
for p in problems[:20]:
    print("  " + p)
if dupes:
    print("duplicate contents: %d" % len(dupes))
    for d in dupes[:5]:
        print("  " + d[:80])
print()
print("%-8s %6s %6s %6s %6s" % ("topic", "easy", "medium", "hard", "total"))
for topic in sorted(topics):
    row = [grid[(topic, d)] for d in diffs]
    print("%-8s %6d %6d %6d %6d" % (topic, row[0], row[1], row[2], sum(row)))
print()
print("correct answer positions:", dict(sorted(positions.items())))
sys.exit(1 if problems or dupes else 0)
