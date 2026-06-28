from decimal import Decimal
from typing import Optional


def compute_sma(values: list[Decimal], period: int) -> list[Decimal]:
    if len(values) < period:
        return []
    result = []
    for i in range(period - 1, len(values)):
        sma = sum(values[i - period + 1 : i + 1]) / Decimal(str(period))
        result.append(sma)
    return result


def compute_ema(values: list[Decimal], period: int) -> list[Decimal]:
    if len(values) < period:
        return []
    multiplier = Decimal("2") / Decimal(str(period + 1))
    ema = [sum(values[:period]) / Decimal(str(period))]
    for price in values[period:]:
        ema.append((price - ema[-1]) * multiplier + ema[-1])
    return ema


def compute_rsi(values: list[Decimal], period: int = 14) -> Optional[float]:
    if len(values) < period + 1:
        return None
    gains = []
    losses = []
    for i in range(1, period + 1):
        change = values[i] - values[i - 1]
        if change >= 0:
            gains.append(float(change))
            losses.append(0.0)
        else:
            gains.append(0.0)
            losses.append(abs(float(change)))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    for i in range(period + 1, len(values)):
        change = values[i] - values[i - 1]
        gain = float(change) if change >= 0 else 0.0
        loss = abs(float(change)) if change < 0 else 0.0
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return rsi


def compute_bollinger_bands(
    values: list[Decimal], period: int = 20, num_std: float = 2.0
) -> Optional[dict]:
    if len(values) < period:
        return None
    sma = compute_sma(values, period)
    if not sma:
        return None
    middle = sma[-1]
    recent = [float(v) for v in values[-period:]]
    mean = float(middle)
    variance = sum((x - mean) ** 2 for x in recent) / period
    std = variance ** 0.5
    return {
        "middle": float(middle),
        "upper": float(middle + Decimal(str(num_std * std))),
        "lower": float(middle - Decimal(str(num_std * std))),
    }
