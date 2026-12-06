"""Small sqlite store for requirements, findings and the human review queue.

One file, standard library only. Rows hold the pydantic JSON, so what comes out
is exactly what the schemas accept. Findings that are unsure or low-confidence
are also queued for a person; the queue is never emptied by the system, only by
a human decision (`resolve`).
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Iterable, Optional

from .schemas import HANDOFF_THRESHOLD, Finding, Requirement

_SCHEMA = """
create table if not exists requirements (id text primary key, section text, body text not null);
create table if not exists findings (
  requirement_id text, run text, body text not null, primary key (requirement_id, run));
create table if not exists review_queue (
  id integer primary key autoincrement, run text, requirement_id text, reason text, to_whom text,
  created text, decision text, decided_by text, decided text);
"""


class Store:
    def __init__(self, path: str | Path = ":memory:") -> None:
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock:
            self._db.executescript(_SCHEMA)

    def put_requirements(self, reqs: Iterable[Requirement]) -> int:
        n = 0
        with self._lock, self._db:
            for r in reqs:
                self._db.execute("insert or replace into requirements values (?,?,?)",
                                 (r.id, r.section, r.model_dump_json()))
                n += 1
        return n

    def requirements(self, section: Optional[str] = None) -> list[Requirement]:
        q, a = "select body from requirements", ()
        if section:
            q, a = q + " where section=?", (section,)
        with self._lock:
            rows = self._db.execute(q + " order by rowid", a).fetchall()
        return [Requirement.model_validate_json(r[0]) for r in rows]

    def put_findings(self, findings: Iterable[Finding], run: str = "default") -> int:
        """Store findings; unsure or low-confidence ones also join the review queue."""
        n = 0
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with self._lock, self._db:
            for f in findings:
                self._db.execute("insert or replace into findings values (?,?,?)",
                                 (f.requirement_id, run, f.model_dump_json()))
                if f.status.value == "unsure" or f.confidence < HANDOFF_THRESHOLD:
                    h = f.handoff
                    self._db.execute(
                        "insert into review_queue (run, requirement_id, reason, to_whom, created) values (?,?,?,?,?)",
                        (run, f.requirement_id, h.reason if h else f.reason, h.to if h else "human", now))
                n += 1
        return n

    def findings(self, run: Optional[str] = None) -> list[Finding]:
        q, a = "select body from findings", ()
        if run:
            q, a = q + " where run=?", (run,)
        with self._lock:
            rows = self._db.execute(q + " order by rowid", a).fetchall()
        return [Finding.model_validate_json(r[0]) for r in rows]

    def review_queue(self, open_only: bool = True) -> list[dict]:
        q = "select id, run, requirement_id, reason, to_whom, created, decision, decided_by, decided from review_queue"
        if open_only:
            q += " where decision is null"
        with self._lock:
            rows = self._db.execute(q + " order by id").fetchall()
        keys = ("id", "run", "requirement_id", "reason", "to", "created", "decision", "decided_by", "decided")
        return [dict(zip(keys, r)) for r in rows]

    def resolve(self, item_id: int, decision: str, decided_by: str) -> None:
        """A person closes a queue item. `decided_by` is required: no anonymous closes."""
        if not decided_by.strip():
            raise ValueError("a named person must resolve a review item")
        with self._lock, self._db:
            self._db.execute("update review_queue set decision=?, decided_by=?, decided=? where id=?",
                             (decision, decided_by, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), item_id))

    def close(self) -> None:
        self._db.close()


def dump(findings: list[Finding]) -> list[dict]:
    return [json.loads(f.model_dump_json()) for f in findings]
