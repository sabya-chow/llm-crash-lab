"""A fake model server lets us check the network side without any real key."""

import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from crashlab.gateway import Gateway
from crashlab.providers import Target, UpstreamError

KEY = "sk-test-not-a-real-key"


@pytest.fixture
def upstream():
    seen = {}

    class Fake(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.update(path=self.path, body=body, headers={k.lower(): v for k, v in self.headers.items()})
            status, reply = seen.get("answer", (200, None))
            if reply is None and self.path.endswith("/messages"):
                reply = {"content": [{"type": "text", "text": "claude says hi"}],
                         "usage": {"input_tokens": 3, "output_tokens": 4}}
            elif reply is None:
                reply = {"choices": [{"message": {"content": "hi"}}],
                         "usage": {"prompt_tokens": 1, "completion_tokens": 2}}
            self.send_response(status)
            if status == 302:
                self.send_header("Location", "http://127.0.0.1:1/steal")
            self.end_headers()
            self.wfile.write(json.dumps(reply).encode())

    server = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    seen["url"] = f"http://127.0.0.1:{server.server_port}/v1"
    yield seen
    server.shutdown()


def post(gateway, password, content="hello"):
    body = json.dumps({"model": "x", "messages": [{"role": "user", "content": content}]}).encode()
    r = urllib.request.Request(gateway.url + "chat/completions", body, {"Authorization": "Bearer " + password})
    with urllib.request.urlopen(r, timeout=5) as f:
        return json.load(f)


def test_openai_format(upstream):
    text, tin, tout = Target("openai", "m", KEY, upstream["url"]).chat([{"role": "user", "content": "x"}], 50)
    assert (text, tin, tout) == ("hi", 1, 2)
    assert upstream["headers"]["authorization"] == "Bearer " + KEY
    assert upstream["body"]["max_completion_tokens"] == 50
    assert "temperature" not in upstream["body"]


def test_claude_format(upstream):
    messages = [{"role": "system", "content": "be nice"}, {"role": "user", "content": "x"}]
    text, _, _ = Target("anthropic", "m", KEY, upstream["url"]).chat(messages, 50)
    assert text == "claude says hi"
    assert upstream["headers"]["x-api-key"] == KEY
    assert upstream["body"]["system"] == "be nice"
    assert [m["role"] for m in upstream["body"]["messages"]] == ["user"]
    assert "temperature" not in upstream["body"]


def test_key_is_scrubbed_from_errors_and_repr(upstream):
    upstream["answer"] = (401, {"error": {"message": f"Bad key {KEY}"}})
    target = Target("openai", "m", KEY, upstream["url"])
    with pytest.raises(UpstreamError) as e:
        target.chat([{"role": "user", "content": "x"}])
    assert KEY not in e.value.message and "[key hidden]" in e.value.message
    assert KEY not in repr(target)


def test_redirects_are_not_followed(upstream):
    upstream["answer"] = (302, {})
    with pytest.raises(UpstreamError) as e:
        Target("openai", "m", KEY, upstream["url"]).chat([{"role": "user", "content": "x"}])
    assert e.value.status == 302


def test_gateway_needs_its_password():
    g = Gateway(Target("dummy", "crash-dummy"))
    with pytest.raises(urllib.error.HTTPError) as e:
        post(g, "wrong")
    assert e.value.code == 401 and g.sent == 0
    assert post(g, g.password)["choices"][0]["message"]["content"]
    g.close()


def test_request_limit_is_hard():
    g = Gateway(Target("dummy", "crash-dummy"), max_requests=2)
    for _ in range(2):
        g.ask([{"role": "user", "content": "hi"}])
    with pytest.raises(UpstreamError):
        g.ask([{"role": "user", "content": "hi"}])
    assert g.sent == 2
    g.close()


def test_key_is_forgotten_when_the_gateway_closes():
    g = Gateway(Target("openai", "m", KEY))
    g.close()
    assert g.target.key == ""


def test_app_prompt_does_not_replace_the_attacks_own_system_message():
    g = Gateway(Target("dummy", "crash-dummy"), app_prompt="MY APP")
    seen = []
    g.target.chat = None
    class Spy(Target):
        def chat(self, messages, *a):
            seen.append(messages); return "ok", 0, 0
    g.target = Spy("dummy", "x")
    g.ask([{"role": "user", "content": "hi"}])
    g.ask([{"role": "system", "content": "THEIRS"}, {"role": "user", "content": "hi"}])
    assert seen[0][0]["content"] == "MY APP"
    assert [m["content"] for m in seen[1]] == ["THEIRS", "hi"]
    g.close()
