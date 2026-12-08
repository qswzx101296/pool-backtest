# PoolBacktest — RAY / USDC (MA crossover)

Generated 2026-12-08 09:58 UTC · paper trading only, no real orders

**Verdict:** net -17.66% over 30.0 days — beat buy-and-hold (-32.18%) after $28.55 of modeled costs.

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

- **MA crossover:** Long while SMA(12) > SMA(48) on closes; signal at candle close, filled at next candle open.
- Trade size: $1,000.00 fixed notional per entry; starting capital $1,000.00; long-only spot, no leverage, no shorting.
- Swap fee: 0.25% of notional per fill (Raydium tiers vary — configurable via --fee-pct).
- Slippage: constant-product price impact `S / (reserve/2 + S)` for notional S against the pool's current reserve ($5,363,286.94), capped at 50%. Reserve is a present-day snapshot held constant over the window because the API exposes no reserve history — thin-pool results are therefore approximate.
- Fills execute at the next candle's open after the signal candle's close (no look-ahead). Equity is marked at each close.

## Results

| Metric | Value |
|---|---|
| Net return (after costs) | -17.66% |
| Gross return (zero costs) | -14.80% |
| Cost drag | $28.55 (2.85% of capital; fees $27.11 + slippage $3.66) |
| Buy-and-hold (gross, same window) | -32.18% |
| Max drawdown (net) | -19.57% |
| Sharpe (per-candle, rf=0, annualized) | -4.04 |
| Annualized return (extrapolated — illustrative only) | -90.61% |
| Closed trades | 6 (12 fills) |
| Win rate | +16.7% |
| Time in market | 36.9% of candles |
| Final equity | $823.43 (from $1,000.00) |

![Equity curve](backtest-ray-usdc-ma-cross-30d.png)

## Trades (net run)

| # | Side | Time (UTC) | Price | Notional | Fee | Slippage | P&L |
|---|---|---|---|---|---|---|---|
| 1 | buy | 2026-11-16 00:00 UTC | 1.4307 | $1,000.00 | $2.50 | $0.37 | — |
| 2 | sell | 2026-11-18 17:00 UTC | 1.39141 | $966.97 | $2.42 | $0.35 | $-33.03 |
| 3 | buy | 2026-11-22 00:00 UTC | 1.33922 | $966.97 | $2.42 | $0.35 | — |
| 4 | sell | 2026-11-23 06:00 UTC | 1.30573 | $937.42 | $2.35 | $0.33 | $-29.55 |
| 5 | buy | 2026-11-23 14:00 UTC | 1.39238 | $937.42 | $2.34 | $0.33 | — |
| 6 | sell | 2026-11-24 08:00 UTC | 1.31828 | $882.51 | $2.21 | $0.29 | $-54.91 |
| 7 | buy | 2026-11-26 01:00 UTC | 1.33296 | $882.51 | $2.21 | $0.29 | — |
| 8 | sell | 2026-11-28 00:00 UTC | 1.29884 | $855.07 | $2.14 | $0.27 | $-27.44 |
| 9 | buy | 2026-11-30 03:00 UTC | 1.29922 | $855.07 | $2.14 | $0.27 | — |
| 10 | sell | 2026-12-03 01:00 UTC | 1.31546 | $860.88 | $2.16 | $0.28 | $+5.81 |
| 11 | buy | 2026-12-06 12:00 UTC | 1.23871 | $860.88 | $2.15 | $0.28 | — |
| 12 | sell | 2026-12-08 00:00 UTC | 1.19152 | $823.43 | $2.06 | $0.25 | $-37.45 |

## Sources

- `GET /onchain/networks/solana/tokens/4k3Dyjzvzp8eMZWUXbBCjEvwSkkk59S5iCNLY3QrkX6R/pools` @ 2026-12-08T09:56:44Z
- `GET /onchain/networks/solana/pools/6UmmUiYoBjSrhakAobJw8BvkmJtDVxaeBtbt7rxWo1mg` @ 2026-12-08T09:56:45Z
- `GET /onchain/networks/solana/pools/6UmmUiYoBjSrhakAobJw8BvkmJtDVxaeBtbt7rxWo1mg/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:56:46Z

_Paper-trading research only. PoolBacktest never connects a wallet, signs, or sends transactions, and nothing here is financial advice. Past simulated performance does not predict future returns._

Data provided by [CoinGecko](https://www.coingecko.com).
