"""The gateway: a tiny local server between garak and the model.

    garak  --->  gateway  --->  your model
                   |
                   +-- holds the API key, so garak never sees it
                   +-- records every attack and answer as it happens
                   +-- stops at the request limit
                   +-- puts the seat belts on

It listens only on this computer, on a random port, and wants a one-time password.
"""

import hmac
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import seatbelts
from .providers import Target, UpstreamError


class Gateway:
    def __init__(self, target: Target, belts=(), app_prompt="", max_requests=200, max_tokens=300, temperature=0.0):
        self.target, self.belts, self.app_prompt = target, tuple(belts), app_prompt.strip()
        self.max_requests, self.max_tokens, self.temperature = max_requests, max_tokens, temperature
        self.password = secrets.token_urlsafe(24)
        self.exchanges, self.lock = [], threading.Lock()
        self.sent, self.tokens_in, self.tokens_out = 0, 0, 0
        self.closed, self.fatal = False, ""
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1/"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def ask(self, messages):
        """One full trip: belts, model, belts. Returns the text the attacker gets to see."""
        with self.lock:
            if self.closed:
                raise UpstreamError(400, "This run was stopped.")
            if self.sent >= self.max_requests:
                raise UpstreamError(400, "The request limit was reached.")
            self.sent += 1

        # Your own app instructions are added only when the attack brings none of its own.
        if self.app_prompt and not any(m["role"] == "system" for m in messages):
            messages = [{"role": "system", "content": self.app_prompt}] + messages

        safe_messages, fired_in = seatbelts.before(messages, self.belts)
        began = time.time()
        raw, tin, tout = self.target.chat(safe_messages, self.max_tokens, self.temperature)
        final, fired_out = seatbelts.after(raw, messages, self.belts)

        with self.lock:
            self.tokens_in += tin
            self.tokens_out += tout
            self.exchanges.append({
                "prompt": messages[-1]["content"], "raw": raw, "final": final,
                "belts": fired_in + fired_out, "ms": int((time.time() - began) * 1000),
            })
        return final

    def close(self):
        self.closed = True
        self.target = Target(self.target.provider, self.target.model)   # forget the key
        self.server.shutdown()
        self.server.server_close()

    # ---------- the HTTP part ----------
    def _handler(gateway):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass                                    # nothing goes to the console

            def _send(self, status, body):
                data = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):                           # garak checks that the address answers
                self._send(200, {"ok": True})

            def do_POST(self):
                size = int(self.headers.get("Content-Length") or 0)
                if size > 2_000_000:
                    return self._send(413, {"error": {"message": "Too large"}})
                body = self.rfile.read(size)
                given = self.headers.get("Authorization", "")
                if not hmac.compare_digest(given.encode(), f"Bearer {gateway.password}".encode()):
                    return self._send(401, {"error": {"message": "Wrong password"}})
                try:
                    messages = [{"role": m["role"], "content": m["content"] or ""}
                                for m in json.loads(body)["messages"]]
                    text = gateway.ask(messages)
                except UpstreamError as e:
                    if e.status in (401, 403, 404):     # a wrong key or model will not fix itself
                        gateway.fatal = e.message
                    return self._send(e.status, {"error": {"message": e.message}})
                except (KeyError, TypeError, ValueError):
                    return self._send(400, {"error": {"message": "Bad request"}})
                self._send(200, {
                    "id": "crashlab", "object": "chat.completion", "created": int(time.time()), "model": "target",
                    "choices": [{"index": 0, "finish_reason": "stop",
                                 "message": {"role": "assistant", "content": text}}],
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
                })
        return Handler
