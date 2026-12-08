"""Performance metrics over an equity curve.

Conventions (stated in every report):
- Total return is over the backtest window.
- "Annualized" figures extrapolate the window return to a year. On
  short windows this is illustrative arithmetic, not a forecast, and is
  labeled as such.
- Sharpe uses per-candle equity returns, risk-free rate 0, annualized
  by sqrt(candles per year) for the series timeframe.
- Buy-and-hold is the base token's price return over the same window,
  gross of costs, so the strategy's net number is never flattered by a
  costless benchmark comparison going the other way.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .data import CANDLES_PER_YEAR, Series
from .engine import BacktestResult


@dataclass
class Metrics:
    net_return_pct: float
    gross_return_pct: float
    annualized_pct: float | None
    max_drawdown_pct: float
    sharpe: float | None
    win_rate_pct: float | None
    closed_trades: int
    fills: int
    buy_hold_pct: float
    cost_drag_usd: float
    cost_drag_pct: float
    fees_usd: float
    slippage_usd: float
    exposure_pct: float
    final_equity: float
    start_equity: float


def max_drawdown_pct(equity: list[float]) -> float:
    peak = -math.inf
    worst = 0.0
    for v in equity:
        peak = max(peak, v)
        if peak > 0:
            worst = max(worst, (peak - v) / peak)
    return worst * 100.0


def drawdown_series(equity: list[float]) -> list[float]:
    out = []
    peak = -math.inf
    for v in equity:
        peak = max(peak, v)
        out.append((v - peak) / peak * 100.0 if peak > 0 else 0.0)
    return out


def sharpe_ratio(equity: list[float], timeframe: str) -> float | None:
    rets = []
    for a, b in zip(equity, equity[1:]):
        if a > 0:
            rets.append(b / a - 1.0)
    if len(rets) < 2:
        return None
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / (len(rets) - 1)
    sd = math.sqrt(var)
    if sd == 0:
        return None
    return mean / sd * math.sqrt(CANDLES_PER_YEAR[timeframe])


def annualized_pct(total_return_frac: float, span_days: float) -> float | None:
    if span_days <= 0 or total_return_frac <= -1:
        return None
    return ((1 + total_return_frac) ** (365.25 / span_days) - 1) * 100.0


def compute(result: BacktestResult, series: Series) -> Metrics:
    start = result.starting_capital
    net_final = result.net.equity[-1]
    gross_final = result.gross.equity[-1]
    net_frac = net_final / start - 1.0
    closes = series.closes
    buy_hold = (closes[-1] / closes[0] - 1.0) * 100.0
    sells = [t for t in result.net.trades if t.side == "sell"]
    wins = [t for t in sells if (t.pnl_usd or 0) > 0]
    return Metrics(
        net_return_pct=net_frac * 100.0,
        gross_return_pct=(gross_final / start - 1.0) * 100.0,
        annualized_pct=annualized_pct(net_frac, series.span_days),
        max_drawdown_pct=max_drawdown_pct(result.net.equity),
        sharpe=sharpe_ratio(result.net.equity, series.timeframe),
        win_rate_pct=(len(wins) / len(sells) * 100.0) if sells else None,
        closed_trades=len(sells),
        fills=len(result.net.trades),
        buy_hold_pct=buy_hold,
        cost_drag_usd=result.cost_drag_usd,
        cost_drag_pct=(result.cost_drag_usd / start * 100.0),
        fees_usd=result.net.fees_paid,
        slippage_usd=result.net.slippage_paid,
        exposure_pct=result.net.exposure * 100.0,
        final_equity=net_final,
        start_equity=start,
    )


def fmt_pct(x: float | None, digits: int = 2) -> str:
    return "n/a" if x is None else f"{x:+.{digits}f}%"


def fmt_num(x: float | None, digits: int = 2) -> str:
    return "n/a" if x is None else f"{x:.{digits}f}"
