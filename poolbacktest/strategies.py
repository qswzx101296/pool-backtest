"""Trading strategies as causal target-position signals.

Each strategy maps a candle series to a list of target positions
(1 = long the pool's base token, 0 = flat) aligned with the candles.
The signal at index i uses only data up to and including candle i; the
engine executes it at the open of candle i+1, so there is no look-ahead.
Long-only spot: no leverage, no shorting.
"""

from __future__ import annotations

from .data import Candle


def sma(values: list[float], period: int) -> list[float | None]:
    """Simple moving average; None until `period` values are available."""
    out: list[float | None] = []
    running = 0.0
    for i, v in enumerate(values):
        running += v
        if i >= period:
            running -= values[i - period]
        out.append(running / period if i >= period - 1 else None)
    return out


def ma_cross(candles: list[Candle], fast: int = 12, slow: int = 48) -> list[int]:
    """Long while the fast SMA of closes is above the slow SMA."""
    if fast >= slow:
        raise ValueError(f"fast period ({fast}) must be < slow period ({slow})")
    closes = [c.close for c in candles]
    f = sma(closes, fast)
    s = sma(closes, slow)
    return [1 if (f[i] is not None and s[i] is not None and f[i] > s[i]) else 0
            for i in range(len(candles))]


def breakout(candles: list[Candle], lookback: int = 48, trail_pct: float = 10.0) -> list[int]:
    """Donchian-style breakout with a trailing stop.

    Enter when the close exceeds the highest high of the previous
    `lookback` candles (current candle excluded). While long, track the
    highest close since entry; exit when the close falls `trail_pct`
    percent below that peak.
    """
    if lookback < 2:
        raise ValueError("lookback must be >= 2")
    if not (0 < trail_pct < 100):
        raise ValueError("trail_pct must be between 0 and 100")
    targets: list[int] = []
    in_pos = False
    peak_close = 0.0
    for i, c in enumerate(candles):
        if not in_pos:
            if i >= lookback:
                prior_high = max(x.high for x in candles[i - lookback:i])
                if c.close > prior_high:
                    in_pos = True
                    peak_close = c.close
        else:
            peak_close = max(peak_close, c.close)
            if c.close < peak_close * (1 - trail_pct / 100.0):
                in_pos = False
                peak_close = 0.0
        targets.append(1 if in_pos else 0)
    return targets


STRATEGIES = {
    "ma-cross": {
        "fn": ma_cross,
        "label": "MA crossover",
        "min_candles": lambda kw: kw.get("slow", 48) + 10,
        "describe": lambda kw: (
            f"Long while SMA({kw.get('fast', 12)}) > SMA({kw.get('slow', 48)}) on closes; "
            "signal at candle close, filled at next candle open."
        ),
    },
    "breakout": {
        "fn": breakout,
        "label": "Breakout + trailing stop",
        "min_candles": lambda kw: kw.get("lookback", 48) + 10,
        "describe": lambda kw: (
            f"Enter on close above the prior {kw.get('lookback', 48)}-candle high; "
            f"exit on a {kw.get('trail_pct', 10.0):g}% trailing stop from the peak close."
        ),
    },
}
