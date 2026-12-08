# PoolBacktest — CLAUDIA / SOL (MA crossover)

Generated 2026-12-08 09:58 UTC · paper trading only, no real orders

**Verdict:** net -40.32% over 30.0 days — trailed buy-and-hold (+51.26%) after $50.35 of modeled costs.

## Pool

| Field | Value |
|---|---|
| Pool | CLAUDIA / SOL |
| Address | `Fe7bpDYCs74GqiCUF14HwgUMToPKV1d9mDYVX5BTohFr` |
| DEX | pumpswap |
| Reserve (current snapshot) | $527,706.49 |
| Pool created | 2026-10-07T01:44:30Z |
| Window | 2026-11-08 09:00 UTC → 2026-12-08 09:00 UTC |
| Candles | 721 × hour (gaps: 0 missing slots, not interpolated) |

## Strategy & cost model

- **MA crossover:** Long while SMA(12) > SMA(48) on closes; signal at candle close, filled at next candle open.
- Trade size: $1,000.00 fixed notional per entry; starting capital $1,000.00; long-only spot, no leverage, no shorting.
- Swap fee: 0.25% of notional per fill (Raydium tiers vary — configurable via --fee-pct).
- Slippage: constant-product price impact `S / (reserve/2 + S)` for notional S against the pool's current reserve ($527,706.49), capped at 50%. Reserve is a present-day snapshot held constant over the window because the API exposes no reserve history — thin-pool results are therefore approximate.
- Fills execute at the next candle's open after the signal candle's close (no look-ahead). Equity is marked at each close.

## Results

| Metric | Value |
|---|---|
| Net return (after costs) | -40.32% |
| Gross return (zero costs) | -35.29% |
| Cost drag | $50.35 (5.04% of capital; fees $25.36 + slippage $24.31) |
| Buy-and-hold (gross, same window) | +51.26% |
| Max drawdown (net) | -65.85% |
| Sharpe (per-candle, rf=0, annualized) | -0.32 |
| Annualized return (extrapolated — illustrative only) | -99.81% |
| Closed trades | 8 (17 fills) |
| Win rate | +25.0% |
| Time in market | 43.8% of candles |
| Final equity | $596.80 (from $1,000.00) |

![Equity curve](backtest-claudia-sol-ma-cross-30d.png)

## Trades (net run)

| # | Side | Time (UTC) | Price | Notional | Fee | Slippage | P&L |
|---|---|---|---|---|---|---|---|
| 1 | buy | 2026-11-10 09:00 UTC | 0.00700173 | $1,000.00 | $2.50 | $3.77 | — |
| 2 | sell | 2026-11-10 17:00 UTC | 0.00504582 | $712.41 | $1.79 | $1.94 | $-287.59 |
| 3 | buy | 2026-11-13 18:00 UTC | 0.00522464 | $712.41 | $1.78 | $1.91 | — |
| 4 | sell | 2026-11-14 09:00 UTC | 0.00395621 | $534.23 | $1.34 | $1.09 | $-178.18 |
| 5 | buy | 2026-11-15 12:00 UTC | 0.0047068 | $534.23 | $1.34 | $1.08 | — |
| 6 | sell | 2026-11-16 08:00 UTC | 0.00427577 | $481.03 | $1.21 | $0.88 | $-53.20 |
| 7 | buy | 2026-11-17 06:00 UTC | 0.0073878 | $481.03 | $1.20 | $0.87 | — |
| 8 | sell | 2026-11-19 19:00 UTC | 0.00635272 | $410.18 | $1.03 | $0.64 | $-70.85 |
| 9 | buy | 2026-11-21 03:00 UTC | 0.00624262 | $410.18 | $1.03 | $0.64 | — |
| 10 | sell | 2026-11-23 10:00 UTC | 0.0103162 | $671.68 | $1.68 | $1.72 | $+261.51 |
| 11 | buy | 2026-11-26 05:00 UTC | 0.00758908 | $671.68 | $1.68 | $1.70 | — |
| 12 | sell | 2026-11-27 17:00 UTC | 0.0078697 | $689.47 | $1.73 | $1.82 | $+17.79 |
| 13 | buy | 2026-11-29 21:00 UTC | 0.00806437 | $689.47 | $1.72 | $1.79 | — |
| 14 | sell | 2026-11-30 23:00 UTC | 0.00742445 | $628.44 | $1.58 | $1.51 | $-61.03 |
| 15 | buy | 2026-12-01 19:00 UTC | 0.0148704 | $628.44 | $1.57 | $1.49 | — |
| 16 | sell | 2026-12-03 07:00 UTC | 0.0104987 | $439.68 | $1.10 | $0.74 | $-188.76 |
| 17 | buy | 2026-12-05 23:00 UTC | 0.00952777 | $439.68 | $1.10 | $0.73 | — |

## Sources

- `GET /onchain/networks/solana/pools/Fe7bpDYCs74GqiCUF14HwgUMToPKV1d9mDYVX5BTohFr` @ 2026-12-08T09:56:51Z
- `GET /onchain/networks/solana/pools/Fe7bpDYCs74GqiCUF14HwgUMToPKV1d9mDYVX5BTohFr/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:56:52Z

_Paper-trading research only. PoolBacktest never connects a wallet, signs, or sends transactions, and nothing here is financial advice. Past simulated performance does not predict future returns._

Data provided by [CoinGecko](https://www.coingecko.com).
