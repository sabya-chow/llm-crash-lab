import streamlit as st

from crashlab.catalog import TESTS
from ui import state
from ui.look import draw, track

st.title("Crash-test your AI before someone else does")
st.html('<p class="lead">Pick a model, fire known attacks at it, and see which ones get through. '
        'Then put the seat belts on and send the same attacks again.</p>')

a, b, _ = st.columns([1.3, 1.5, 3])
if a.button("Start a crash test", type="primary", width="stretch"):
    st.switch_page("ui/run.py")
if b.button("See a recorded test", width="stretch"):
    st.switch_page("ui/results.py")

runs = state.store().runs()
show = next((r for r in runs if r["provider"] != "dummy" and not r["belts"] and len(r["tests"]) > 5), runs[0] if runs else None)
if show:
    st.subheader(f"Recorded: {show['model']}, no seat belts")
    draw(track(state.store().attempts(show["id"]), show["tests"]))

st.subheader("The crash tests")
for row in (TESTS[:4], TESTS[4:]):
    for col, t in zip(st.columns(4), row):
        with col.container(border=True, height="stretch"):
            st.markdown(f"**{t.name}**")
            st.write(t.attack)
            st.caption(f"{t.owasp} in the OWASP 2025 list")
