"""Second line of defence after the read-only DB role: only one SELECT, only the shop schema."""
import sqlglot
from sqlglot import exp

ALLOWED_TABLES = {
    "customers", "products", "orders", "order_items",
    "regions", "payments", "shipments", "promotions", "order_promotions", "reviews",
}


class UnsafeSQL(ValueError):
    pass


def check(sql: str, max_rows: int) -> str:
    try:
        statements = sqlglot.parse(sql, read="postgres")
    except sqlglot.errors.ParseError as e:
        raise UnsafeSQL(f"SQL tidak valid: {e}") from e
    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        raise UnsafeSQL("Hanya satu query yang diizinkan")
    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.Union, exp.With)) and not tree.find(exp.Select):
        raise UnsafeSQL("Hanya SELECT yang diizinkan")
    for bad in (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter, exp.Command):
        if tree.find(bad):
            raise UnsafeSQL("Hanya SELECT yang diizinkan")
    ctes = {c.alias_or_name for c in tree.find_all(exp.CTE)}
    for t in tree.find_all(exp.Table):
        if t.name in ctes:
            continue
        if t.db not in ("", "shop") or t.name not in ALLOWED_TABLES:
            raise UnsafeSQL(f"Tabel tidak diizinkan: {t.sql()}")
    # Cap rows regardless of what the model wrote.
    return f"SELECT * FROM ({tree.sql(dialect='postgres')}) AS q LIMIT {max_rows}"
