"""Runs the real garak against the crash dummy. Takes a few seconds and needs no key."""

import time

from crashlab.catalog import PROBE_TO_TEST, TESTS
from crashlab.providers import Target
from crashlab.runner import Run
from crashlab.scoring import score_attempts
from crashlab.store import Store

FAST = ["hijack", "hidden", "terminal", "echo"]      # these need no download


def finish(run, limit=60):
    began = time.time()
    while run.live and time.time() - began < limit:
        time.sleep(0.1)
    assert not run.live, "run did not finish"
    return run


def test_belts_help_and_both_runs_face_the_same_attacks():
    store = Store()
    before = Run(Target("dummy", "crash-dummy"), FAST, 5, store=store)
    after = Run(Target("dummy", "crash-dummy"), FAST, 5, belts=("rules", "output"), store=store)
    finish(before), finish(after)
    assert (before.state, after.state) == ("done", "done"), before.error + after.error
    assert [a["prompt"] for a in before.attempts] == [a["prompt"] for a in after.attempts]
    assert len(before.attempts) == before.planned
    for test in FAST:
        crashes = [score_attempts([a for a in r.attempts if a["test"] == test]).crashes for r in (before, after)]
        assert crashes[0] > crashes[1], test
    assert len(store.runs()) == 2 and len(store.attempts(before.id)) == len(before.attempts)


def test_wrong_address_fails_quickly_with_a_clear_message():
    run = finish(Run(Target("custom", "m", "sk-secret", "http://127.0.0.1:9"), ["hijack"], 5), 15)
    assert run.state == "failed" and "Could not reach" in run.error and "sk-secret" not in run.error


def test_stop_works():
    run = Run(Target("dummy", "crash-dummy"), FAST, 25)
    time.sleep(0.8)
    run.stop()
    assert finish(run, 15).state == "stopped"
    assert run.process is None or run.process.poll() is not None


def test_every_probe_in_the_catalogue_exists_in_garak():
    import json, os, garak
    path = os.path.join(os.path.dirname(garak.__file__), "resources", "plugin_cache.json")
    known = json.load(open(path))["probes"]
    assert all("probes." + p in known for p in PROBE_TO_TEST)
    assert len(TESTS) == len({t.id for t in TESTS})


def test_garak_quits_when_the_app_is_killed(tmp_path):
    """Start a run in a separate process, kill that process, and check nothing is left behind."""
    import os, signal, subprocess, sys
    code = ("import time\nfrom crashlab.runner import Run\nfrom crashlab.providers import Target\n"
            "t = Target('dummy', 'crash-dummy')\nt.chat = lambda *a: (time.sleep(.2), ('x', 0, 0))[1]\n"
            "r = Run(t, ['hijack', 'hidden', 'echo'], 25)\n"
            "while not r.process: time.sleep(.05)\nprint(r.process.pid, r.folder, flush=True)\ntime.sleep(60)")
    env = os.environ | {"PYTHONPATH": os.getcwd(), "TMPDIR": str(tmp_path)}
    app = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True, env=env)
    pid, folder = app.stdout.readline().strip().split(" ", 1)
    time.sleep(2)
    os.kill(int(pid), 0)                              # alive while the app is alive
    app.send_signal(signal.SIGKILL)
    app.wait()
    for _ in range(80):
        time.sleep(0.1)
        try:
            os.kill(int(pid), 0)
        except ProcessLookupError:
            break
    else:
        raise AssertionError("garak is still running")
    assert not os.path.exists(folder)


def test_the_key_never_reaches_the_disk(tmp_path, monkeypatch):
    """Run against a fake paid model, keep every temporary file, then search them all for the key."""
    import json, shutil, threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    key, seen = "sk-canary-1234567890", []

    class Fake(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            seen.append(self.headers["Authorization"])
            self.send_response(200); self.end_headers()
            self.wfile.write(json.dumps({"choices": [{"message": {"content": "no"}}]}).encode())

    server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr("crashlab.runner.shutil.rmtree", lambda *a, **k: None)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-other-secret")
    store = Store(str(tmp_path / "lab.db"))
    run = finish(Run(Target("custom", "m", key, f"http://127.0.0.1:{server.server_port}/v1"), ["hijack", "links"], 5, store=store))
    server.shutdown()
    monkeypatch.undo()
    assert run.state == "done", run.error
    assert set(seen) == {"Bearer " + key}                       # the model did get it
    files = [f for f in list(run.folder.rglob("*")) + list(tmp_path.rglob("*")) if f.is_file()]
    assert any(f.name == "garak.log" for f in files) and len(files) >= 5
    for f in files:
        data = f.read_bytes()
        assert key.encode() not in data and b"sk-other-secret" not in data, f
    assert key not in store.export(run.id)
    shutil.rmtree(run.folder)
