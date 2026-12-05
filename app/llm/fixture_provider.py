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
    "metode pembayaran apa yang paling tumbuh setahun terakhir?": Plan(
        "SELECT p.method AS metode, COUNT(*) FILTER (WHERE o.order_date >= '2026-06-01') AS enam_bulan_terakhir, "
        "COUNT(*) FILTER (WHERE o.order_date >= '2025-12-01' AND o.order_date < '2026-06-01') AS enam_bulan_sebelumnya, "
        "COUNT(*) FILTER (WHERE o.order_date >= '2026-06-01') - COUNT(*) FILTER (WHERE o.order_date >= '2025-12-01' AND o.order_date < '2026-06-01') AS pertumbuhan "
        "FROM shop.payments p JOIN shop.orders o USING (order_id) WHERE o.order_date >= '2025-12-01' "
        "GROUP BY p.method ORDER BY pertumbuhan DESC",
        "Membandingkan jumlah transaksi enam bulan terakhir dengan enam bulan sebelumnya", "table",
        [{"text": "metode pembayaran", "sql": "GROUP BY p.method"},
         {"text": "paling tumbuh", "sql": "COUNT(*) FILTER (...) - COUNT(*) FILTER (...)"},
         {"text": "setahun terakhir", "sql": "order_date >= '2025-12-01'"}]),
    "berapa lama rata-rata pengiriman per pulau?": Plan(
        "SELECT r.island AS pulau, ROUND(AVG(s.delivered_on - s.shipped_on), 1) AS rata_rata_hari "
        "FROM shop.shipments s JOIN shop.orders o USING (order_id) JOIN shop.customers c USING (customer_id) "
        "JOIN shop.regions r USING (city) WHERE s.delivered_on IS NOT NULL GROUP BY r.island ORDER BY 2 DESC",
        "Hanya pesanan yang sudah sampai", "ranking",
        [{"text": "rata-rata pengiriman", "sql": "AVG(delivered_on - shipped_on)"},
         {"text": "per pulau", "sql": "JOIN shop.regions ... GROUP BY island"}]),
    "apakah harbolnas 12.12 menaikkan pesanan harian?": Plan(
        "SELECT to_char(order_date, 'MM-DD') AS tanggal, COUNT(*) AS pesanan FROM shop.orders "
        "WHERE order_date BETWEEN '2025-12-01' AND '2025-12-20' GROUP BY order_date ORDER BY order_date",
        "Pesanan per hari, 1 sampai 20 Desember 2025; promo berjalan 10 sampai 12 Desember", "trend",
        [{"text": "Harbolnas 12.12", "sql": "order_date BETWEEN '2025-12-01' AND '2025-12-20'"},
         {"text": "pesanan harian", "sql": "COUNT(*) GROUP BY order_date"}]),
}


class FixtureWriter:
    def write(self, question: str) -> Plan:
        plan = PLANS.get(question.strip().lower())
        if plan is None:
            raise Refused("Mode contoh hanya mengenal pertanyaan contoh")
        return plan
