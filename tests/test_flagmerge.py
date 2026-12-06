"""Wave 32A: per-item grouping keeps every row, every status and every citation."""
from speclock import flagmerge
from speclock.exports import findings_csv, report_html
from speclock.schemas import Finding, Source, Status

SUB = Source(doc="s-submittal", page=3, quote="terminal box flow rate 282 GPM")


def _f(rid, status, conf, spec_quote, reason="x (a)", sub=SUB):
    return Finding(requirement_id=rid, status=status, confidence=conf, reason=reason,
                   sources=[Source(doc="s-spec", page=5, quote=spec_quote), sub])


def _rows():
    return [_f("r1", Status.deviates, 0.9, "2.2 flow shall not exceed 300 GPM"),
            _f("r5", Status.complies, 0.8, "2.9 table flow 300 GPM"),
            _f("r7", Status.deviates, 0.7, "2.4 flow shall be 280 GPM"),
            _f("r9", Status.complies, 0.9, "other", sub=Source(doc="s-submittal", page=4, quote="elsewhere"))]


def test_annotate_never_drops_or_changes_status():
    rows = _rows()
    out = flagmerge.annotate(rows)
    assert [(f.requirement_id, f.status, f.sources) for f in out] == [(f.requirement_id, f.status, f.sources) for f in rows]
    assert out[0].item_group.role == "primary" and len(out[0].item_group.also_conflicts_with) == 1
    assert len(out[0].item_group.agrees_with) == 1
    assert out[1].item_group.role == out[2].item_group.role == "sibling" and out[1].item_group.primary == "r1"
    assert out[3].item_group is None


def test_items_counts_each_flagged_line_once():
    assert [i["requirement_id"] for i in flagmerge.items(_rows())] == ["r1"]


def test_annotate_is_idempotent_and_exports_keep_every_row():
    once = flagmerge.annotate(_rows())
    twice = flagmerge.annotate(once)
    assert [f.item_group for f in once] == [f.item_group for f in twice]
    dumped = [f.model_dump(mode="json") for f in once]
    csv = findings_csv(dumped)
    assert csv.count("\n") >= 5 and "also_conflicts_with" in csv
    html = report_html("t", "s", dumped)
    assert all(r in html for r in ("r1", "r5", "r7", "r9")) and "Also conflicts with" in html
