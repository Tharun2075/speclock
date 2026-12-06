"""Scripted model backend for tests: no network, no key."""
from __future__ import annotations

import json
from typing import Callable


class ScriptedLLM:
    """Backend for llm.set_backend. `reply(system, user)` returns a JSON-able object."""

    def __init__(self, reply: Callable[[str, str], object]):
        self.reply = reply
        self.calls: list[tuple[str, str]] = []

    def __call__(self, system: str, user: str, model: str):
        self.calls.append((system, user))
        out = self.reply(system, user)
        text = out if isinstance(out, str) else json.dumps(out)
        return text, len(system + user) // 4, len(text) // 4
