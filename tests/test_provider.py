import pytest

from app import llm
from app.llm import HybridWriter, Refused


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    llm.get_writer.cache_clear()
    yield
    llm.get_writer.cache_clear()


def test_no_key_means_examples_only():
    assert llm.provider_name() == "fixture" and llm.mode() == "examples"


def test_key_alone_switches_to_live(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    assert llm.provider_name() == "anthropic" and llm.mode() == "live"


def test_explicit_provider_wins(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("LLM_PROVIDER", "fixture")
    assert llm.mode() == "examples"


def test_hybrid_answers_examples_without_calling_the_model():
    class Boom:
        def write(self, q):
            raise AssertionError("model must not be called for an example")

    plan = HybridWriter(Boom()).write("Berapa total pendapatan Oktober 2026?")
    assert plan.layout == "single"


def test_hybrid_sends_other_questions_to_the_model():
    class Model:
        def write(self, q):
            return "from model"

    assert HybridWriter(Model()).write("Siapa pelanggan paling loyal?") == "from model"
