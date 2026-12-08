"""OHLCV parsing, window slicing, and data-quality accounting.

Grounding rules: candles come only from the CoinGecko onchain OHLCV
response. Gaps are counted and reported, never interpolated. If a pool
does not have enough candles for the requested strategy, the caller
refuses to run rather than fabricating history.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

TIMEFRAME_SECONDS = {"minute": 60, "hour": 3600, "day": 86400}
CANDLES_PER_YEAR = {"minute": 60 * 24 * 365.25, "hour": 24 * 365.25, "day": 365.25}


@dataclass
class Candle:
    ts: int  # unix seconds, candle open time
    open: float
    high: float
    low: float
    close: float
    volume: float

    @property
    def when(self) -> str:
        return datetime.fromtimestamp(self.ts, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


@dataclass
class Series:
    candles: list[Candle]
    timeframe: str
    gaps: int  # number of missing candle slots inside the window
    requested_days: int

    @property
    def closes(self) -> list[float]:
        return [c.close for c in self.candles]

    @property
    def span_days(self) -> float:
        if len(self.candles) < 2:
            return 0.0
        return (self.candles[-1].ts - self.candles[0].ts) / 86400.0

    @property
    def first_when(self) -> str:
        return self.candles[0].when if self.candles else "n/a"

    @property
    def last_when(self) -> str:
        return self.candles[-1].when if self.candles else "n/a"


class InsufficientData(RuntimeError):
    pass


def parse_ohlcv(payload: object, timeframe: str, days: int) -> Series:
    """Turn a raw OHLCV payload into an ascending, deduped Series.

    The API returns rows newest-first as [ts, open, high, low, close, volume].
    Only candles inside the trailing `days` window (ending at the newest
    candle) are kept. Missing slots inside the window are counted as gaps.
    """
    rows = []
    if isinstance(payload, dict):
        attrs = (payload.get("data") or {}).get("attributes") or {}
        rows = attrs.get("ohlcv_list") or []
    by_ts: dict[int, Candle] = {}
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 6:
            continue
        ts, o, h, l, c, v = row[:6]
        try:
            candle = Candle(int(ts), float(o), float(h), float(l), float(c), float(v))
        except (TypeError, ValueError):
            continue
        if candle.close <= 0:
            continue
        by_ts[candle.ts] = candle
    candles = [by_ts[t] for t in sorted(by_ts)]
    if not candles:
        raise InsufficientData("OHLCV response contained no usable candles.")
    step = TIMEFRAME_SECONDS[timeframe]
    cutoff = candles[-1].ts - days * 86400
    window = [c for c in candles if c.ts >= cutoff]
    gaps = 0
    for prev, cur in zip(window, window[1:]):
        missing = round((cur.ts - prev.ts) / step) - 1
        if missing > 0:
            gaps += missing
    return Series(candles=window, timeframe=timeframe, gaps=gaps, requested_days=days)


def pick_timeframe(days: int, requested: str | None) -> tuple[str, int, str]:
    """Choose timeframe + candle limit for a window.

    The OHLCV endpoint caps `limit` at 1000, so hourly candles cover at
    most ~41.6 days. Longer windows fall back to daily candles.
    Returns (timeframe, limit, note).
    """
    if requested:
        per_day = {"minute": 1440, "hour": 24, "day": 1}[requested]
        return requested, min(1000, days * per_day + 1), ""
    if days <= 41:
        return "hour", min(1000, days * 24 + 1), ""
    return "day", min(1000, days + 1), (
        f"Window of {days} days exceeds the 1000-candle hourly cap (~41.6 days); "
        "daily candles used instead."
    )


def require_candles(series: Series, minimum: int, context: str) -> None:
    if len(series.candles) < minimum:
        raise InsufficientData(
            f"Only {len(series.candles)} {series.timeframe} candles available "
            f"({series.first_when} → {series.last_when}); {context} needs at least "
            f"{minimum}. Refusing to backtest on fabricated history — try a "
            "shorter --days window, a longer-lived pool, or smaller strategy periods."
        )
