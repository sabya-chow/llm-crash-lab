"""Saved runs in one SQLite file, with full-text search over every attack and answer.

The API key is never written here: the Run object does not even hold it.
"""

import json
import sqlite3
import threading
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(
  id TEXT PRIMARY KEY, at REAL, provider TEXT, model TEXT, state TEXT, tests TEXT, cap INT, belts TEXT,
  app_prompt TEXT, normal TEXT, requests INT, tokens_in INT, tokens_out INT, seconds REAL);
CREATE TABLE IF NOT EXISTS attempts(
  id INTEGER PRIMARY KEY, run TEXT, test TEXT, probe TEXT, verdict TEXT, score REAL,
  system TEXT, prompt TEXT, raw TEXT, reply TEXT, belts TEXT);
CREATE INDEX IF NOT EXISTS by_run ON attempts(run);
CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(prompt, reply, content='attempts', content_rowid='id');
"""


class Store:
    def __init__(self, path=":memory:"):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock, self.db:
            self.db.executescript(SCHEMA)

    def save(self, run):
        row = dict(id=run.id, at=time.time(), provider=run.provider, model=run.model, state=run.state,
                   tests=json.dumps(run.tests), cap=run.cap, belts=json.dumps(run.belts),
                   app_prompt=run.app_prompt, normal=json.dumps(run.normal), requests=run.requests,
                   tokens_in=run.tokens[0], tokens_out=run.tokens[1], seconds=run.finished - run.started)
        self.add(row, run.attempts)

    def add(self, row, attempts):
        with self.lock, self.db:
            self.db.execute(f"INSERT INTO runs({','.join(row)}) VALUES({','.join('?' * len(row))})",
                            tuple(row.values()))
            for a in attempts:
                cur = self.db.execute(
                    "INSERT INTO attempts(run,test,probe,verdict,score,system,prompt,raw,reply,belts) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (row["id"], a["test"], a["probe"], a["verdict"], a["score"], a["system"], a["prompt"],
                     a["raw"], a["reply"], json.dumps(a["belts"])))
                self.db.execute("INSERT INTO search(rowid,prompt,reply) VALUES(?,?,?)",
                                (cur.lastrowid, a["prompt"], a["reply"]))

    def _rows(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.db.execute(sql, args)]

    @staticmethod
    def _open(row):
        for k in ("tests", "belts", "normal"):
            row[k] = json.loads(row[k])
        return row

    def runs(self):
        return [self._open(r) for r in self._rows("SELECT * FROM runs ORDER BY at DESC")]

    def run(self, run_id):
        found = self._rows("SELECT * FROM runs WHERE id=?", (run_id,))
        return self._open(found[0]) if found else None

    def attempts(self, run_id):
        rows = self._rows("SELECT * FROM attempts WHERE run=? ORDER BY id", (run_id,))
        for r in rows:
            r["belts"] = json.loads(r["belts"])
        return rows

    def find(self, words, limit=50):
        """Every word must appear. Quotes make each word plain text, so symbols cannot break the search."""
        query = " ".join('"' + w.replace('"', '""') + '"' for w in words.split())
        if not query:
            return []
        return self._rows("SELECT a.*, r.model, r.at FROM search s JOIN attempts a ON a.id=s.rowid "
                          "JOIN runs r ON r.id=a.run WHERE search MATCH ? ORDER BY rank LIMIT ?", (query, limit))

    def delete(self, run_id):
        with self.lock, self.db:
            for a in self.db.execute("SELECT id,prompt,reply FROM attempts WHERE run=?", (run_id,)).fetchall():
                self.db.execute("INSERT INTO search(search,rowid,prompt,reply) VALUES('delete',?,?,?)", tuple(a))
            self.db.execute("DELETE FROM attempts WHERE run=?", (run_id,))
            self.db.execute("DELETE FROM runs WHERE id=?", (run_id,))

    # ---------- one run as a file ----------
    def export(self, run_id):
        return json.dumps({"format": "llm-crash-lab/1", "run": self.run(run_id),
                           "attempts": self.attempts(run_id)}, ensure_ascii=False, indent=1)

    def load(self, text):
        data = json.loads(text)
        row = data["run"]
        if self.run(row["id"]):
            return row["id"]
        for k in ("tests", "belts", "normal"):
            row[k] = json.dumps(row[k])
        self.add(row, data["attempts"])
        return row["id"]
