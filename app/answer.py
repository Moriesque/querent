"""Turns query rows into what the page shows. Every number here comes from the database,
never from model text. If the rows do not fit the layout the model chose, fall back to a table."""
from numbers import Number


def _num(v) -> bool:
    return isinstance(v, Number) and not isinstance(v, bool)


def _fmt(v) -> str:
    if _num(v):
        return f"{v:,.0f}".replace(",", ".") if float(v).is_integer() else f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return str(v)


def shape(layout: str, columns: list[str], rows: list[list]) -> dict:
    base = {"layout": "table", "columns": columns, "rows": rows, "headline": None, "sub": None}
    if not rows:
        return base | {"headline": "Tidak ada baris yang cocok"}

    two_cols = len(columns) >= 2 and all(_num(r[1]) for r in rows)

    if layout == "single" and len(rows) == 1 and any(_num(v) for v in rows[0]):
        facts = [{"label": c, "value": _fmt(v)} for c, v in zip(columns, rows[0])]
        return base | {"layout": "single", "headline": facts[0]["value"],
                       "sub": columns[0], "facts": facts}

    if layout == "ranking" and two_cols and len(rows) >= 2:
        top = rows[0][1] or 1
        items = [{"label": str(r[0]), "value": r[1], "display": _fmt(r[1]),
                  "pct": round(r[1] / top * 100, 1) if top else 0} for r in rows]
        return base | {"layout": "ranking", "headline": items[0]["label"],
                       "sub": f"{columns[1]}: {items[0]['display']}", "items": items}

    if layout == "trend" and two_cols and len(rows) >= 3:
        peak = max(rows, key=lambda r: r[1])
        hi = peak[1] or 1
        points = [{"label": str(r[0]), "value": r[1], "display": _fmt(r[1]),
                   "pct": round(r[1] / hi * 100, 1)} for r in rows]
        lo = min(r[1] for r in rows)
        return base | {"layout": "trend", "headline": f"Puncak {peak[0]}: {_fmt(peak[1])}",
                       "sub": f"rentang {_fmt(lo)} sampai {_fmt(peak[1])}", "points": points}

    return base | {"headline": f"{len(rows)} baris"}
