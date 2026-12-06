import json
import subprocess
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
SCH = lambda n: json.loads((ROOT / "schemas" / f"{n}.json").read_text())


def _load(n):
    return json.loads((EX / n).read_text())


def test_extract_and_check_match_schemas():
    for r in _load("extract.json")["requirements"]:
        jsonschema.validate(r, SCH("Requirement"))
    for f in _load("check.json")["findings"]:
        jsonschema.validate(f, SCH("Finding"))


def test_bid_recommendation_matches_schema():
    jsonschema.validate(_load("bid_level.json")["recommendation"], SCH("AwardRecommendation"))


def test_citations_resolve():
    for n in ("extract", "check", "bid_level"):
        r = subprocess.run([sys.executable, str(ROOT / "scripts/verify_citations.py"), str(EX / f"{n}.json")],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout


def test_report_is_self_contained_and_shows_withheld():
    h = (EX / "report.html").read_text()
    assert "Citation withheld" in h and "INJECTED DEMONSTRATION" in h
    assert "http://" not in h and "https://" not in h and "<script" not in h


def test_csv_has_no_unescaped_formula_cells():
    import csv
    for n in ("check.csv", "bid_level.csv"):
        for row in csv.reader((EX / n).open()):
            for c in row:
                assert not c.startswith(("=", "+", "-", "@")) or c[:1] == "'" or _num(c), c


def _num(c):
    try:
        float(c)
        return True
    except ValueError:
        return False


def test_manifest_has_cost_and_hashes():
    m = _load("run_manifest.json")
    assert m["runs"]["check"]["usd"] > 0 and len(m["input_sha256_16"]) == 6
