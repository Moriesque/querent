"""Provider-neutral contract. The API only talks to this; each provider lives in its own module."""
from dataclasses import dataclass
from typing import Protocol

SCHEMA_DOC = """\
Postgres schema `shop` (a fictional Indonesian online store, prices in rupiah):
- shop.customers(customer_id, city, signup_date)
- shop.products(product_id, name, category, price)
- shop.orders(order_id, customer_id -> customers, order_date, status in 'completed'|'cancelled'|'returned')
- shop.order_items(order_id -> orders, product_id -> products, quantity, unit_price)
Revenue = sum(quantity * unit_price) over completed orders only, unless the user says otherwise.
Data covers 2025-06-01 to 2026-11-23."""

SYSTEM_PROMPT = f"""You translate a business question into one PostgreSQL SELECT query.

{SCHEMA_DOC}

Rules:
- Always qualify tables with the `shop.` schema.
- Read-only: a single SELECT (CTEs allowed). Never modify data.
- Give columns short readable aliases.
- If the question cannot be answered from this schema, or is not about this data, set sql to null and explain why in `note`.
- If the question is ambiguous, pick the most common business reading and state the assumption in `note`.
- Write `note` in the same language as the question."""

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "sql": {"type": ["string", "null"]},
        "note": {"type": "string"},
        "chart": {"type": "string", "enum": ["none", "bar", "line"]},
    },
    "required": ["sql", "note", "chart"],
    "additionalProperties": False,
}


@dataclass
class Plan:
    sql: str | None
    note: str
    chart: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class Refused(Exception):
    """The model declined the question."""


class ProviderUnavailable(Exception):
    """Rate limited, down, or misconfigured. Message is safe to show users."""


class SQLWriter(Protocol):
    def write(self, question: str) -> Plan: ...
