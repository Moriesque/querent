"""Pick the provider. LLM_PROVIDER wins when set; otherwise the API key decides:
with ANTHROPIC_API_KEY the model answers, without it only the example questions work.
To add a provider: one class with `write(question) -> Plan` in its own module, registered below."""
import os
from functools import cache

from .base import Plan, ProviderUnavailable, Refused, SQLWriter


def provider_name() -> str:
    return os.getenv("LLM_PROVIDER") or ("anthropic" if os.getenv("ANTHROPIC_API_KEY") else "fixture")


class HybridWriter:
    """Example questions are answered from saved plans (fast and free); everything else goes to the model."""

    def __init__(self, model: SQLWriter) -> None:
        from .fixture_provider import FixtureWriter
        self.examples = FixtureWriter()
        self.model = model

    def write(self, question: str) -> Plan:
        try:
            return self.examples.write(question)
        except Refused:
            return self.model.write(question)


@cache
def get_writer() -> SQLWriter:
    name = provider_name()
    if name == "anthropic":
        from .anthropic_provider import AnthropicWriter
        return HybridWriter(AnthropicWriter())
    if name == "fixture":
        from .fixture_provider import FixtureWriter
        return FixtureWriter()
    raise ProviderUnavailable(f"LLM_PROVIDER tidak dikenal: {name}")


def mode() -> str:
    """'live' when any question can be answered, 'examples' when only the saved ones can."""
    return "examples" if provider_name() == "fixture" else "live"


__all__ = ["Plan", "ProviderUnavailable", "Refused", "SQLWriter", "get_writer", "mode", "provider_name"]
