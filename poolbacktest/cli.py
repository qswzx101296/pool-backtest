"""Command-line interface: ping, backtest, scan.

Paper-trading research only — PoolBacktest never connects a wallet,
signs, or sends transactions.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

from .client import ApiError, CoinGeckoClient
from .data import InsufficientData, parse_ohlcv, pick_timeframe, require_candles
from .engine import CostModel, backtest
from .metrics import compute, fmt_num, fmt_pct
from .report import backtest_report, pool_fields, scan_report
from .strategies import STRATEGIES


def _load_dotenv() -> None:
    """Load COINGECKO_API_KEY from a local .env if not already set."""
    if os.environ.get("COINGECKO_API_KEY"):
        return
    for candidate in (Path(".env"), Path(__file__).resolve().parent.parent / ".env"):
        if candidate.exists():
            for line in candidate.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith("COINGECKO_API_KEY="):
                    os.environ["COINGECKO_API_KEY"] = line.split("=", 1)[1].strip().strip('"\'')
                    return


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "pool"


def _strategy_kwargs(args) -> dict:
    if args.strategy == "ma-cross":
        return {"fast": args.fast, "slow": args.slow}
    return {"lookback": args.lookback, "trail_pct": args.trail_pct}


def _run_one(client: CoinGeckoClient, pool: dict, args, sources: list):
    """Fetch OHLCV and backtest one pool. Returns (series, result, metrics, costs, notes)."""
    spec = STRATEGIES[args.strategy]
    kw = _strategy_kwargs(args)
    timeframe, limit, note = pick_timeframe(args.days, args.timeframe)
    ohlcv = client.pool_ohlcv(pool["address"], timeframe=timeframe, limit=limit)
    sources.append(ohlcv)
    series = parse_ohlcv(ohlcv.data, timeframe, args.days)
    require_candles(series, spec["min_candles"](kw),
                    f"strategy '{args.strategy}'")
    notes = [note] if note else []
    if series.gaps:
        notes.append(f"OHLCV window contains {series.gaps} missing candle slots; "
                     "gaps are reported, never interpolated.")
    targets = spec["fn"](series.candles, **kw)
    costs = CostModel(fee_pct=args.fee_pct, reserve_usd=pool["reserve_usd"])
    if pool["reserve_usd"] <= 0:
        notes.append("Pool reserve unavailable from the API; slippage modeled at the "
                     "50% cap — treat net results as a worst case.")
    result = backtest(series.candles, targets, costs, trade_size_usd=args.size)
    if not result.verify(series.candles):
        raise RuntimeError("internal equity check failed (cash + tokens != equity)")
    return series, result, compute(result, series), costs, notes


def cmd_ping(client: CoinGeckoClient, args) -> int:
    resp = client.ping()
    print(f"CoinGecko ping OK: {resp.data}  ({resp.cite()})")
    return 0


def _resolve_pool(client: CoinGeckoClient, args, sources: list) -> dict:
    if args.token:
        resp = client.token_pools(args.token)
        sources.append(resp)
        entries = (resp.data or {}).get("data") or []
        if not entries:
            raise ApiError(f"No pools found for token mint {args.token}")
        best = max(entries, key=lambda e: float((e.get("attributes") or {})
                                                .get("reserve_in_usd") or 0))
        addr = (best.get("attributes") or {}).get("address")
        print(f"Token {args.token} -> top pool by reserve: {addr}")
        detail = client.pool(addr)
        sources.append(detail)
        return pool_fields(detail.data)
    if not args.pool:
        raise ApiError("Provide a pool address or --token <mint>.")
    detail = client.pool(args.pool)
    sources.append(detail)
    return pool_fields(detail.data)


def cmd_backtest(client: CoinGeckoClient, args) -> int:
    from .chart import render_equity_png

    sources: list = []
    pool = _resolve_pool(client, args, sources)
    series, result, m, costs, notes = _run_one(client, pool, args, sources)
    spec = STRATEGIES[args.strategy]
    kw = _strategy_kwargs(args)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    base = f"backtest-{_slug(pool['name'])}-{args.strategy}-{args.days}d"
    chart_name = f"{base}.png"
    render_equity_png(
        out_dir / chart_name,
        f"{pool['name']} — {spec['label']}",
        f"{pool['dex']} · {len(series.candles)} {series.timeframe} candles · "
        f"reserve ${pool['reserve_usd']:,.0f} · fee {args.fee_pct:g}% · size ${args.size:,.0f}",
        result, series, m,
    )
    report = backtest_report(pool, spec["label"], spec["describe"](kw), series, result,
                             m, costs, args.size, sources, chart_name, notes)
    report_path = out_dir / f"{base}.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"{pool['name']} ({pool['dex']}) — {spec['label']}, {args.days}d "
          f"{series.timeframe} candles ({len(series.candles)}, gaps {series.gaps})")
    print(f"  net {fmt_pct(m.net_return_pct)} | gross {fmt_pct(m.gross_return_pct)} | "
          f"buy&hold {fmt_pct(m.buy_hold_pct)} | max DD -{m.max_drawdown_pct:.2f}% | "
          f"Sharpe {fmt_num(m.sharpe)}")
    print(f"  trades {m.closed_trades} closed ({m.fills} fills) | win rate "
          f"{fmt_pct(m.win_rate_pct, 1) if m.win_rate_pct is not None else 'n/a'} | "
          f"cost drag ${m.cost_drag_usd:,.2f} (fees ${m.fees_usd:,.2f} + "
          f"slippage ${m.slippage_usd:,.2f})")
    print(f"  report: {report_path}\n  chart:  {out_dir / chart_name}")
    return 0


def cmd_scan(client: CoinGeckoClient, args) -> int:
    sources: list = []
    trending = client.trending_pools()
    sources.append(trending)
    entries = ((trending.data or {}).get("data") or [])[: args.limit]
    rows, skipped, notes = [], [], []
    for entry in entries:
        pool = pool_fields({"data": entry})
        try:
            series, result, m, costs, pool_notes = _run_one(client, pool, args, sources)
        except (InsufficientData, ApiError) as e:
            skipped.append({"name": pool["name"], "reason": str(e)})
            continue
        rows.append({"pool": pool, "metrics": m, "series": series, "result": result})
        notes.extend(f"{pool['name']}: {n}" for n in pool_notes)
    rows.sort(key=lambda r: (r["metrics"].sharpe is None,
                             -(r["metrics"].sharpe or 0.0)))
    spec = STRATEGIES[args.strategy]
    report = scan_report(rows, skipped, args.days, spec["label"], sources, notes)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"scan-{args.strategy}-{args.days}d.md"
    path.write_text(report, encoding="utf-8")
    print(f"Scanned {len(entries)} trending pools: {len(rows)} backtested, "
          f"{len(skipped)} skipped. Ranked by Sharpe:")
    for i, r in enumerate(rows[:5], 1):
        m = r["metrics"]
        print(f"  {i}. {r['pool']['name']} — net {fmt_pct(m.net_return_pct)}, "
              f"Sharpe {fmt_num(m.sharpe)}, max DD -{m.max_drawdown_pct:.1f}%, "
              f"{m.closed_trades} trades")
    print("  NOTE: survivorship bias applies — only currently-listed pools are visible; "
          "see the report caveat.")
    print(f"  leaderboard: {path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="poolbacktest",
        description="Backtest trading strategies on Solana DEX pools with an explicit "
                    "fee + slippage cost model. Paper trading only.")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("ping", help="Check CoinGecko API connectivity")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--strategy", choices=sorted(STRATEGIES), default="ma-cross")
    common.add_argument("--days", type=int, default=30)
    common.add_argument("--timeframe", choices=["minute", "hour", "day"], default=None,
                        help="Candle timeframe (default: hour, or day beyond ~41 days)")
    common.add_argument("--fast", type=int, default=12, help="MA fast period")
    common.add_argument("--slow", type=int, default=48, help="MA slow period")
    common.add_argument("--lookback", type=int, default=48, help="Breakout lookback candles")
    common.add_argument("--trail-pct", type=float, default=10.0, help="Trailing stop %%")
    common.add_argument("--fee-pct", type=float, default=0.25, help="Swap fee %% per fill")
    common.add_argument("--size", type=float, default=1000.0, help="Trade size USD")
    common.add_argument("--out", default=".", help="Output directory for reports/charts")

    b = sub.add_parser("backtest", parents=[common], help="Backtest one pool")
    b.add_argument("pool", nargs="?", help="Solana pool address")
    b.add_argument("--token", help="Token mint; resolves to its highest-reserve pool")

    s = sub.add_parser("scan", parents=[common],
                       help="Backtest trending Solana pools and rank by Sharpe")
    s.add_argument("--limit", type=int, default=20, help="Pools to scan (max 20 trending)")
    return p


def main(argv: list[str] | None = None) -> int:
    _load_dotenv()
    args = build_parser().parse_args(argv)
    client = CoinGeckoClient()
    handlers = {"ping": cmd_ping, "backtest": cmd_backtest, "scan": cmd_scan}
    try:
        return handlers[args.cmd](client, args)
    except (ApiError, InsufficientData, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
