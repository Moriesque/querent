"""AI_API_KEY decides:
with it the model answers, without it only the example questions work.
To add a provider: one class with `write(question) -> Plan` in its own module, registered below."""
import os
from functools import cache

from .base import Plan, ProviderUnavailable, Refused, SQLWriter


def provider_name() -> str:
    return "anthropic" if os.getenv("AI_API_KEY") else "fixture"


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
    if provider_name() == "anthropic":
        from .anthropic_provider import AnthropicWriter
        return HybridWriter(AnthropicWriter())
    from .fixture_provider import FixtureWriter
    return FixtureWriter()


def mode() -> str:
    """'live' when any question can be answered, 'examples' when only the saved ones can."""
    return "examples" if provider_name() == "fixture" else "live"


__all__ = ["Plan", "ProviderUnavailable", "Refused", "SQLWriter", "get_writer", "mode", "provider_name"]
