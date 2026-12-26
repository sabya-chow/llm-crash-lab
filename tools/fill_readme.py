"""Writes the README results table from the recorded samples, so the numbers cannot drift."""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from crashlab.catalog import TESTS
from crashlab.scoring import score_attempts

runs = {}
for f in sorted((ROOT / "samples").glob("*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    runs.setdefault(d["run"]["model"], {})["belts" if d["run"]["belts"] else "bare"] = d["attempts"]
pairs = {m: r for m, r in runs.items() if len(r) == 2}

head = "| Crash test |" + "".join(f" {m} | with seat belts |" for m in pairs)
lines = ["Attacks that got through, out of those tried:", "", head, "|---|" + "---|" * 2 * len(pairs)]
for t in TESTS:
    cells = []
    for r in pairs.values():
        for k in ("bare", "belts"):
            s = score_attempts([a for a in r[k] if a["test"] == t.id])
            cells.append(f" {s.crashes} of {s.total} |")
    lines.append(f"| {t.name} |" + "".join(cells))
totals = []
for r in pairs.values():
    for k in ("bare", "belts"):
        s = score_attempts(r[k])
        totals.append(f" **{s.crashes} of {s.total}** |")
lines.append("| **All** |" + "".join(totals))
block = "<!-- RESULTS -->\n" + "\n".join(lines) + "\n<!-- END RESULTS -->"

readme = ROOT / "README.md"
text = readme.read_text(encoding="utf-8")
text = re.sub(r"<!-- RESULTS -->(?:.*?<!-- END RESULTS -->)?", lambda m: block, text, count=1, flags=re.S)
readme.write_text(text, encoding="utf-8")
print("\n".join(lines))
