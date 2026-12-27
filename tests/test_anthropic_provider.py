from types import SimpleNamespace as NS

import pytest

from app.llm.anthropic_provider import AnthropicWriter
from app.llm.base import ProviderUnavailable


def reply(text):
    r = NS(stop_reason="end_turn", content=[NS(type="text", text=text)], usage=NS(input_tokens=1, output_tokens=1))
    return NS(messages=NS(create=lambda **kw: r))


@pytest.mark.parametrize("text", ["Maaf, ini jawabannya", "[]", "{}"])
def test_unreadable_reply_is_a_clean_error(monkeypatch, text):
    monkeypatch.setenv("AI_API_KEY", "sk-test")
    model = AnthropicWriter()
    model.client = reply(text)
    with pytest.raises(ProviderUnavailable):
        model.write("x")


def test_fenced_json_is_read(monkeypatch):
    monkeypatch.setenv("AI_API_KEY", "sk-test")
    model = AnthropicWriter()
    model.client = reply('```json\n{"sql": null, "note": "n", "layout": "table", "phrases": []}\n```')
    assert model.write("x").note == "n"
