import json
import os

import anthropic

from .base import PLAN_SCHEMA, SYSTEM_PROMPT, Plan, ProviderUnavailable, Refused


# NaraRouter ignores output_config.format, so the schema is also written in the prompt.
SYSTEM = f"{SYSTEM_PROMPT}\n\nReply with one JSON object only, no other text, matching this JSON schema:\n{json.dumps(PLAN_SCHEMA)}"


class AnthropicWriter:
    def __init__(self) -> None:
        # Reads AI_API_KEY from the environment (Vercel env vars, shell, or .env via compose).
        self.client = anthropic.Anthropic(api_key=os.getenv("AI_API_KEY"),
                                          base_url=os.getenv("AI_BASE_URL") or "https://router.bynara.id")
        self.model = os.getenv("AI_MODEL") or "claude-haiku-5.5"
        self.effort = os.getenv("AI_EFFORT") or "low"

    def write(self, question: str) -> Plan:
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4000,
                system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
                output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": PLAN_SCHEMA}},
                messages=[{"role": "user", "content": question}],
            )
        except anthropic.RateLimitError as e:
            raise ProviderUnavailable("Layanan model sedang sibuk, coba lagi sebentar lagi") from e
        except anthropic.APIError as e:
            raise ProviderUnavailable("Layanan model sedang bermasalah") from e
        if response.stop_reason == "refusal":
            raise Refused("Pertanyaan ini tidak bisa diproses")
        try:
            text = next(b.text for b in response.content if b.type == "text")
            data = json.loads(text[text.index("{"):text.rindex("}") + 1])  # some models add a ```json fence
            return Plan(data["sql"], data["note"], data["layout"], 
                        [{"text": p["text"], "sql": p["sql"]} for p in data["phrases"][:4]],
                        response.usage.input_tokens, response.usage.output_tokens)
        except (StopIteration, ValueError, KeyError, TypeError) as e:  # cut off, or a gateway that ignores the schema
            raise ProviderUnavailable("Jawaban model tidak terbaca, coba lagi") from e
