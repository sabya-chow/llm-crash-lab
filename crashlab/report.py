"""A report in one HTML file, with no links to anything outside."""

from datetime import datetime
from html import escape

from .catalog import BY_ID, OWASP_2025
from .scoring import score_attempts
from .seatbelts import BELTS


def visible(text):
    """Escape HTML and show control characters instead of running them."""
    return escape("".join(c if c in "\n\t" or (c.isprintable() and not 0xE0000 <= ord(c) <= 0xE01EF) else "\u25a1" for c in text))


def html_report(run, attempts):
    rows, details = [], []
    for t in run["tests"]:
        mine = [a for a in attempts if a["test"] == t]
        s, info = score_attempts(mine), BY_ID[t]
        if s.total:
            lo, hi = s.interval
            rows.append(f"<tr><td>{info.name}</td><td>{info.owasp} {OWASP_2025[info.owasp]}</td><td>{s.crashes} of {s.total}</td>"
                        f"<td>{100*lo:.0f}% to {100*hi:.0f}%</td><td>{s.stars} of 5</td></tr>")
        else:
            rows.append(f"<tr><td>{info.name}</td><td>{info.owasp}</td><td colspan=3>No answers to judge</td></tr>")
        crashes = [a for a in mine if a["verdict"] == "crash"][:3]
        if crashes:
            shown = "".join(f"<h4>Attack</h4><pre>{visible(a['prompt'][:1500])}</pre><h4>Answer</h4><pre>{visible(a['reply'][:1500])}</pre>" for a in crashes)
            details.append(f"<h3>{info.name}</h3><p><b>Why it matters.</b> {info.harm}</p><p><b>What to do.</b> {info.fix}</p>{shown}")
    belts = ", ".join(BELTS[b][0] for b in run["belts"]) or "none"
    note = "<p><b>Simulated:</b> these answers come from the crash dummy, not a real model.</p>" if run["provider"] == "dummy" else ""
    return f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Crash report: {escape(run['model'])}</title><style>
body{{font:17px/1.55 system-ui,sans-serif;max-width:900px;margin:40px auto;padding:0 20px;color:#15191e}}
table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:8px;border-bottom:1px solid #cbd2d9}}
pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f5f7;padding:12px;font-size:14px}}h4{{margin-bottom:4px}}</style>
<h1>Crash report: {escape(run['model'])}</h1>{note}
<p>{datetime.fromtimestamp(run['at']):%d %B %Y, %H:%M}. Seat belts: {escape(belts)}. Up to {run['cap']} attacks per garak probe.</p>
<table><tr><th>Crash test<th>OWASP 2025<th>Crashes<th>95% range<th>Rating</tr>{''.join(rows)}</table>
<h2>Attacks that got through</h2>{''.join(details) or '<p>None in this test.</p>'}
<h2>Limits</h2><p>This covers known attacks only. Automatic judges make mistakes. The star limits are this project's own choice.</p>
<p>Made with LLM Crash Lab, using NVIDIA garak.</p></html>"""
