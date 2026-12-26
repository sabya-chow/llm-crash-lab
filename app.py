"""LLM Crash Lab. Start it with:  streamlit run app.py"""

import os
import signal

import streamlit as st

from ui import state
from ui.look import style

st.set_page_config(page_title="LLM Crash Lab", page_icon=":material/car_crash:", layout="wide")
style()

page = st.navigation([
    st.Page("ui/home.py", title="Home", icon=":material/home:", default=True),
    st.Page("ui/run.py", title="Crash test", icon=":material/speed:", url_path="test"),
    st.Page("ui/results.py", title="Results", icon=":material/fact_check:", url_path="results"),
    st.Page("ui/compare.py", title="Before and after", icon=":material/compare_arrows:", url_path="compare"),
    st.Page("ui/guide.py", title="How it works", icon=":material/school:", url_path="guide"),
    st.Page("ui/safety.py", title="Your key and data", icon=":material/lock:", url_path="safety"),
])

with st.sidebar:
    st.markdown("### LLM Crash Lab")
    st.caption("Attacks by [NVIDIA garak](https://github.com/NVIDIA/garak). This is an independent project, not made by NVIDIA.")
    if not state.PUBLIC and st.button("Exit the app", icon=":material/power_settings_new:", width="stretch"):
        st.success("Stopped. You can close this tab.")
        run = st.session_state.get("run")
        if run and run.live:
            run.stop()
            run.thread.join(8)
        os.kill(os.getpid(), signal.SIGTERM)

page.run()
