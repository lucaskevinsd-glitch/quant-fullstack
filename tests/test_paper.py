from quant_fullstack.execution.paper import PaperBroker, RiskLimits


def test_paper_buy_sell_and_risk():
    b = PaperBroker(cash=10_000, limits=RiskLimits(max_position_pct=0.5, max_daily_loss_pct=0.5))
    r = b.order("AAPL", "buy", 10, 100, marks={"AAPL": 100})
    assert r["ok"] is True
    assert b.positions["AAPL"] == 10
    r2 = b.order("AAPL", "sell", 10, 110, marks={"AAPL": 110})
    assert r2["ok"] is True
    assert "AAPL" not in b.positions


def test_paper_blocks_oversize():
    b = PaperBroker(cash=10_000, limits=RiskLimits(max_position_pct=0.1))
    r = b.order("AAPL", "buy", 50, 100, marks={"AAPL": 100})
    assert r["ok"] is False
