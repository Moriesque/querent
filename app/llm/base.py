"""Provider-neutral contract. The API only talks to this; each provider lives in its own module."""
from dataclasses import dataclass
from typing import Protocol

SCHEMA_DOC = """\
Postgres schema `shop` (a fictional Indonesian online store, prices in rupiah):
- shop.customers(customer_id, city, signup_date)
- shop.products(product_id, name, category, price)
- shop.orders(order_id, customer_id -> customers, order_date, status in 'completed'|'cancelled'|'returned')
- shop.order_items(order_id -> orders, product_id -> products, quantity, unit_price)
- shop.regions(city -> customers.city, province, island in 'Jawa'|'Sumatera'|'Sulawesi'|'Bali')
- shop.payments(order_id -> orders, method in 'QRIS'|'Virtual Account'|'E-Wallet'|'Kartu Kredit'|'COD', paid_at; null when cancelled)
- shop.shipments(order_id -> orders, courier in 'JNE'|'J&T'|'SiCepat'|'AnterAja', shipped_on, delivered_on; delivery days = delivered_on - shipped_on)
- shop.promotions(promo_id, code, name, discount_pct, starts_on, ends_on), e.g. 'Harbolnas 12.12', 'Ramadan Hemat'
- shop.order_promotions(order_id -> orders, promo_id -> promotions)
- shop.reviews(order_id, product_id -> products, rating 1 to 5)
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
- Write `note` in the same language as the question.
- Choose `layout` for the result shape:
  ranking = one label column then one numeric column, sorted descending (top N comparisons);
  trend = one time column (month or day, ascending) then one numeric column;
  single = exactly one row of one or more numeric totals;
  table = anything else (lists of records).
- In `phrases`, map each key phrase of the question (its exact words) to the SQL fragment it produced.
  2 to 4 phrases, in the order they appear in the question."""

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "sql": {"type": ["string", "null"]},
        "note": {"type": "string"},
        "layout": {"type": "string", "enum": ["ranking", "trend", "single", "table"]},
        "phrases": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"text": {"type": "string"}, "sql": {"type": "string"}},
                "required": ["text", "sql"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["sql", "note", "layout", "phrases"],
    "additionalProperties": False,
}


@dataclass
class Plan:
    sql: str | None
    note: str
    layout: str
    phrases: list[dict]
    input_tokens: int | None = None
    output_tokens: int | None = None


class Refused(Exception):
    """The model declined the question."""


class ProviderUnavailable(Exception):
    """Rate limited, down, or misconfigured. Message is safe to show users."""


class SQLWriter(Protocol):
    def write(self, question: str) -> Plan: ...
