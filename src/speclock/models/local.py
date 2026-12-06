"""Offline backend: an open-weight model run in-process with MLX (no network).

Default model: Qwen3-30B-A3B 4-bit (Apache-2.0, ~16 GB), already in the Hugging Face cache.
Override with SPECLOCK_LOCAL_MODEL (a local directory or a cached repo id). Weights are never
committed; they are downloaded once by `huggingface-cli download` and then loaded from disk only.
Same signature as the cloud hook: complete(system, user, model) -> (text, in_tokens, out_tokens).
"""
from __future__ import annotations

import os
import sys
import threading
import time

DEFAULT_MODEL = "mlx-community/Qwen3-30B-A3B-4bit"
_lock = threading.Lock()  # one GPU: calls from the worker pool run one at a time
_state: dict = {}


def model_name() -> str:
    return os.environ.get("SPECLOCK_LOCAL_MODEL", DEFAULT_MODEL)


def _load():
    if not _state:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")  # never reach the network for weights
        from mlx_lm import load
        _state["model"], _state["tok"] = load(model_name())
    return _state["model"], _state["tok"]


def complete(system: str, user: str, model: str = "") -> tuple[str, int, int]:
    from mlx_lm import generate
    from mlx_lm.sample_utils import make_sampler

    max_tokens = int(os.environ.get("SPECLOCK_LOCAL_MAX_TOKENS", "8000"))
    with _lock:
        m, tok = _load()
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        try:  # Qwen3 thinking off: JSON only, no reasoning preamble
            prompt = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False, enable_thinking=False)
        except TypeError:
            prompt = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
        text = generate(m, tok, prompt=prompt, max_tokens=max_tokens, sampler=make_sampler(temp=0.0))
        n_in = len(tok.encode(prompt))
        n_out = len(tok.encode(text))
    _state["calls"] = _state.get("calls", 0) + 1
    dump = os.environ.get("SPECLOCK_LOCAL_DUMP")
    if dump:
        os.makedirs(dump, exist_ok=True)
        open(os.path.join(dump, f"call{_state['calls']}.txt"), "w").write(text)
    print(f"[local] call {_state['calls']} in={n_in} out={n_out} t={time.strftime('%H:%M:%S')}", file=sys.stderr, flush=True)
    return text, n_in, n_out
