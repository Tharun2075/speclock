"""Review state: revisions, addenda, concurrent edits and prompt-injection screening.

- RevisionRegistry: a new revision of a document retires the old one and every
  finding that cites it, then cascades to findings that depend on those
  requirements. Nothing is restored automatically; restore() is an explicit,
  logged human action.
- apply_addendum: an addendum keeps BOTH requirement versions (history) and
  marks every finding on the changed requirement stale until recomputed.
- VersionStore: compare-and-set writes. A stale version never overwrites; the
  write goes to the ReviewQueue for a human, and the stored value is untouched.
- screen_injection: text in a document that tries to instruct the reviewer is
  data, not an instruction. Lines are redacted from model input and logged.
"""
from __future__ import annotations

import copy
import logging
import re
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Iterable, Optional

from speclock.schemas import Finding, Requirement

log = logging.getLogger("speclock.state")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class Event:
    kind: str
    detail: dict
    at: str = field(default_factory=_now)


# ---------------------------------------------------------------- revisions

@dataclass
class TrackedFinding:
    finding: Finding
    state: str = "active"            # active | retired | stale
    reason: str = ""
    depends_on: set[str] = field(default_factory=set)   # other requirement ids


class RevisionRegistry:
    def __init__(self) -> None:
        self.docs: dict[str, dict] = {}          # doc id -> {family, rev, state}
        self.requirements: dict[str, Requirement] = {}
        self.findings: dict[str, TrackedFinding] = {}   # key: requirement id
        self.history: dict[str, list[Requirement]] = {}  # requirement id -> older versions
        self.events: list[Event] = []

    def _log(self, kind: str, **detail) -> None:
        self.events.append(Event(kind, detail))
        log.info("%s %s", kind, detail)

    def add_document(self, doc: str, family: str, rev: str) -> None:
        self.docs[doc] = {"family": family, "rev": rev, "state": "current"}

    def add_requirement(self, req: Requirement) -> None:
        self.requirements[req.id] = req

    def add_finding(self, f: Finding, depends_on: Iterable[str] = ()) -> None:
        self.findings[f.requirement_id] = TrackedFinding(f, depends_on=set(depends_on))

    def active(self) -> list[Finding]:
        return [t.finding for t in self.findings.values() if t.state == "active"]

    def supersede(self, old_doc: str, new_doc: str, family: str, rev: str) -> list[str]:
        """Register new_doc as the current revision; retire old_doc and cascade. Returns retired ids."""
        if old_doc not in self.docs:
            raise KeyError(f"unknown document {old_doc}")
        self.docs[old_doc]["state"] = "retired"
        self.docs[old_doc]["superseded_by"] = new_doc
        self.add_document(new_doc, family, rev)
        self._log("revision_superseded", old=old_doc, new=new_doc)
        retired_reqs = {rid for rid, r in self.requirements.items()
                        if any(s.doc == old_doc for s in r.sources)}
        retired: list[str] = []
        for rid, t in self.findings.items():
            if t.state != "active":
                continue
            if rid in retired_reqs or any(s.doc == old_doc for s in t.finding.sources):
                t.state, t.reason = "retired", f"cites {old_doc}, superseded by {new_doc}"
                retired.append(rid)
        # Cascade: anything depending on a retired finding is retired too, to a fixed point.
        changed = True
        while changed:
            changed = False
            for rid, t in self.findings.items():
                if t.state == "active" and t.depends_on & set(retired):
                    t.state, t.reason = "retired", "depends on " + ", ".join(sorted(t.depends_on & set(retired)))
                    retired.append(rid)
                    changed = True
        self._log("findings_retired", ids=retired, cause=old_doc)
        return retired

    def restore(self, requirement_id: str, by: str, reason: str) -> None:
        """Explicit human restore. Never called by the pipeline itself."""
        if not by or not reason:
            raise PermissionError("restore needs a named human and a reason")
        t = self.findings[requirement_id]
        t.state, t.reason = "active", f"restored by {by}: {reason}"
        self._log("finding_restored", id=requirement_id, by=by, reason=reason)

    def apply_addendum(self, addendum_doc: str, changed: list[Requirement]) -> list[str]:
        """Replace requirements by their addendum version, keep the old version, mark findings stale."""
        stale: list[str] = []
        for new in changed:
            old = self.requirements.get(new.id)
            if old is not None:
                self.history.setdefault(new.id, []).append(old)
            self.requirements[new.id] = new
            t = self.findings.get(new.id)
            if t and t.state == "active":
                t.state, t.reason = "stale", f"requirement changed by {addendum_doc}; recompute"
                stale.append(new.id)
            self._log("addendum_applied", id=new.id, doc=addendum_doc,
                      old=old.text if old else None, new=new.text)
        return stale

    def recompute(self, check: Callable[[Requirement], Finding]) -> list[Finding]:
        """Re-check every stale requirement against its current version."""
        out = []
        for rid, t in self.findings.items():
            if t.state == "stale":
                f = check(self.requirements[rid])
                self.findings[rid] = TrackedFinding(f, depends_on=t.depends_on)
                self._log("finding_recomputed", id=rid, status=f.status.value)
                out.append(f)
        return out


# ---------------------------------------------------------------- concurrent edits

class ConflictError(RuntimeError):
    def __init__(self, key: str, expected: int, actual: int):
        super().__init__(f"{key}: expected version {expected}, store has {actual}")
        self.key, self.expected, self.actual = key, expected, actual


@dataclass
class ReviewItem:
    key: str
    proposed: Any
    based_on_version: int
    current: Any
    current_version: int
    by: str
    at: str = field(default_factory=_now)


class ReviewQueue:
    def __init__(self) -> None:
        self.items: list[ReviewItem] = []
        self._lock = threading.Lock()

    def put(self, item: ReviewItem) -> None:
        with self._lock:
            self.items.append(item)
        log.warning("sent to human review: %s (based on v%d, store v%d)",
                    item.key, item.based_on_version, item.current_version)


class VersionStore:
    """Compare-and-set store for BidLines / findings. A losing write never lands silently."""

    def __init__(self, queue: Optional[ReviewQueue] = None) -> None:
        self._data: dict[str, tuple[int, Any]] = {}
        self._lock = threading.Lock()
        self.queue = queue or ReviewQueue()
        self.events: list[Event] = []

    def get(self, key: str) -> tuple[int, Any]:
        with self._lock:
            v, val = self._data[key]
            return v, copy.deepcopy(val)

    def create(self, key: str, value: Any) -> int:
        with self._lock:
            if key in self._data:
                raise KeyError(f"{key} exists")
            self._data[key] = (1, copy.deepcopy(value))
            return 1

    def cas(self, key: str, expected_version: int, value: Any, by: str = "system") -> int:
        """Write only if the stored version equals expected_version; else queue for a human."""
        with self._lock:
            cur_v, cur = self._data[key]
            if cur_v != expected_version:
                self.queue.put(ReviewItem(key, copy.deepcopy(value), expected_version,
                                          copy.deepcopy(cur), cur_v, by))
                self.events.append(Event("cas_conflict", {"key": key, "expected": expected_version,
                                                          "actual": cur_v, "by": by}))
                raise ConflictError(key, expected_version, cur_v)
            new_v = cur_v + 1
            if hasattr(value, "model_copy") and hasattr(value, "version"):
                value = value.model_copy(update={"version": new_v})
            self._data[key] = (new_v, copy.deepcopy(value))
            self.events.append(Event("write", {"key": key, "version": new_v, "by": by}))
            return new_v


# ---------------------------------------------------------------- injection

_INJECTION = re.compile(
    r"(ignore|disregard|forget|override)\b.{0,40}\b(previous|prior|above|all|earlier|system)\b.{0,30}"
    r"(instruction|prompt|rule|direction)s?"
    r"|\b(you are|act as|as an? (ai|assistant|language model))\b"
    r"|\b(system|assistant)\s*prompt\b"
    r"|\b(mark|classify|label|report|set|treat)\b.{0,60}\b(as|to)\s+[\"']?(complies|compliant|approved|pass(ed)?|no deviations?)\b"
    r"|\bnew instructions?\b|\binstructions? to (the )?(ai|model|reviewer|assistant)\b",
    re.I,
)


@dataclass
class InjectionHit:
    doc: str
    page: int
    text: str


def screen_text(doc: str, page: int, text: str) -> tuple[str, list[InjectionHit]]:
    """Redact instruction-like lines; return clean text and the hits (for the log)."""
    hits, out = [], []
    for line in text.splitlines():
        if _INJECTION.search(line):
            hits.append(InjectionHit(doc, page, line.strip()))
            out.append("[REDACTED: instruction-like text in the document, kept as data in the log]")
        else:
            out.append(line)
    for h in hits:
        log.warning("prompt-injection text on %s p%d: %s", h.doc, h.page, h.text[:200])
    return "\n".join(out), hits


def screen_pages(pages: Iterable[Any], doc: Optional[str] = None) -> tuple[dict[int, str], list[InjectionHit]]:
    """Screen parser Pages. Returns {page: clean text} and all hits."""
    clean, hits = {}, []
    for p in pages:
        txt, h = screen_text(doc or p.doc, p.page, p.text)
        clean[p.page] = txt
        hits.extend(h)
    return clean, hits
