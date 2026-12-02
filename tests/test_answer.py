from app.answer import shape


def test_ranking_uses_first_row():
    out = shape("ranking", ["kota", "pendapatan"], [["Yogyakarta", 9072000], ["Denpasar", 8763500]])
    assert out["layout"] == "ranking"
    assert out["headline"] == "Yogyakarta"
    assert out["items"][1]["pct"] == 96.6


def test_trend_finds_peak():
    out = shape("trend", ["bulan", "pesanan"], [["2026-07", 469], ["2026-08", 549], ["2026-09", 503]])
    assert out["layout"] == "trend"
    assert "2026-08" in out["headline"]


def test_single_needs_one_row():
    assert shape("single", ["total"], [[61145000]])["headline"] == "61.145.000"
    assert shape("single", ["total"], [[1], [2]])["layout"] == "table"


def test_wrong_layout_falls_back_to_table():
    out = shape("ranking", ["order_id", "kota"], [[1, "Jakarta"], [2, "Medan"]])
    assert out["layout"] == "table"


def test_empty():
    assert shape("ranking", ["a", "b"], [])["headline"] == "Tidak ada baris yang cocok"
