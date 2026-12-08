"""Markdown report rendering for backtests and scans.

Every figure in a report traces to a cited CoinGecko response: the
Sources section lists each endpoint and its UTC fetch time.
"""

from __future__ import annotations

from datetime import datetime, timezone

from .client import Sourced
from .data import Series
from .engine import BacktestResult, CostModel
from .metrics import Metrics, fmt_num, fmt_pct

SURVIVORSHIP_CAVEAT = (
    "**Survivorship bias — read before trusting this ranking.** The scan can "
    "only see pools that are still listed and trending *today*. Pools that "
    "rugged, drained, or went quiet during the window are invisible to the "
    "API and therefore missing from this leaderboard, so the average result "
    "here is systematically flattered versus what a trader picking pools at "
    "the start of the window would have experienced. Treat the ranking as a "
    "screen for further research, not as evidence that any strategy 'works'."
)

DISCLAIMER = (
    "Paper-trading research only. PoolBacktest never connects a wallet, "
    "signs, or sends transactions, and nothing here is financial advice. "
    "Past simulated performance does not predict future returns."
)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def pool_fields(pool_payload: object) -> dict:
    """Extract display fields from a pool detail / list payload entry."""
    data = pool_payload.get("data") if isinstance(pool_payload, dict) else None
    entry = data if isinstance(data, dict) else {}
    attrs = entry.get("attributes") or {}
    rels = entry.get("relationships") or {}
    dex = ((rels.get("dex") or {}).get("data") or {}).get("id", "unknown")
    base = ((rels.get("base_token") or {}).get("data") or {}).get("id", "")
    return {
        "name": attrs.get("name") or "unknown pool",
        "address": attrs.get("address") or "",
        "dex": dex,
        "reserve_usd": float(attrs.get("reserve_in_usd") or 0),
        "base_token": base.replace("solana_", ""),
        "created_at": attrs.get("pool_created_at") or "n/a",
    }


def backtest_report(pool: dict, strategy_label: str, strategy_desc: str,
                    series: Series, result: BacktestResult, m: Metrics,
                    costs: CostModel, trade_size: float, sources: list[Sourced],
                    chart_name: str | None, notes: list[str]) -> str:
    lines: list[str] = []
    a = lines.append
    a(f"# PoolBacktest — {pool['name']} ({strategy_label})")
    a("")
    a(f"Generated {_now()} · paper trading only, no real orders")
    a("")
    verdict = "beat" if m.net_return_pct > m.buy_hold_pct else "trailed"
    a(f"**Verdict:** net {fmt_pct(m.net_return_pct)} over {series.span_days:.1f} days — "
      f"{verdict} buy-and-hold ({fmt_pct(m.buy_hold_pct)}) after "
      f"${m.cost_drag_usd:,.2f} of modeled costs.")
    a("")
    a("## Pool")
    a("")
    a("| Field | Value |")
    a("|---|---|")
    a(f"| Pool | {pool['name']} |")
    a(f"| Address | `{pool['address']}` |")
    a(f"| DEX | {pool['dex']} |")
    a(f"| Reserve (current snapshot) | ${pool['reserve_usd']:,.2f} |")
    a(f"| Pool created | {pool['created_at']} |")
    a(f"| Window | {series.first_when} → {series.last_when} |")
    a(f"| Candles | {len(series.candles)} × {series.timeframe} "
      f"(gaps: {series.gaps} missing slots, not interpolated) |")
    a("")
    a("## Strategy & cost model")
    a("")
    a(f"- **{strategy_label}:** {strategy_desc}")
    a(f"- Trade size: ${trade_size:,.2f} fixed notional per entry; starting capital "
      f"${result.starting_capital:,.2f}; long-only spot, no leverage, no shorting.")
    a(f"- Swap fee: {costs.fee_pct:g}% of notional per fill (Raydium tiers vary — "
      "configurable via --fee-pct).")
    a("- Slippage: constant-product price impact `S / (reserve/2 + S)` for notional S "
      f"against the pool's current reserve (${costs.reserve_usd:,.2f}), capped at 50%. "
      "Reserve is a present-day snapshot held constant over the window because the API "
      "exposes no reserve history — thin-pool results are therefore approximate.")
    a("- Fills execute at the next candle's open after the signal candle's close "
      "(no look-ahead). Equity is marked at each close.")
    a("")
    a("## Results")
    a("")
    a("| Metric | Value |")
    a("|---|---|")
    a(f"| Net return (after costs) | {fmt_pct(m.net_return_pct)} |")
    a(f"| Gross return (zero costs) | {fmt_pct(m.gross_return_pct)} |")
    a(f"| Cost drag | ${m.cost_drag_usd:,.2f} ({m.cost_drag_pct:.2f}% of capital; "
      f"fees ${m.fees_usd:,.2f} + slippage ${m.slippage_usd:,.2f}) |")
    a(f"| Buy-and-hold (gross, same window) | {fmt_pct(m.buy_hold_pct)} |")
    a(f"| Max drawdown (net) | -{m.max_drawdown_pct:.2f}% |")
    a(f"| Sharpe (per-candle, rf=0, annualized) | {fmt_num(m.sharpe)} |")
    a(f"| Annualized return (extrapolated — illustrative only) | {fmt_pct(m.annualized_pct)} |")
    a(f"| Closed trades | {m.closed_trades} ({m.fills} fills) |")
    a(f"| Win rate | {fmt_pct(m.win_rate_pct, 1) if m.win_rate_pct is not None else 'n/a (no closed trades)'} |")
    a(f"| Time in market | {m.exposure_pct:.1f}% of candles |")
    a(f"| Final equity | ${m.final_equity:,.2f} (from ${m.start_equity:,.2f}) |")
    a("")
    if chart_name:
        a(f"![Equity curve]({chart_name})")
        a("")
    if result.net.warnings:
        a("## Warnings")
        a("")
        for w in result.net.warnings:
            a(f"- {w}")
        a("")
    a("## Trades (net run)")
    a("")
    if result.net.trades:
        a("| # | Side | Time (UTC) | Price | Notional | Fee | Slippage | P&L |")
        a("|---|---|---|---|---|---|---|---|")
        for i, t in enumerate(result.net.trades[:40], 1):
            pnl = f"${t.pnl_usd:+,.2f}" if t.pnl_usd is not None else "—"
            a(f"| {i} | {t.side} | {t.when} | {t.price:.6g} | ${t.notional_usd:,.2f} | "
              f"${t.fee_usd:,.2f} | ${t.slippage_usd:,.2f} | {pnl} |")
        if len(result.net.trades) > 40:
            a(f"| … | {len(result.net.trades) - 40} more fills omitted | | | | | | |")
    else:
        a("No trades triggered in this window — the strategy stayed flat.")
    a("")
    if notes:
        a("## Notes")
        a("")
        for note in notes:
            a(f"- {note}")
        a("")
    a("## Sources")
    a("")
    for s in sources:
        a(f"- {s.cite()}")
    a("")
    a(f"_{DISCLAIMER}_")
    a("")
    a("Data provided by [CoinGecko](https://www.coingecko.com).")
    a("")
    return "\n".join(lines)


def scan_report(rows: list[dict], skipped: list[dict], days: int, strategy_label: str,
                sources: list[Sourced], notes: list[str]) -> str:
    lines: list[str] = []
    a = lines.append
    a(f"# PoolBacktest scan — Solana trending pools, {days}-day {strategy_label}")
    a("")
    a(f"Generated {_now()} · paper trading only, no real orders")
    a("")
    a(SURVIVORSHIP_CAVEAT)
    a("")
    a("Pools are ranked by Sharpe ratio (risk-adjusted return). Net returns "
      "include the modeled swap fee and reserve-depth slippage; buy-and-hold "
      "is gross over the same window.")
    a("")
    a("| # | Pool | DEX | Reserve | Net | Buy&hold | Max DD | Sharpe | Trades | Cost drag |")
    a("|---|---|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(rows, 1):
        m: Metrics = r["metrics"]
        a(f"| {i} | {r['pool']['name']} | {r['pool']['dex']} | "
          f"${r['pool']['reserve_usd']:,.0f} | {fmt_pct(m.net_return_pct)} | "
          f"{fmt_pct(m.buy_hold_pct)} | -{m.max_drawdown_pct:.1f}% | {fmt_num(m.sharpe)} | "
          f"{m.closed_trades} | ${m.cost_drag_usd:,.2f} |")
    a("")
    if skipped:
        a("## Skipped pools")
        a("")
        for s in skipped:
            a(f"- {s['name']}: {s['reason']}")
        a("")
    if notes:
        a("## Notes")
        a("")
        for note in notes:
            a(f"- {note}")
        a("")
    a("## Sources")
    a("")
    seen = set()
    for s in sources:
        if s.endpoint in seen:
            continue
        seen.add(s.endpoint)
        a(f"- {s.cite()}")
    a("")
    a(f"_{DISCLAIMER}_")
    a("")
    a("Data provided by [CoinGecko](https://www.coingecko.com).")
    a("")
    return "\n".join(lines)
