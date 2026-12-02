import pytest

from app.sql_guard import UnsafeSQL, check


def test_select_is_wrapped_with_limit():
    out = check("SELECT city, count(*) FROM shop.customers GROUP BY city", 200)
    assert out.endswith("LIMIT 200")


def test_cte_allowed():
    check("WITH t AS (SELECT * FROM shop.orders) SELECT count(*) FROM t", 10)


@pytest.mark.parametrize("sql", [
    "DELETE FROM shop.orders",
    "DROP TABLE shop.orders",
    "SELECT 1; DELETE FROM shop.orders",
    "SELECT * FROM app.request_log",
    "SELECT * FROM pg_catalog.pg_roles",
    "UPDATE shop.products SET price = 0",
])
def test_rejected(sql):
    with pytest.raises(UnsafeSQL):
        check(sql, 10)
