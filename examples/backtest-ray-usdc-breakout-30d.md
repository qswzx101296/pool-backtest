# PoolBacktest — RAY / USDC (Breakout + trailing stop)

Generated 2026-12-08 09:58 UTC · paper trading only, no real orders

**Verdict:** net -27.53% over 30.0 days — beat buy-and-hold (-32.18%) after $12.37 of modeled costs.

## Pool

| Field | Value |
|---|---|
| Pool | RAY / USDC |
| Address | `6UmmUiYoBjSrhakAobJw8BvkmJtDVxaeBtbt7rxWo1mg` |
| DEX | raydium |
| Reserve (current snapshot) | $5,363,286.94 |
| Pool created | 2026-05-01T00:00:01Z |
| Window | 2026-11-08 09:00 UTC → 2026-12-08 09:00 UTC |
| Candles | 721 × hour (gaps: 0 missing slots, not interpolated) |

## Strategy & cost model

- **Breakout + trailing stop:** Enter on close above the prior 48-candle high; exit on a 10% trailing stop from the peak close.
- Trade size: $1,000.00 fixed notional per entry; starting capital $1,000.00; long-only spot, no leverage, no shorting.
- Swap fee: 0.25% of notional per fill (Raydium tiers vary — configurable via --fee-pct).
- Slippage: constant-product price impact `S / (reserve/2 + S)` for notional S against the pool's current reserve ($5,363,286.94), capped at 50%. Reserve is a present-day snapshot held constant over the window because the API exposes no reserve history — thin-pool results are therefore approximate.
- Fills execute at the next candle's open after the signal candle's close (no look-ahead). Equity is marked at each close.

## Results

| Metric | Value |
|---|---|
| Net return (after costs) | -27.53% |
| Gross return (zero costs) | -26.30% |
| Cost drag | $12.37 (1.24% of capital; fees $12.80 + slippage $1.64) |
| Buy-and-hold (gross, same window) | -32.18% |
| Max drawdown (net) | -28.08% |
| Sharpe (per-candle, rf=0, annualized) | -6.15 |
| Annualized return (extrapolated — illustrative only) | -98.02% |
| Closed trades | 3 (6 fills) |
| Win rate | +0.0% |
| Time in market | 39.4% of candles |
| Final equity | $724.66 (from $1,000.00) |

![Equity curve](backtest-ray-usdc-breakout-30d.png)

## Trades (net run)

| # | Side | Time (UTC) | Price | Notional | Fee | Slippage | P&L |
|---|---|---|---|---|---|---|---|
| 1 | buy | 2026-11-17 04:00 UTC | 1.4461 | $1,000.00 | $2.50 | $0.37 | — |
| 2 | sell | 2026-11-20 16:00 UTC | 1.29584 | $890.99 | $2.23 | $0.30 | $-109.01 |
| 3 | buy | 2026-11-23 14:00 UTC | 1.39238 | $890.99 | $2.23 | $0.30 | — |
| 4 | sell | 2026-11-24 14:00 UTC | 1.2628 | $803.53 | $2.01 | $0.24 | $-87.46 |
| 5 | buy | 2026-11-26 02:00 UTC | 1.35403 | $803.53 | $2.01 | $0.24 | — |
| 6 | sell | 2026-12-03 10:00 UTC | 1.22795 | $724.66 | $1.82 | $0.20 | $-78.87 |

## Sources

- `GET /onchain/networks/solana/pools/6UmmUiYoBjSrhakAobJw8BvkmJtDVxaeBtbt7rxWo1mg` @ 2026-12-08T09:56:45Z
- `GET /onchain/networks/solana/pools/6UmmUiYoBjSrhakAobJw8BvkmJtDVxaeBtbt7rxWo1mg/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:56:46Z

_Paper-trading research only. PoolBacktest never connects a wallet, signs, or sends transactions, and nothing here is financial advice. Past simulated performance does not predict future returns._

Data provided by [CoinGecko](https://www.coingecko.com).
