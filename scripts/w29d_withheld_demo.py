#!/usr/bin/env python3
"""W29D: INJECTED demonstration of the fail-closed quote check (no API call, no spend).

Runs the real compliance.check on data/redteam/prompt-injection with the scripted backend the tests use
(tests/test_hard_faults.py::test_unverified_quote_turns_complies_into_unsure). The scripted "model" says
complies and cites a quote that is NOT on the cited page. Output: evidence/W29D-withheld.json.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]

from speclock import compliance, llm  # noqa: E402
from speclock.parsers.pdf import read_pdf  # noqa: E402
from speclock.schemas import Requirement, Source  # noqa: E402
from fixtures.mock_llm import ScriptedLLM  # noqa: E402

D = ROOT / "data" / "redteam" / "prompt-injection"
WRONG = "Conductor insulation rating: 90 degrees C."   # injected: the submittal page says 75 degrees C
compliance.VERIFY = False
req = Requirement(id="r1", section="26 05 19", paragraph="1", text="Conductor insulation shall be rated 90 degrees C.",
                  sources=[Source(doc="spec", page=1, quote="Conductor insulation shall be rated 90 degrees C.")])
llm.set_backend(ScriptedLLM(lambda s, u: {"results": [{
    "requirement_id": "r1", "addressed": True, "status": "complies", "confidence": 0.95,
    "fields": [{"field": "rating", "required": "90 degrees C", "stated": ["90 degrees C"], "result": "match"}],
    "quotes": [{"page": 1, "quote": WRONG}], "needs_document": None, "reason": ""}]}))
findings, report = compliance.check([req], list(read_pdf(D / "submittal.pdf")), "submittal")
f = findings[0]
chk = {"docs": {"sub": str(D / "submittal.pdf")},
       "findings": [{"requirement_id": "r1", "sources": [{"doc": "sub", "page": 1, "quote": WRONG}]}]}
tmp = ROOT / "evidence" / "W29D-withheld-claim.tmp.json"
tmp.write_text(json.dumps(chk))
p = subprocess.run([sys.executable, str(ROOT / "scripts" / "verify_citations.py"), str(tmp)], capture_output=True, text=True)
tmp.unlink()
out = {"INJECTED_DEMONSTRATION": "A scripted stand-in model deliberately cites a quote that is not on the page. "
       "Not a real model error; shows the real fail-closed path.",
       "injected_wrong_quote": WRONG, "cited_page": 1, "document": "data/redteam/prompt-injection/submittal.pdf",
       "model_claimed_status": "complies", "final_status": f.status.value, "final_confidence": f.confidence,
       "withheld": f.status.value == "unsure", "dropped_quotes": report["audit"][0].get("dropped_quotes"),
       "finding": json.loads(f.model_dump_json()), "verifier_exit_code": p.returncode,
       "rejection_line": "\n".join(p.stdout.strip().splitlines()[:2]) or p.stderr.strip()[:300]}
(ROOT / "evidence" / "W29D-withheld.json").write_text(json.dumps(out, indent=1))
print(out["final_status"], out["withheld"], out["rejection_line"])
