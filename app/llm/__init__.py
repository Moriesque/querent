"""Pick the provider with LLM_PROVIDER. To add one: write a class with `write(question) -> Plan`
in its own module and register it below. Nothing else in the app changes."""
import os
from functools import cache

from .base import Plan, ProviderUnavailable, Refused, SQLWriter


@cache
def get_writer() -> SQLWriter:
    name = os.getenv("LLM_PROVIDER", "anthropic")
    if name == "anthropic":
        from .anthropic_provider import AnthropicWriter
        return AnthropicWriter()
    if name == "fixture":
        from .fixture_provider import FixtureWriter
        return FixtureWriter()
    raise ProviderUnavailable(f"LLM_PROVIDER tidak dikenal: {name}")


__all__ = ["Plan", "ProviderUnavailable", "Refused", "SQLWriter", "get_writer"]
