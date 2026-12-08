# PoolBacktest — Solana DEX Pool Strategy Backtester

Backtest trading strategies on Solana DEX pools with the costs that
actually decide whether a strategy survives contact with a real pool:
swap fees and reserve-depth slippage, modeled explicitly and reported
separately from gross returns. Paper-trading research only — PoolBacktest
never connects a wallet, signs, or sends transactions.

Built for the CoinGecko × Superteam **Long Tail hackathon — Trading &
Prediction Markets track**. Pure Python 3 standard library for the engine
(Pillow only for chart/screenshot rendering).

> **Built during the hackathon.** PoolBacktest is a standalone project
> built for this track. It is a different project from our team's other
> Long Tail entries (a due-diligence memo agent and an analytics radar):
> different question (does this strategy survive pool costs?), different
> code, different outputs.

## What it does

| Command | Output |
|---|---|
| `poolbacktest backtest <pool> --strategy ma-cross --days 30` | Full backtest: net vs gross returns, cost-drag breakdown, drawdown, Sharpe, trades table, equity-curve PNG, markdown report with cited sources |
| `poolbacktest backtest --token <mint>` | Resolves a token mint to its highest-reserve pool, then backtests it |
| `poolbacktest scan --days 30` | Backtests Solana's trending pools and ranks them by Sharpe ratio, with an explicit survivorship-bias caveat |
| `poolbacktest ping` | API connectivity check |

Design rules the tool follows:

- **Costs are the headline, not a footnote.** Every run executes twice —
  gross (zero costs) and net (swap fee + constant-product slippage) — so
  cost drag is measured, not guessed.
- **No look-ahead.** Signals are computed at a candle's close and filled
  at the *next* candle's open.
- **No invented numbers.** Every figure traces to a cited CoinGecko
  response; reports list each endpoint and its UTC fetch time. OHLCV
  gaps are counted and reported, never interpolated, and pools without
  enough candles are refused with a clear message instead of being
  backtested on fabricated history.
- **Benchmark honesty.** Buy-and-hold is shown gross over the same
  window next to the strategy's net number, so neither side is flattered.

## Quick start

```bash
git clone https://github.com/qswzx101296/pool-backtest.git
cd pool-backtest
cp .env.example .env        # add your CoinGecko API key
python3 -m poolbacktest ping
python3 -m poolbacktest backtest --token 4k3Dyjzvzp8eMZWUXbBCjEvwSkkk59S5iCNLY3QrkX6R --days 30
python3 -m poolbacktest backtest 6UmmUiYoBjSrhakAobJw8BvkmJtDVxaeBtbt7rxWo1mg --strategy breakout
python3 -m poolbacktest scan --days 30
python3 -m unittest discover -s tests   # 22 fixture tests, no network needed
```

Requires Python 3.10+ and Pillow (`pip install pillow`) for charts. The
CoinGecko key is read from `COINGECKO_API_KEY` (environment or `.env`)
and sent only as the `x-cg-pro-api-key` header. It is never written to
output, logs, or this repo.

## Screenshots

![Backtest report: RAY/USDC MA crossover](screenshots/backtest-ray.png)

![Equity curve with drawdown](screenshots/equity-chart.png)

![Scan leaderboard](screenshots/scan-leaderboard.png)

![Backtest report: long-tail pool](screenshots/backtest-claudia.png)

## Strategies

- **MA crossover** (`ma-cross`, default): long while SMA(fast) > SMA(slow)
  on closes; defaults 12/48 on hourly candles, configurable via
  `--fast/--slow`.
- **Breakout + trailing stop** (`breakout`): enter when the close exceeds
  the highest high of the prior `--lookback` candles (default 48); exit
  when the close falls `--trail-pct`% (default 10%) below the peak close
  since entry.

Both are long-only spot simulations on the pool's base token priced in
USD: no leverage, no shorting, fixed notional per entry (default $1,000).

## Cost model

This is the part most retail backtests skip, and the part that kills
strategies on thin long-tail pools.

- **Swap fee:** `--fee-pct` of notional per fill, default 0.25%. Raydium
  fee tiers vary by pool (0.01%–1%+), so set it to match the pool you
  are studying.
- **Slippage / price impact:** constant-product mechanics. A pool with
  total reserve R (USD, both sides) holds ≈R/2 on the quote side.
  Swapping notional S against x·y=k receives tokens worth
  S·(R/2)/(R/2+S) at spot, i.e. an impact fraction of

  ```
  impact = S / (R/2 + S)        (capped at 50%)
  ```

  Buys receive (1 − impact) of the spot token amount; sells receive
  (1 − impact) of spot proceeds. Trades larger than 10% of reserve
  raise an explicit warning. Reserve is the pool's current
  `reserve_in_usd` snapshot — the API exposes no reserve history — held
  constant over the window; this limitation is stated in every report.

Reports show gross return, net return, and the drag split into fees vs
slippage, so you can see whether a strategy dies from churn (fees) or
from pool thinness (slippage).

## Metrics

Total return (net and gross), buy-and-hold over the same window, max
drawdown, Sharpe ratio (per-candle equity returns, risk-free rate 0,
annualized by √(candles per year)), win rate, closed-trade count, time
in market, and an annualized return that is explicitly labeled
"extrapolated — illustrative only" because annualizing a 30-day window
is arithmetic, not a forecast.

## Survivorship bias

The `scan` command can only see pools that are still listed and
trending *today*. Pools that rugged, drained, or went quiet during the
window are invisible to the API and therefore missing from the
leaderboard, so scan results are systematically flattered versus what a
trader picking pools at the start of the window would have experienced.
Every scan report carries this caveat up top, and skipped pools are
listed with their skip reasons. Treat the ranking as a screen for
further research, not as evidence that any strategy "works."

## How Coingecko API is used

All market data comes from the CoinGecko Pro API (onchain / GeckoTerminal
data), authenticated with the `x-cg-pro-api-key` header. Responses are
disk-cached for 300 seconds and every report cites the exact endpoint
and UTC fetch time behind each figure.

| Endpoint | Used for |
|---|---|
| `GET /ping` | Connectivity check |
| `GET /onchain/networks/solana/pools/{address}` | Pool name, DEX, `reserve_in_usd` (drives the slippage model), base/quote token prices |
| `GET /onchain/networks/solana/pools/{address}/ohlcv/{timeframe}?aggregate=&limit=` | OHLCV candles the strategies trade on (newest-first `[ts,o,h,l,c,v]` rows; `limit` capped at 1000, so hourly windows top out ≈41.6 days and longer windows fall back to daily candles) |
| `GET /onchain/networks/solana/trending_pools` | The pool universe for `scan` |
| `GET /onchain/networks/solana/tokens/{mint}/pools` | Resolving `--token <mint>` to its highest-reserve pool |

## How Solana is used

Solana is the market under study: every pool, token, and candle in this
tool is a Solana mainnet DEX pool (Raydium, PumpSwap, Orca, and others
as indexed by CoinGecko's onchain data), addressed by its Solana pool
address and base-token mint. The cost model is calibrated to Solana DEX
mechanics — constant-product AMM price impact against pool reserves and
per-pool swap-fee tiers — which is where long-tail Solana strategies
actually live or die. PoolBacktest is read-only research tooling: it
does not connect a wallet or submit transactions to Solana.

## Project layout

```
poolbacktest/
  client.py      CoinGecko client (source-tagged responses, 300s disk cache)
  data.py        OHLCV parsing, window slicing, gap accounting
  strategies.py  MA crossover + breakout signals (causal, no look-ahead)
  engine.py      Simulation + explicit fee/slippage cost model
  metrics.py     Returns, drawdown, Sharpe, win rate, buy-and-hold
  chart.py       Equity-curve + drawdown PNG (Pillow, dark theme)
  report.py      Markdown reports with cited sources
  cli.py         ping / backtest / scan
tests/           22 fixture tests (strategy signals, cost math, metrics)
examples/        Real-data backtest reports, charts, and a scan leaderboard
screenshots/     1920×1080 renders of the example outputs
```

## Example findings (real data, 2026-12-08)

- **RAY/USDC, MA crossover, 30d:** net −17.66% vs buy-and-hold −32.18% —
  the trend filter cut the loss in a downtrend, at $28.55 of cost drag on
  a deep $5.4M-reserve pool (mostly fees).
- **CLAUDIA/SOL (long-tail, PumpSwap), MA crossover, 30d:** net −40.32%
  vs buy-and-hold +51.26% — whipsaws plus $50.35 of drag (half of it
  slippage on a thin pool) turned a rising token into a losing strategy.
  Exactly the failure mode the cost model exists to expose.

Full reports and charts are in `examples/`.

## License

MIT © 2026 Zhuoxiang Wang. See [LICENSE](LICENSE).

Data provided by [CoinGecko](https://www.coingecko.com).

*Paper-trading research only. Nothing here is financial advice; past
simulated performance does not predict future returns.*
