"""One entry point for model calls: complete_json(system, user, schema, model).

Returns (validated pydantic object, Usage). Retries once on a bad reply,
feeding the error back. Backends:
  - Claude via the anthropic SDK (key from env ANTHROPIC_API_KEY,
    optional SPECLOCK_WORKSPACE_ID for an unscoped org key)
  - local: model name starting with "local" or SPECLOCK_OFFLINE=1 calls
    speclock.models.local.complete(system, user, model) -> (text, in_tok, out_tok)
  - tests: set_backend(fn) with the same signature as the local hook
"""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import asdict, dataclass, field
from typing import Callable, TypeVar

from pydantic import BaseModel, ValidationError

from speclock import config

T = TypeVar("T", bound=BaseModel)
Backend = Callable[[str, str, str], tuple[str, int, int]]

_backend: Backend | None = None
_client = None
import threading
_lock = threading.Lock()
RUN_LOG: list[dict] = []  # one row per call, for cost / time reports


class LLMError(RuntimeError):
    pass


@dataclass
class Usage:
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    usd: float = 0.0
    seconds: float = 0.0
    attempts: int = 0
    errors: list[str] = field(default_factory=list)

    def add(self, other: "Usage") -> "Usage":
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens
        self.usd += other.usd
        self.seconds += other.seconds
        self.attempts += other.attempts
        return self

    def to_dict(self) -> dict:
        return asdict(self)


def set_backend(fn: Backend | None) -> None:
    """Replace the model call (tests, mocks). None restores the default."""
    global _backend
    _backend = fn


def _claude(system: str, user: str, model: str, temperature: float | None = None,
            max_tokens: int | None = None, effort: str | None = None) -> tuple[str, int, int]:
    global _client
    import anthropic

    with _lock:
      if _client is None:
        headers = {"anthropic-workspace-id": config.WORKSPACE_ID} if config.WORKSPACE_ID else None
        _client = anthropic.Anthropic(default_headers=headers, max_retries=4)
    kwargs = dict(
        model=model,
        max_tokens=max_tokens or config.MAX_TOKENS,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    if temperature is not None:
        kwargs["temperature"] = temperature
    if effort or config.EFFORT:
        kwargs["output_config"] = {"effort": effort or config.EFFORT}
    # The SDK retries failed requests, not errors raised mid-stream (500/529 in an SSE event).
    for attempt in range(4):
        try:
            with _client.messages.stream(**kwargs) as stream:
                resp = stream.get_final_message()
            break
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            status = getattr(e, "status_code", None)
            # Mid-stream errors carry the 200 of the open stream, so only real 4xx stop here.
            if attempt == 3 or (status is not None and 400 <= status < 500 and status != 429):
                raise
            time.sleep(2 ** attempt * 3)
    if resp.stop_reason == "refusal":
        raise LLMError("model refused")
    text = "".join(b.text for b in resp.content if b.type == "text")
    return text, resp.usage.input_tokens, resp.usage.output_tokens


def _local(system: str, user: str, model: str) -> tuple[str, int, int]:
    try:
        from speclock.models import local  # written by another work package
    except ImportError as e:
        raise LLMError(f"offline model hook missing: {e}") from e
    return local.complete(system, user, model)


def _pick(model: str) -> Backend:
    if _backend is not None:
        return _backend
    if model.startswith("local") or config.offline():
        return _local
    return _claude


_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)


def extract_json(text: str):
    """Parse the first JSON object or array in a reply (fences allowed)."""
    m = _FENCE.search(text)
    if m:
        text = m.group(1)
    starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
    if not starts:
        raise ValueError("no JSON found in reply")
    return json.JSONDecoder().raw_decode(text[min(starts):])[0]


def complete_json(system: str, user: str, schema: type[T], model: str | None = None) -> tuple[T, Usage]:
    model = model or config.MAIN_MODEL
    cap = float(os.environ.get("SPECLOCK_USD_CAP", "0") or 0)
    if cap and run_totals()["usd"] >= cap:
        raise LLMError(f"spend cap reached: {run_totals()['usd']:.2f} >= {cap:.2f} USD (SPECLOCK_USD_CAP)")
    call = _pick(model)
    usage = Usage(model=model)
    sys_prompt = (
        system
        + "\n\nReply with one JSON value only, no prose, matching this JSON schema:\n"
        + json.dumps(schema.model_json_schema())
    )
    msg = user
    local = call is _local  # local weights cost nothing, whatever model name the caller passed
    for attempt in range(config.MAX_RETRIES + 1):
        t0 = time.monotonic()
        text, tin, tout = call(sys_prompt, msg, model)
        usage.seconds += time.monotonic() - t0
        usage.input_tokens += tin
        usage.output_tokens += tout
        usage.usd += 0.0 if local else config.price(model, tin, tout)
        usage.attempts += 1
        if os.environ.get("SPECLOCK_USAGE_LOG"):  # durable per-call spend record (survives crashes)
            with _lock, open(os.environ["SPECLOCK_USAGE_LOG"], "a") as f:
                f.write(json.dumps({"t": time.time(), "model": model, "in": tin, "out": tout,
                                    "usd": 0.0 if local else config.price(model, tin, tout)}) + "\n")
        try:
            obj = schema.model_validate(extract_json(text))
            RUN_LOG.append(usage.to_dict())
            return obj, usage
        except (ValueError, ValidationError) as e:
            err = str(e)[:1500]
            usage.errors.append(err)
            msg = (
                user
                + "\n\nYour previous reply was rejected:\n"
                + err
                + "\nReply again with valid JSON only."
            )
    RUN_LOG.append(usage.to_dict())
    raise LLMError(f"no valid JSON after {usage.attempts} attempts: {usage.errors[-1][:300]}")


def complete_text(system: str, user: str, model: str | None = None, temperature: float | None = None,
                  max_tokens: int = 1024, effort: str | None = None) -> tuple[str, Usage]:
    """One plain-text call (no JSON schema, no retry), e.g. a one-word label. temperature only if the model takes it;
    effort overrides SPECLOCK_EFFORT for this call."""
    model = model or config.MAIN_MODEL
    cap = float(os.environ.get("SPECLOCK_USD_CAP", "0") or 0)
    if cap and run_totals()["usd"] >= cap:
        raise LLMError(f"spend cap reached: {run_totals()['usd']:.2f} >= {cap:.2f} USD (SPECLOCK_USD_CAP)")
    call = _pick(model)
    usage = Usage(model=model)
    t0 = time.monotonic()
    if call is _claude:
        text, tin, tout = _claude(system, user, model, temperature=temperature, max_tokens=max_tokens, effort=effort)
    else:
        text, tin, tout = call(system, user, model)
    local = call is _local
    usage.seconds += time.monotonic() - t0
    usage.input_tokens, usage.output_tokens, usage.attempts = tin, tout, 1
    usage.usd = 0.0 if local else config.price(model, tin, tout)
    if os.environ.get("SPECLOCK_USAGE_LOG"):
        with _lock, open(os.environ["SPECLOCK_USAGE_LOG"], "a") as f:
            f.write(json.dumps({"t": time.time(), "model": model, "in": tin, "out": tout, "usd": usage.usd}) + "\n")
    RUN_LOG.append(usage.to_dict())
    return text, usage


def run_totals() -> dict:
    tot = {"calls": len(RUN_LOG), "input_tokens": 0, "output_tokens": 0, "usd": 0.0, "seconds": 0.0}
    for r in RUN_LOG:
        for k in ("input_tokens", "output_tokens", "usd", "seconds"):
            tot[k] += r[k]
    return tot


def complete_vision(system: str, user: str, images: list[bytes], model: str | None = None,
                    max_tokens: int = 4096) -> tuple[str, Usage]:
    """One plain-text call with PNG images (scan re-read). Same cap, usage and log as complete_text;
    a mocked backend gets (system, user, model) and never sees the pixels."""
    import base64
    model = model or config.MAIN_MODEL
    cap = float(os.environ.get("SPECLOCK_USD_CAP", "0") or 0)
    if cap and run_totals()["usd"] >= cap:
        raise LLMError(f"spend cap reached: {run_totals()['usd']:.2f} >= {cap:.2f} USD (SPECLOCK_USD_CAP)")
    call = _pick(model)
    usage = Usage(model=model)
    t0 = time.monotonic()
    if call is _claude:
        import anthropic
        global _client
        with _lock:
            if _client is None:
                headers = {"anthropic-workspace-id": config.WORKSPACE_ID} if config.WORKSPACE_ID else None
                _client = anthropic.Anthropic(default_headers=headers, max_retries=4)
        content = [{"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                                 "data": base64.b64encode(b).decode()}} for b in images]
        content.append({"type": "text", "text": user})
        for attempt in range(4):
            try:
                with _client.messages.stream(model=model, max_tokens=max_tokens, system=system,
                                             messages=[{"role": "user", "content": content}]) as stream:
                    resp = stream.get_final_message()
                break
            except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
                status = getattr(e, "status_code", None)
                if attempt == 3 or (status is not None and 400 <= status < 500 and status != 429):
                    raise
                time.sleep(2 ** attempt * 3)
        if resp.stop_reason == "refusal":
            raise LLMError("model refused")
        text = "".join(b.text for b in resp.content if b.type == "text")
        tin, tout = resp.usage.input_tokens, resp.usage.output_tokens
    else:
        text, tin, tout = call(system, user, model)
    local = call is _local
    usage.seconds += time.monotonic() - t0
    usage.input_tokens, usage.output_tokens, usage.attempts = tin, tout, 1
    usage.usd = 0.0 if local else config.price(model, tin, tout)
    if os.environ.get("SPECLOCK_USAGE_LOG"):
        with _lock, open(os.environ["SPECLOCK_USAGE_LOG"], "a") as f:
            f.write(json.dumps({"t": time.time(), "model": model, "in": tin, "out": tout, "usd": usage.usd}) + "\n")
    RUN_LOG.append(usage.to_dict())
    return text, usage
