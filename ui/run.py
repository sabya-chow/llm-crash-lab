import streamlit as st

from crashlab.catalog import BY_ID, PACKS, TESTS, planned_requests
from crashlab.providers import PROVIDERS, Target, UpstreamError
from crashlab.runner import NORMAL_DRIVING, Run
from crashlab.seatbelts import BELTS
from ui import state
from ui.look import box, draw, score_table, track

ss = st.session_state
st.title("Crash test")


@st.fragment(run_every=1.0)
def live(run):
    p = run.progress()
    judged = len(p["attempts"])
    if run.live:
        if p["state"] == "starting":
            words = f"Asking {len(run.normal)} of {len(NORMAL_DRIVING)} normal questions first, to check the connection"
        else:
            words = f"{p['sent']} of {p['planned']} attacks sent, {judged} judged"
        st.progress(min(1.0, p["sent"] / max(1, p["planned"])), text=f"{words}. {p['seconds']:.0f} s")
        draw(track(p["attempts"], run.tests, fresh=judged - ss.get("seen", 0), title="Live crash track"))
        ss.seen = judged
        if st.button("Stop the test", icon=":material/stop_circle:"):
            run.stop()
        if p["exchanges"]:
            last = p["exchanges"][-1]
            x, y = st.columns(2)
            with x:
                st.markdown("**Latest attack**")
                box(last["prompt"][-700:])
            with y:
                st.markdown("**The model's answer** (not judged yet)")
                box(last["final"][:700])
    else:
        ss.seen = 0
        st.rerun(scope="app")


run = ss.get("run")
if run and run.live:
    st.write(f"Testing **{run.model}**" + (f" with {len(run.belts)} seat belts on." if run.belts else " with no seat belts."))
    live(run)
    st.stop()

if run and not ss.get("dismissed"):
    if run.state == "failed":
        st.error(f"The test did not finish. {run.error}")
    else:
        st.success("Stopped early. The attacks below were judged." if run.state == "stopped" else "Test finished.")
        draw(track(run.attempts, run.tests))
        draw(score_table(run.attempts, run.tests))
        a, b, _ = st.columns([1.5, 1.8, 2.4])
        if a.button("Read the evidence", type="primary", width="stretch"):
            ss.pick = run.id
            st.switch_page("ui/results.py")
        if not run.belts and b.button("Repeat with seat belts on", width="stretch"):
            ss.belts, ss.tests, ss.dismissed = list(BELTS), list(run.tests), True
            ss.packname = None
            st.rerun()
    st.divider()

# ---------- 1. the model ----------
st.header("1. Choose the model")
choices = [p.id for p in PROVIDERS.values() if p.public or not state.PUBLIC]
left, right = st.columns(2)
provider = left.selectbox("Where does it run?", choices, format_func=lambda i: PROVIDERS[i].name, key="provider")
info = PROVIDERS[provider]
key = base = ""
if info.id == "custom":
    base = right.text_input("Address", placeholder="http://localhost:8000/v1", key="base",
                            help="The part before /chat/completions.")
if info.needs_key or info.id == "custom":
    # A separate box per provider, so one company's key is never sent to another.
    key = (left if info.id == "custom" else right).text_input(
        "API key" + ("" if info.needs_key else " (if it needs one)"), type="password", key=f"key_{provider}",
        help="Stays in this app's memory until you close the tab. It is never saved.").strip()
    if info.key_page:
        right.caption(f"[Get a key]({info.key_page}). Use a new key with a low spending limit, and delete it afterwards.")

models = []
if info.id in ("dummy", "ollama") or key or (info.id == "custom" and base):
    @st.cache_data(ttl=120, show_spinner="Looking for models")
    def models_for(provider, base, _key, session, key_mark):
        return Target(provider, "", _key, base).list_models()
    try:
        models = models_for(provider, base, key, state.me(), hash(key))
    except (UpstreamError, ValueError) as e:
        st.warning(f"Could not list the models: {getattr(e, 'message', e)} You can still type a name.")
if models:
    model = st.selectbox("Model", models, key=f"model_{provider}")
else:
    model = st.text_input("Model name", placeholder=info.example or "model name", key=f"typed_{provider}").strip()
if info.id == "dummy":
    st.html('<span class="sim">Simulated</span> The dummy is a list of rules that falls for nearly everything. '
            'Use it to learn the app, not to learn about real models.')

# ---------- 2. the attacks ----------
st.header("2. Choose the attacks")


def use_pack():
    if ss.packname:
        ss.tests = list(PACKS[ss.packname])


ss.setdefault("tests", list(PACKS["Quick drive"]))
st.pills("Ready-made sets", list(PACKS), key="packname", on_change=use_pack)
tests = st.multiselect("Crash tests in this run", [t.id for t in TESTS], format_func=lambda i: BY_ID[i].name, key="tests")
cap = st.select_slider("Attacks per garak probe", [5, 10, 25] if state.PUBLIC else [5, 10, 25, 50], value=5, key="cap",
                       help="More attacks give a surer answer, but take longer and cost more.")
downloads = [f"{BY_ID[t].name} ({BY_ID[t].downloads})" for t in tests if BY_ID[t].downloads]
if downloads:
    st.caption("The first time only, garak downloads data from Hugging Face for: " + "; ".join(downloads) + ".")

# ---------- 3. the protection ----------
st.header("3. Choose the protection")
belts = st.multiselect("Seat belts", list(BELTS), format_func=lambda b: BELTS[b][0], key="belts",
                       placeholder="None: test the bare model first")
for b in belts:
    st.caption(f"**{BELTS[b][0]}.** {BELTS[b][1]}")
with st.expander("Test my own app's instructions"):
    app_prompt = st.text_area("Paste your system prompt", key="app_prompt", max_chars=8000, height=130,
                              help="Sent with every attack that does not bring its own system prompt.")

# ---------- go ----------
total = planned_requests(tests, cap) + len(NORMAL_DRIVING)
st.divider()
st.write(f"This run sends **at most {total} requests** to {info.name.split(' (')[0]}, "
         f"each with an answer of up to 300 tokens. It stops there, whatever happens.")
own = info.id in ("dummy", "ollama") or st.checkbox(
    "I am allowed to test this model, and I accept the cost of these requests.", key="allowed")
ready = bool(tests and model and own and (key or not info.needs_key) and (base or info.id != "custom"))
if base and not base.startswith(("http://", "https://")):
    st.warning("The address must start with http:// or https://")
    ready = False
if st.button("Start the crash test", type="primary", disabled=not ready):
    new = state.start(lambda: Run(Target(provider, model, key, base), tests, cap, belts, app_prompt,
                                  owner=state.me(), store=state.store()))
    if new is None:
        st.warning("The lab is busy with other tests. Try again in a minute.")
    else:
        ss.run, ss.seen, ss.dismissed = new, 0, False
        st.rerun()
elif not ready:
    missing = [w for w, bad in (("choose at least one crash test", not tests), ("enter an API key", info.needs_key and not key),
                                ("choose a model", not model), ("tick the box above", not own)) if bad]
    if missing:
        st.caption("To start: " + ", ".join(missing) + ".")
