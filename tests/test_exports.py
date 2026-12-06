import csv
import io

from speclock import exports


def test_formula_cells_escaped_numbers_untouched():
    out = exports.to_csv(["a", "=b"], [["=SUM(A1)", "+1", "-2", "@x", 5, -2.5, "ok", "\tx"]])
    rows = list(csv.reader(io.StringIO(out)))
    assert rows[0] == ["a", "'=b"]
    assert rows[1] == ["'=SUM(A1)", "'+1", "'-2", "'@x", "5", "-2.5", "ok", "'\tx"]


def test_report_escapes_html_and_shows_withheld():
    f = [{"requirement_id": "r1", "status": "unsure", "confidence": 0.3, "reason": "<script>x</script>",
          "sources": [{"doc": "spec", "page": 2, "quote": "must be 5 & 6"}], "handoff": {"to": "eor", "reason": "decide"}}]
    h = exports.report_html("T", "s", f, withheld=[{"requirement_id": "r1", "note": "n",
                            "dropped_quotes": [{"page": 1, "quote": "bad", "why": "not on page"}]}])
    assert "<script>" not in h and "&lt;script&gt;" in h and "Citation withheld" in h and "page 2" in h
    assert "http://" not in h and "https://" not in h
