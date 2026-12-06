"""Second-pass general notes (W32B, SPECLOCK_NOTES2=1).

A Part 1 general note ("All enclosures furnished under this Section shall be rated NEMA 4X.") is checked in its
own batch AFTER the normal product check. The first pass is never touched: the note rows are not in it, so no
complies / deviates / unsure verdict of any Part 2 row can change. Only a note verdict of deviates whose
submittal quote passed the citation check is added (one finding under the note's own id, with the note quote
and the submittal quote cited). complies / unsure / missing note verdicts are dropped, not reported."""
from __future__ import annotations

import os
from typing import Any

from . import compliance, notes
from .schemas import Finding, Requirement, Status

NOTE = ("GENERAL NOTE CHECK. Each requirement below is a general note from Part 1 that applies to EVERY product, "
        "component and accessory in the submittal that falls in the category it names, even when the submittal "
        "calls that item by another name (a hanger enclosure, a guide rail finish, a control box). Read every "
        "table row, schedule, footnote and option line. Answer deviates when ANY one such item conflicts with "
        "the note, quoting that item's own submittal line and page; honor exceptions and addenda in the note; "
        "answer complies only when every item in the category meets it; answer missing when no item falls in "
        "the category. A value that is lower, shorter, a different standard or a different class than the note names "
        "is a deviation: answer deviates, not unsure, unless the submittal gives another line that proves the item "
        "meets the note.\n\n")


def on() -> bool:
    return os.environ.get("SPECLOCK_NOTES2") == "1"


def note_requirements(requirements: list[Requirement], findings: list[Finding]) -> list[Requirement]:
    have = {f.requirement_id for f in findings}
    return [r for r in requirements if r.id not in have and notes.is_general_note(r)]


def add_flags(requirements: list[Requirement], findings: list[Finding], sub_pages: list[Any], sub_doc: str,
              spec_index: Any = None) -> list[Finding]:
    """Findings to append: deviates on a note row only. Never edits or removes an existing finding."""
    todo = note_requirements(requirements, findings)
    if not todo:
        return []
    extra, _ = compliance.check(todo, sub_pages, sub_doc, spec_index=spec_index, note=NOTE)
    return [f for f in extra if f.status == Status.deviates and any(s.doc == sub_doc for s in f.sources)]
