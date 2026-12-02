import json
import os

import anthropic

from .base import PLAN_SCHEMA, SYSTEM_PROMPT, Plan, ProviderUnavailable, Refused


class AnthropicWriter:
    def __init__(self) -> None:
        # Reads ANTHROPIC_API_KEY from the environment (Vercel env vars, shell, or .env via compose).
        self.client = anthropic.Anthropic()
        self.model = os.getenv("LLM_MODEL", "claude-opus-5-5")
        self.effort = os.getenv("LLM_EFFORT", "low")

    def write(self, question: str) -> Plan:
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=4000,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
                output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": PLAN_SCHEMA}},
                messages=[{"role": "user", "content": question}],
            )
        except anthropic.RateLimitError as e:
            raise ProviderUnavailable("Layanan model sedang sibuk, coba lagi sebentar lagi") from e
        except anthropic.APIError as e:
            raise ProviderUnavailable("Layanan model sedang bermasalah") from e
        if response.stop_reason == "refusal":
            raise Refused("Pertanyaan ini tidak bisa diproses")
        text = next(b.text for b in response.content if b.type == "text")
        data = json.loads(text)
        return Plan(data["sql"], data["note"], data["layout"], data["phrases"][:4],
                    response.usage.input_tokens, response.usage.output_tokens)
