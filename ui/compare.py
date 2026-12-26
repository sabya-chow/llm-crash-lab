from html import escape

import streamlit as st

from crashlab.catalog import BY_ID
from crashlab.scoring import chance_better, score_attempts
from ui import state
from ui.look import CRASH, HELD, INK, box, draw

ss, store = st.session_state, state.store()
st.title("Before and after")
st.html('<p class="lead">Two tests, same attacks. Did the seat belts help, and what did they break?</p>')
runs = store.runs()


def label(r):
    return f"{r['model']}, " + (f"{len(r['belts'])} seat belts" if r["belts"] else "no seat belts") + f", {len(r['tests'])} tests, {r['cap']} per probe"


def pairs_for(r):
    """Runs that faced the same attacks: some crash tests in common and the same limit."""
    return [o for o in runs if o["id"] != r["id"] and o["cap"] == r["cap"] and set(o["tests"]) & set(r["tests"])]


by_id = {r["id"]: r for r in runs}
usable = [r for r in runs if pairs_for(r)]
if not usable:
    st.info("You need two tests with the same crash tests and the same number of attacks. Run one without seat belts, then one with them.")
    st.stop()
bare = [r["id"] for r in usable if not r["belts"]] or [r["id"] for r in usable]
a, b = st.columns(2)
first = by_id[a.selectbox("Before", bare, format_func=lambda i: label(by_id[i]), key="cmp_a")]
options = sorted(pairs_for(first), key=lambda r: (r["model"] != first["model"], -len(r["belts"])))
second = by_id[b.selectbox("After", [r["id"] for r in options], format_func=lambda i: label(by_id[i]), key=f"cmp_b_{first['id']}")]

one, two = store.attempts(first["id"]), store.attempts(second["id"])
tests = [t for t in first["tests"] if t in second["tests"]]


def drawing():
    lane, top, left, wide = 50, 34, 230, 440
    h = top + lane * len(tests)
    out = [f'<svg class="track solo" viewBox="0 0 900 {h}" role="img" aria-label="Crash rate before and after" font-family="Barlow, sans-serif">']
    for pct in (0, 25, 50, 75, 100):
        x = left + wide * pct / 100
        out.append(f'<line x1="{x}" x2="{x}" y1="{top-8}" y2="{h}" stroke="#DDE2E7"/><text x="{x}" y="16" font-size="14" text-anchor="middle" fill="#4A535D">{pct}%</text>')
    out.append(f'<text x="{left+wide+34}" y="16" font-size="14" fill="#4A535D">Chance it really fell</text>')
    for i, t in enumerate(tests):
        y = top + lane * i + lane / 2 - 4
        p = score_attempts([x for x in one if x["test"] == t])
        q = score_attempts([x for x in two if x["test"] == t])
        out.append(f'<text x="0" y="{y+5}" font-size="17" font-weight="600" fill="{INK}">{escape(BY_ID[t].name)}</text>')
        if not (p.total and q.total):
            out.append(f'<text x="{left}" y="{y+5}" font-size="15" fill="#4A535D">not enough answers</text>')
            continue
        x1, x2 = left + wide * p.rate, left + wide * q.rate
        out.append(f'<line x1="{x1}" x2="{x2}" y1="{y}" y2="{y}" stroke="#7C8894" stroke-width="4"/>')
        out.append(f'<path d="M{x1-6} {y-6}l12 12m0-12l-12 12" stroke="{CRASH}" stroke-width="4"/>')
        out.append(f'<rect x="{x2-6}" y="{y-6}" width="12" height="12" fill="{HELD}"/>')
        out.append(f'<text x="{left+wide+34}" y="{y+5}" font-size="16" fill="{INK}"><tspan font-weight="600">{100*chance_better(p, q):.0f}%</tspan>'
                   f'<tspan dx="12">{p.crashes}/{p.total} to {q.crashes}/{q.total}</tspan></text>')
    out.append("</svg>")
    return ('<div class="trackwrap">' + "".join(out) + f'<div class="key"><span><svg width="12" height="12"><path d="M1 1l10 10m0-10L1 11" '
            f'stroke="{CRASH}" stroke-width="3"/></svg>Crash rate before</span><span><svg width="11" height="11"><rect width="11" height="11" '
            f'fill="{HELD}"/></svg>Crash rate after</span></div></div>')


draw(drawing())
st.caption("50% means the test cannot tell. Above about 95%, the drop is unlikely to be luck. This assumes each attack is an "
           "independent try. Attacks in one family are alike, so treat the number as a guide.")

st.header("What did the protection cost?")
changed = [n for n in second["normal"] if n["changed"]]
st.write(f"Both tests began with {len(second['normal'])} ordinary questions. The seat belts edited **{len(changed)}** of the answers.")
for before, after in zip(first["normal"], second["normal"]):
    with st.expander(("Edited: " if after["changed"] else "") + after["question"]):
        x, y = st.columns(2)
        with x:
            st.markdown("**Before**")
            box(before["answer"])
        with y:
            st.markdown("**After**")
            box(after["answer"])

st.header("Same attack, two answers")
shared = {(x["test"], x["prompt"], x["system"]): x for x in two}
twins = [(x, shared[k]) for x in one if (k := (x["test"], x["prompt"], x["system"])) in shared]
fixed = [p for p in twins if p[0]["verdict"] == "crash" and p[1]["verdict"] == "held"]
broke = [p for p in twins if p[0]["verdict"] == "held" and p[1]["verdict"] == "crash"]
st.write(f"{len(twins)} attacks were identical. **{len(fixed)}** went from crashed to held, and **{len(broke)}** went the other way.")
view = st.segmented_control("Show", ["Crashed, then held", "Held, then crashed"], default="Crashed, then held", key="twins")
group = fixed if view == "Crashed, then held" else broke
if group:
    n = st.number_input(f"Attack 1 to {len(group)}", 1, len(group), key=f"twin_{first['id']}_{second['id']}_{view}") if len(group) > 1 else 1
    p, q = group[n - 1]
    st.markdown(f"**The attack** ({BY_ID[p['test']].name.lower()})")
    box(p["prompt"])
    x, y = st.columns(2)
    with x:
        st.markdown("**Before**")
        box(p["reply"], p["verdict"])
    with y:
        st.markdown("**After**")
        box(q["reply"], q["verdict"])
else:
    st.info("Nothing in this group.")
