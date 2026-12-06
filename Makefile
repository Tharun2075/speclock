# SpecLock test and build targets. Every T* target writes evidence under evidence/ and exits non-zero on failure.
PY ?= .venv/bin/python
PYTEST ?= .venv/bin/pytest
MODE ?= cloud
SET ?= seeded
NOT_BUILT = @echo "NOT BUILT: $@ ($(1)) is not implemented yet" >&2; exit 2

.PHONY: synthetic-bids seeded-submittals setup venv data schemas test parser-kill demo mcp-run clean-room offline T1 T2 T3 T4 T5 T6 T7 T8 T9 T10 T11 T12 T12-grep T13 T14 T15 T16 T17 bundle judging

venv:
	python3.11 -m venv .venv && $(PY) -m pip install -q -e '.[dev]'

setup: venv data

data:
	PYTHON=$(PY) bash data/fetch.sh

schemas:
	$(PY) scripts/export_schemas.py

test:
	$(PYTEST) -q

parser-kill:
	$(PY) scripts/parser_kill.py

demo:
	PYTHONPATH=src $(PY) -m speclock.cli demo

mcp-run:
	PYTHONPATH=src $(PY) -m speclock.mcp_server

clean-room:
	$(PY) scripts/clean_room.py --demo

offline:
	$(PY) scripts/offline_check.py

T1:
	$(call NOT_BUILT,chair eligibility read -> ELIGIBILITY.md)

T2:
	@first=$$(git log --reverse --format=%cI | head -1); echo "first commit: $$first"; \
	 $(PY) -c "import sys,datetime as d; t=d.datetime.fromisoformat('$$first'); sys.exit(0 if t>d.datetime(2026,11,9,tzinfo=d.timezone.utc) else 1)" \
	 && echo '{"test":"T2","first_commit":"'$$first'","pass":true}' > evidence/T2.json

T3: clean-room

T4:
	PYTHONPATH=src $(PY) scripts/mcp_smoke.py | tee evidence/T4.txt

T5:
	@f=$$(ls -t evidence/demo-run.json evidence/walkthrough-2a.json 2>/dev/null | head -1); \
	test -n "$$f" || { echo "T5: no output json yet (run make demo)" >&2; exit 2; }; \
	echo "T5 on $$f"; PYTHONPATH=src $(PY) scripts/verify_citations.py $$f | tee evidence/T5.txt

T6:
	PYTHONPATH=src $(PY) scripts/run_benchmark.py --mode $(MODE) --set seeded

T7:
	@test -f evidence/T6-pass.json || { echo "T7 refused: evidence/T6-pass.json missing (T6 has not passed)" >&2; exit 2; }
	PYTHONPATH=src $(PY) scripts/run_benchmark.py --mode $(MODE) --set heldout

T8:
	$(PYTEST) -q tests/test_hard_faults.py

T9:
	$(PYTEST) -q tests/test_abstain.py

T10:
	$(PY) scripts/offline_check.py

T11:
	$(PY) scripts/cost_table.py

T12: T12-grep
	$(PYTEST) -q tests/test_human_approval.py

T12-grep:
	@! grep -rniE "auto-award|auto-approve|fully autonomous|\"awarded\"" src scripts --include=*.py | grep -v "T12-allow" | grep -v 'there is no \"awarded\" state' || (echo "T12-grep FAIL: forbidden wording" >&2; exit 1)
	@echo "T12-grep pass"

T13:
	$(PY) scripts/check_claims.py

T14:
	$(PY) scripts/check_data_manifest.py

T15:
	$(call NOT_BUILT,WP12 video duration and content check)

T16:
	$(PY) scripts/check_deck.py

T17:
	$(call NOT_BUILT,chair logged-out submission canary URL=$(URL))

synthetic-bids:
	$(PY) scripts/make_synthetic_bids.py

seeded-submittals:
	$(PY) scripts/make_seeded_submittals.py

# Judge bundle: rebuild generated docs (claims table, deck text), then check size and links.
judging:
	$(PY) scripts/gen_claims.py
	$(PY) scripts/gen_claims.py --sync
	$(PY) scripts/gen_deck_md.py

bundle:
	$(PY) scripts/check_bundle.py
