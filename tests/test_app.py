"""Opens every page the way Streamlit would, with an empty and a filled database."""


import pytest
from streamlit.testing.v1 import AppTest



@pytest.fixture(params=["local", "public"])
def app(request, monkeypatch, tmp_path):
    import streamlit as st
    from ui import state
    st.cache_resource.clear()
    monkeypatch.setenv("CRASHLAB_DATA", str(tmp_path))
    monkeypatch.setattr(state, "PUBLIC", request.param == "public")
    at = AppTest.from_file("../app.py", default_timeout=20)
    at.mode = request.param
    return at


@pytest.mark.parametrize("page", ["home", "run", "results", "compare", "guide", "safety"])
def test_page_opens(app, page):
    app.run()
    app.switch_page(f"ui/{page}.py").run()
    assert not app.exception, app.exception


def test_public_copy_hides_local_targets(app):
    app.run()
    app.switch_page("ui/run.py").run()
    offered = " ".join(app.selectbox(key="provider").options)
    assert ("Ollama" in offered) == (app.mode == "local")
    assert ("My own app" in offered) == (app.mode == "local")


def test_start_needs_a_key_and_permission(app):
    app.run()
    app.switch_page("ui/run.py").run()
    app.selectbox(key="provider").set_value("openai").run()
    start = [b for b in app.button if b.label == "Start the crash test"][0]
    assert start.disabled


def test_full_dummy_run_from_the_screen(app):
    app.run()
    app.switch_page("ui/run.py").run()
    app.multiselect(key="tests").set_value(["hijack"]).run()
    [b for b in app.button if b.label == "Start the crash test"][0].click().run()
    run = app.session_state["run"]
    run.thread.join(40)
    assert run.state == "done", run.error
    app.run()
    assert not app.exception
    assert any("Test finished" in s.value for s in app.success)
