from decimal import Decimal
from agtrade.utils.indicators import compute_sma, compute_rsi, compute_ema


def test_compute_sma():
    values = [Decimal(str(x)) for x in [10, 20, 30, 40, 50]]
    sma = compute_sma(values, 3)
    assert len(sma) == 3
    assert sma[0] == Decimal("20")
    assert sma[1] == Decimal("30")
    assert sma[2] == Decimal("40")


def test_compute_sma_insufficient_data():
    values = [Decimal(str(x)) for x in [10, 20]]
    sma = compute_sma(values, 3)
    assert sma == []


def test_compute_ema():
    values = [Decimal(str(x)) for x in [10, 20, 30, 40, 50]]
    ema = compute_ema(values, 3)
    assert len(ema) == 3


def test_compute_rsi():
    values = [Decimal(str(x)) for x in range(20, 0, -1)]
    rsi = compute_rsi(values, 14)
    assert rsi is not None
    assert 0 <= rsi <= 100


def test_compute_rsi_insufficient():
    values = [Decimal("10"), Decimal("20")]
    rsi = compute_rsi(values, 14)
    assert rsi is None
