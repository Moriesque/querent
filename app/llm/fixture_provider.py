"""Canned plans for local development and UI work without an API key. LLM_PROVIDER=fixture."""
from .base import Plan, Refused

PLANS = {
    "kota mana dengan pendapatan tertinggi di oktober 2026?": Plan(
        "SELECT c.city AS kota, SUM(oi.quantity * oi.unit_price) AS pendapatan FROM shop.orders o "
        "JOIN shop.customers c USING (customer_id) JOIN shop.order_items oi USING (order_id) "
        "WHERE o.status = 'completed' AND o.order_date >= '2026-10-01' AND o.order_date < '2026-11-01' "
        "GROUP BY c.city ORDER BY pendapatan DESC",
        "Hanya pesanan berstatus completed", "ranking",
        [{"text": "pendapatan", "sql": "SUM(quantity * unit_price)"},
         {"text": "Oktober 2026", "sql": "order_date >= '2026-10-01' AND < '2026-11-01'"},
         {"text": "kota", "sql": "GROUP BY city"}]),
    "bagaimana tren jumlah pesanan per bulan setahun terakhir?": Plan(
        "SELECT to_char(date_trunc('month', order_date), 'YYYY-MM') AS bulan, COUNT(*) AS pesanan "
        "FROM shop.orders WHERE order_date >= '2025-12-01' GROUP BY 1 ORDER BY 1",
        "November 2026 baru berisi data sampai tanggal 23", "trend",
        [{"text": "jumlah pesanan", "sql": "COUNT(*)"},
         {"text": "per bulan", "sql": "date_trunc('month', order_date)"},
         {"text": "setahun terakhir", "sql": "order_date >= '2025-12-01'"}]),
    "berapa total pendapatan oktober 2026?": Plan(
        "SELECT SUM(oi.quantity * oi.unit_price) AS pendapatan, COUNT(DISTINCT o.order_id) AS pesanan "
        "FROM shop.orders o JOIN shop.order_items oi USING (order_id) "
        "WHERE o.status = 'completed' AND o.order_date >= '2026-10-01' AND o.order_date < '2026-11-01'",
        "Hanya pesanan berstatus completed", "single",
        [{"text": "total pendapatan", "sql": "SUM(quantity * unit_price)"},
         {"text": "Oktober 2026", "sql": "order_date >= '2026-10-01' AND < '2026-11-01'"}]),
    "produk apa yang paling sering dibatalkan?": Plan(
        "SELECT p.name AS produk, COUNT(*) AS pesanan_batal FROM shop.orders o "
        "JOIN shop.order_items oi USING (order_id) JOIN shop.products p USING (product_id) "
        "WHERE o.status = 'cancelled' GROUP BY p.name ORDER BY 2 DESC LIMIT 6",
        "Dihitung per baris item di pesanan yang dibatalkan", "ranking",
        [{"text": "produk", "sql": "GROUP BY p.name"},
         {"text": "paling sering", "sql": "COUNT(*) ORDER BY 2 DESC"},
         {"text": "dibatalkan", "sql": "status = 'cancelled'"}]),
}


class FixtureWriter:
    def write(self, question: str) -> Plan:
        plan = PLANS.get(question.strip().lower())
        if plan is None:
            raise Refused("Mode fixture hanya mengenal contoh pertanyaan")
        return plan
