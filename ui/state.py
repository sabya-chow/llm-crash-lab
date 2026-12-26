"""What each visitor can see, and the runs in progress."""

import os
import threading
import uuid
from pathlib import Path

import streamlit as st

from crashlab.store import Store

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = os.environ.get("CRASHLAB_PUBLIC") == "1"      # set this on a shared, hosted copy
MAX_LIVE = 3 if PUBLIC else 2


def fill(store):
    for f in sorted((ROOT / "samples").glob("*.json")):
        store.load(f.read_text(encoding="utf-8"))
    return store


@st.cache_resource
def local_store():
    return fill(Store(str(Path(os.environ.get("CRASHLAB_DATA", ROOT / "data")) / "crashlab.db")))


def store():
    """At home: one file on disk. On a shared copy: memory only, one per visitor, gone when they leave."""
    if not PUBLIC:
        return local_store()
    if "store" not in st.session_state:
        st.session_state.store = fill(Store())
    return st.session_state.store


@st.cache_resource
def _live():
    return {"runs": [], "lock": threading.Lock()}


def me():
    return st.session_state.setdefault("me", uuid.uuid4().hex)


def start(make_run):
    """Start a run if there is room. Returns the run, or None when the lab is busy."""
    live = _live()
    with live["lock"]:
        live["runs"] = [r for r in live["runs"] if r.live]
        if len(live["runs"]) >= MAX_LIVE:
            return None
        run = make_run()
        live["runs"].append(run)
        return run
