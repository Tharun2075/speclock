"""T10: the local backend costs nothing and gets one retry on bad JSON, whatever model name the caller passes."""
import pytest
from pydantic import BaseModel

from speclock import llm
from speclock.models import local


class Out(BaseModel):
    x: int


@pytest.fixture(autouse=True)
def _reset():
    yield
    llm.set_backend(None)


def test_local_cost_zero_and_one_retry(monkeypatch):
    monkeypatch.setenv("SPECLOCK_OFFLINE", "1")
    replies = iter(["not json at all", '{"x": 3}'])
    monkeypatch.setattr(local, "complete", lambda s, u, m="": (next(replies), 10, 5))
    obj, usage = llm.complete_json("sys", "user", Out, model="claude-sonnet-5-5")
    assert obj.x == 3
    assert usage.usd == 0.0 and usage.attempts == 2
    assert usage.input_tokens == 20 and usage.output_tokens == 10
