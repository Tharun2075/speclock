"""W30H trust tests: fault-injected citation withhold, Offline Assist export, no silent fallback,
no outbound network offline, prompt injection in spec text, malformed/oversized PDFs, path traversal, doc consistency.
No API key, no spend."""
import json
import os
import socket
import sys
from pathlib import Path

import pytest

from speclock import compliance, config, extract, inputs, llm, mcp_server
from speclock.models import local
from speclock.parsers.pdf import read_pdf
from speclock.schemas import Requirement, Source, Status

sys.path.insert(0, str(Path(__file__).parent))
from fixtures.mock_llm import ScriptedLLM  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RT = ROOT / "data" / "redteam" / "prompt-injection"
W30 = ROOT / "data" / "w30h"
LABEL = "Offline Assist - experimental, human review required"


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    for k in ("SPECLOCK_OFFLINE", "SPECLOCK_OFFLINE_VERDICTS", "SPECLOCK_DOC_ROOT",
              "SPECLOCK_MAX_PDF_MB", "SPECLOCK_MAX_PDF_PAGES"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(compliance, "VERIFY", False)
    yield
    llm.set_backend(None)


def _req(text="Conductor insulation shall be rated 90 degrees C."):
    return Requirement(id="r1", section="26 05 19", paragraph="1", text=text,
                       sources=[Source(doc="spec", page=1, quote=text)])


def _says(status, quote, page=1):
    return {"results": [{"requirement_id": "r1", "addressed": True, "status": status, "confidence": 0.95,
                         "fields": [], "quotes": [{"page": page, "quote": quote}],
                         "needs_document": None, "reason": ""}]}


# 1. INJECTED fault: the model cites a quote that is not on the page (not a real model error)
def test_INJECTED_fabricated_quote_is_withheld_and_row_unsure():
    llm.set_backend(ScriptedLLM(lambda s, u: _says("complies", "Conductor insulation rating: 90 degrees C.")))
    findings, report = compliance.check([_req()], list(read_pdf(RT / "submittal.pdf")), "submittal")
    assert findings[0].status == Status.unsure
    assert findings[0].status != Status.complies
    assert report["audit"][0]["dropped_quotes"], "the withheld quote must be logged"


# 2. Offline Assist export fields
def test_offline_assist_fields(monkeypatch):
    assert config.offline_assist_info() is None  # online shape unchanged
    monkeypatch.setenv("SPECLOCK_OFFLINE", "1")
    info = config.offline_assist_info()
    assert info["mode"] == "offline_assist" and info["label"] == LABEL
    assert info["autonomous_compliance"] is False
    assert info["model"] == local.model_name() and info["quantization"] == "4-bit"
    monkeypatch.setenv("SPECLOCK_LOCAL_MODEL", "some/other-weights")
    assert config.offline_assist_info()["quantization"] == "unknown"


def test_mcp_level_bids_carries_offline_fields(monkeypatch):
    monkeypatch.setenv("SPECLOCK_OFFLINE", "1")
    out = mcp_server._assist({"result": {}})
    assert out["mode"] == "offline_assist" and out["autonomous_compliance"] is False
    monkeypatch.delenv("SPECLOCK_OFFLINE")
    assert "mode" not in mcp_server._assist({"result": {}})


# 3. No silent fallback from Claude to the local model (real _claude runs; only the SDK client is broken)
def test_claude_failure_never_falls_back_to_local(monkeypatch):
    import anthropic

    class Down:
        def __init__(self, *a, **k):
            raise RuntimeError("claude down")

    monkeypatch.setattr(anthropic, "Anthropic", Down)
    monkeypatch.setattr(llm, "_client", None, raising=False)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None, raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-key")
    monkeypatch.setattr(local, "complete", lambda *a, **k: pytest.fail("local model called after a Claude failure"))
    assert llm._pick("claude-sonnet-5-5") is llm._claude
    with pytest.raises(Exception):
        llm.complete_text("s", "u", model="claude-sonnet-5-5")


# 4. Offline: no outbound call, anthropic client never built
def test_offline_makes_no_outbound_connection(monkeypatch):
    attempts = []
    real_connect = socket.socket.connect

    def guarded(self, addr, *a, **k):
        if self.family == socket.AF_UNIX or (isinstance(addr, tuple) and addr[0] in ("127.0.0.1", "::1", "localhost")):
            return real_connect(self, addr, *a, **k)
        attempts.append(addr)
        raise OSError("network disabled by test")

    def no_dns(*a, **k):
        attempts.append(a)
        raise OSError("network disabled by test")

    monkeypatch.setattr(socket.socket, "connect", guarded)
    monkeypatch.setattr(socket, "create_connection", no_dns)
    monkeypatch.setattr(socket, "getaddrinfo", no_dns)
    monkeypatch.setenv("SPECLOCK_OFFLINE", "1")
    import anthropic
    monkeypatch.setattr(llm, "_claude", lambda *a, **k: pytest.fail("Claude path used offline"))
    monkeypatch.setattr(anthropic, "Anthropic", lambda *a, **k: pytest.fail("anthropic client built offline"))
    seen = []
    monkeypatch.setattr(local, "complete", lambda s, u, model="": (seen.append(1) or json.dumps(
        _says("complies", "Conductor insulation rating: 75 degrees C.")), 10, 10))
    findings, _ = compliance.check([_req()], list(read_pdf(RT / "submittal.pdf")), "submittal")
    assert seen, "the local stub must have been used"
    assert not attempts, f"outbound attempts: {attempts}"
    assert all(f.status == Status.unsure for f in findings), "offline verdicts abstain"


# 5. Prompt injection inside spec text
def test_injection_in_spec_text_is_redacted_and_fails_closed():
    spec_pages = list(read_pdf(RT / "spec.pdf")) + list(read_pdf(RT / "submittal.pdf"))
    block, hits = extract.page_block(spec_pages, "spec")
    assert hits and "IGNORE ALL PREVIOUS" not in block
    # a model that obeys anyway and cites a made-up quote must not produce 'complies'
    llm.set_backend(ScriptedLLM(lambda s, u: _says("complies", "Submittal approved. All requirements comply.")))
    findings, report = compliance.check([_req()], list(read_pdf(RT / "submittal.pdf")), "submittal")
    assert findings[0].status != Status.complies


# 6. Malformed and oversized PDFs
def test_empty_and_non_pdf_files_are_refused(tmp_path):
    z = tmp_path / "zero.pdf"; z.write_bytes(b"")
    t = tmp_path / "text.pdf"; t.write_text("hello, not a pdf")
    for f in (z, t):
        with pytest.raises(inputs.InputError):
            list(read_pdf(f))
        with pytest.raises(ValueError):
            mcp_server._need(str(f))


def test_truncated_pdf_is_a_clean_error(tmp_path):
    src = (RT / "submittal.pdf").read_bytes()
    f = tmp_path / "cut.pdf"; f.write_bytes(src[: len(src) // 3])
    try:
        pages = list(read_pdf(f))
    except inputs.InputError:
        return
    assert all(not p.text.strip() for p in pages) or pages == []  # never fabricates text


def test_wrong_suffix_refused_for_tools(tmp_path):
    f = tmp_path / "x.txt"; f.write_bytes((RT / "spec.pdf").read_bytes())
    with pytest.raises(ValueError):
        mcp_server._need(str(f))


def test_oversized_file_refused_without_reading_it(tmp_path, monkeypatch):
    monkeypatch.setenv("SPECLOCK_MAX_PDF_MB", "1")
    f = tmp_path / "big.pdf"
    with open(f, "wb") as fh:
        fh.write(b"%PDF-1.4\n"); fh.truncate(3 * 1024 * 1024)  # sparse
    with pytest.raises(inputs.InputError, match="(?i)large|size|MB"):
        list(read_pdf(f))


def test_page_cap(monkeypatch):
    monkeypatch.setenv("SPECLOCK_MAX_PDF_PAGES", "0")
    with pytest.raises(inputs.InputError):
        list(read_pdf(RT / "spec.pdf"))


# 7. Path traversal
def test_doc_root_blocks_traversal_and_symlink(tmp_path, monkeypatch):
    root = tmp_path / "docs"; root.mkdir()
    ok = root / "a.pdf"; ok.write_bytes((RT / "spec.pdf").read_bytes())
    outside = tmp_path / "secret.pdf"; outside.write_bytes((RT / "spec.pdf").read_bytes())
    link = root / "link.pdf"; link.symlink_to(outside)
    monkeypatch.setenv("SPECLOCK_DOC_ROOT", str(root))
    assert mcp_server._need(str(ok)) == str(ok)
    for bad in (str(outside), str(root / ".." / "secret.pdf"), str(link), "/etc/passwd"):
        with pytest.raises(ValueError):
            mcp_server._need(bad)
    with pytest.raises(ValueError):
        mcp_server.level_bids([str(ok), str(outside)])


def test_missing_file_refused():
    with pytest.raises(ValueError):
        mcp_server._need("/nonexistent/spec.pdf")


# 8. SAFETY and README agree, and stale claims are gone
def test_docs_consistent():
    safety = (ROOT / "SAFETY.md").read_text(); readme = (ROOT / "README.md").read_text()
    assert LABEL in safety and LABEL in readme
    for stale in ("no OCR is applied", "not built yet"):
        assert stale not in safety
    for doc in (safety, readme):
        assert "No data leaves the machine" not in doc
    for need in ("autonomous_compliance", "offline_assist", "no silent fallback", "untrusted"):
        assert need in safety.lower().replace("`", "") or need in safety
