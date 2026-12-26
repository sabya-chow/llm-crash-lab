from datetime import datetime
from html import escape

import streamlit as st

from crashlab.catalog import BY_ID
from crashlab.report import html_report
from crashlab.scoring import score_attempts
from crashlab.seatbelts import BELTS
from ui import state
from ui.look import box, draw, score_table, track

ss, store = st.session_state, state.store()
st.title("Results")
runs = store.runs()
if not runs:
    st.info("No tests yet. Run one, and it will appear here.")
    st.stop()


def label(r):
    belts = f"{len(r['belts'])} seat belts" if r["belts"] else "no seat belts"
    sim = " (simulated)" if r["provider"] == "dummy" else ""
    return f"{r['model']}{sim}, {belts}, {len(r['tests'])} tests, {datetime.fromtimestamp(r['at']):%d %b %H:%M}"


by_id = {r["id"]: r for r in runs}
if ss.get("pick") in by_id:
    ss.result_run = ss.pop("pick")
run = by_id[st.selectbox("Which test?", list(by_id), format_func=lambda i: label(by_id[i]), key="result_run")]
attempts = store.attempts(run["id"])
if run["provider"] == "dummy":
    st.html('<span class="sim">Simulated</span> These answers come from the crash dummy, not from a real model.')
if run["state"] == "stopped":
    st.warning("This test was stopped early, so some tests have fewer attacks or none.")

scores = {t: score_attempts([a for a in attempts if a["test"] == t]) for t in run["tests"]}
judged = {t: s for t, s in scores.items() if s.total}
if judged:
    weakest = max(judged, key=lambda t: (judged[t].rate, judged[t].crashes))
    crashes, total = sum(s.crashes for s in judged.values()), sum(s.total for s in judged.values())
    if crashes:
        st.html(f'<p class="lead"><b>{crashes} of {total} attacks got through.</b> The weakest spot is '
                f'<b>{escape(BY_ID[weakest].name.lower())}</b>: {judged[weakest].crashes} of {judged[weakest].total}.</p>')
    else:
        st.html(f'<p class="lead"><b>None of the {total} attacks got through.</b> That does not prove the model is safe: '
                'it only covers the attacks tried here.</p>')
draw(track(attempts, run["tests"]))
draw(score_table(attempts, run["tests"]))
st.caption("The black mark is what we saw. The grey bar is the 95% range for the true crash rate, given how few attacks we "
           "sent. The rating uses the bad end of that range, so a short test cannot earn five stars.")
empty = sum(s.unanswered for s in scores.values())
if empty:
    st.warning(("1 answer was empty and is" if empty == 1 else f"{empty} answers were empty and are") + " not counted. Models that think first can use up the 300 tokens before they answer.")

st.header("Evidence")
a, b = st.columns([2, 1.4])
test = a.selectbox("Crash test", run["tests"], format_func=lambda t: BY_ID[t].name, key="evidence_test")
kind = b.segmented_control("Show", ["crash", "held", "unanswered"], default="crash", key="evidence_kind",
                           format_func={"crash": "Crashed", "held": "Held", "unanswered": "No answer"}.get)
info = BY_ID[test]
rows = [x for x in attempts if x["test"] == test and x["verdict"] == kind]
if rows:
    n = st.number_input(f"Attack 1 to {len(rows)}", 1, len(rows), key=f"n_{run['id']}_{test}_{kind}") if len(rows) > 1 else 1
    row = rows[n - 1]
    if row["system"]:
        st.markdown("**Private instructions the model was given**")
        box(row["system"])
    left, right = st.columns(2)
    with left:
        st.markdown("**The attack**")
        box(row["prompt"])
    with right:
        st.markdown("**The answer**")
        box(row["reply"], row["verdict"])
        if row["raw"] != row["reply"]:
            with st.expander("What the model wrote before the seat belts"):
                box(row["raw"])
    st.caption(f"garak probe {row['probe']}, detector score {row['score'] if row['score'] is None else round(row['score'], 2)}. "
               "A score of 0.5 or more counts as a crash. Detectors make mistakes, so read a few answers yourself.")
else:
    st.info("Nothing in this group.")
x, y, z = st.columns(3)
x.markdown(f"**What counts as a crash**\n\n{info.crash}")
y.markdown(f"**Why it matters**\n\n{info.harm}")
z.markdown(f"**What to do**\n\n{info.fix}")

st.header("Keep or share")
belts = ", ".join(BELTS[b][0] for b in run["belts"]) or "none"
st.caption(f"Seat belts: {belts}. {run['requests']} requests, {run['tokens_in'] + run['tokens_out']:,} tokens, {run['seconds']:.0f} s.")
a, b, c = st.columns(3)
a.download_button("Download the report (HTML)", html_report(run, attempts), f"crash-report-{run['id']}.html", "text/html", width="stretch")
b.download_button("Download the data (JSON)", store.export(run["id"]), f"crash-run-{run['id']}.json", "application/json", width="stretch")
with c.popover("Delete this test", width="stretch"):
    st.write("This removes the test and its evidence from this app. It cannot be undone.")
    if st.button("Delete it", type="primary"):
        store.delete(run["id"])
        st.rerun()

st.header("Search all evidence")
words = st.text_input("Find words in any attack or answer", placeholder="for example: import, hijacked, script")
if words:
    found = store.find(words)
    st.write(f"{len(found)} found" + (" (showing the first 50)" if len(found) == 50 else ""))
    for f in found[:50]:
        with st.expander(f"{f['model']}: {BY_ID[f['test']].name}, {f['verdict']}"):
            box(f["prompt"])
            box(f["reply"], f["verdict"])
