# PoolBacktest scan — Solana trending pools, 30-day MA crossover

Generated 2026-12-08 09:57 UTC · paper trading only, no real orders

**Survivorship bias — read before trusting this ranking.** The scan can only see pools that are still listed and trending *today*. Pools that rugged, drained, or went quiet during the window are invisible to the API and therefore missing from this leaderboard, so the average result here is systematically flattered versus what a trader picking pools at the start of the window would have experienced. Treat the ranking as a screen for further research, not as evidence that any strategy 'works'.

Pools are ranked by Sharpe ratio (risk-adjusted return). Net returns include the modeled swap fee and reserve-depth slippage; buy-and-hold is gross over the same window.

| # | Pool | DEX | Reserve | Net | Buy&hold | Max DD | Sharpe | Trades | Cost drag |
|---|---|---|---|---|---|---|---|---|---|
| 1 | PQC / SOL | pumpswap | $31,326 | +218.20% | +189.10% | -81.7% | 5.62 | 8 | $3,486.21 |
| 2 | mihao / SOL | pumpswap | $221,490 | +1636.58% | +409.76% | -50.6% | 5.36 | 9 | $4,074.76 |
| 3 | QI / SOL | pumpswap | $83,513 | +2.26% | +391.40% | -81.5% | 3.57 | 16 | $766.55 |
| 4 | JOB / SOL | pumpswap | $215,075 | +33.05% | -32.67% | -51.6% | 2.87 | 10 | $295.89 |
| 5 | AVA / SOL | raydium | $994,947 | +19.60% | +34.23% | -54.6% | 2.50 | 8 | $78.70 |
| 6 | STRK / USDC | meteora | $215,219 | +13.22% | +38.26% | -31.8% | 1.83 | 6 | $154.68 |
| 7 | STONK / SOL | meteora | $535,231 | +7.93% | -20.82% | -35.6% | 1.40 | 8 | $107.49 |
| 8 | CATE / SOL | pumpswap | $1,251,893 | -1.00% | -39.13% | -27.8% | 0.66 | 8 | $69.50 |
| 9 | CLAUDIA / SOL | pumpswap | $527,706 | -40.32% | +51.26% | -65.9% | -0.32 | 8 | $50.35 |
| 10 | PsyopAnime / SOL | pumpswap | $126,087 | -64.93% | +4.04% | -78.5% | -2.40 | 13 | $128.29 |
| 11 | Pistacio / SOL | pumpswap | $39,663 | -71.00% | +37.17% | -74.8% | -4.47 | 5 | $159.87 |
| 12 | ZEC / SOL | orca | $2,848,841 | -29.98% | -39.34% | -30.2% | -4.74 | 9 | $40.04 |

## Skipped pools

- SANTAHAT / SOL: Only 17 hour candles available (2026-12-07 17:00 UTC → 2026-12-08 09:00 UTC); strategy 'ma-cross' needs at least 58. Refusing to backtest on fabricated history — try a shorter --days window, a longer-lived pool, or smaller strategy periods.
- Blip / WBTC: Only 46 hour candles available (2026-12-06 12:00 UTC → 2026-12-08 09:00 UTC); strategy 'ma-cross' needs at least 58. Refusing to backtest on fabricated history — try a shorter --days window, a longer-lived pool, or smaller strategy periods.
- Poppy / SOL: Only 19 hour candles available (2026-12-07 15:00 UTC → 2026-12-08 09:00 UTC); strategy 'ma-cross' needs at least 58. Refusing to backtest on fabricated history — try a shorter --days window, a longer-lived pool, or smaller strategy periods.
- QBTC / SOL: Only 42 hour candles available (2026-12-06 16:00 UTC → 2026-12-08 09:00 UTC); strategy 'ma-cross' needs at least 58. Refusing to backtest on fabricated history — try a shorter --days window, a longer-lived pool, or smaller strategy periods.
- BITCOINER / WBTC: Only 33 hour candles available (2026-12-07 01:00 UTC → 2026-12-08 09:00 UTC); strategy 'ma-cross' needs at least 58. Refusing to backtest on fabricated history — try a shorter --days window, a longer-lived pool, or smaller strategy periods.
- SATINU / SOL: Only 30 hour candles available (2026-12-07 04:00 UTC → 2026-12-08 09:00 UTC); strategy 'ma-cross' needs at least 58. Refusing to backtest on fabricated history — try a shorter --days window, a longer-lived pool, or smaller strategy periods.
- LAURA / SOL: Only 34 hour candles available (2026-12-07 00:00 UTC → 2026-12-08 09:00 UTC); strategy 'ma-cross' needs at least 58. Refusing to backtest on fabricated history — try a shorter --days window, a longer-lived pool, or smaller strategy periods.
- ballhog / SOL: Only 9 hour candles available (2026-12-08 01:00 UTC → 2026-12-08 09:00 UTC); strategy 'ma-cross' needs at least 58. Refusing to backtest on fabricated history — try a shorter --days window, a longer-lived pool, or smaller strategy periods.

## Notes

- PsyopAnime / SOL: OHLCV window contains 17 missing candle slots; gaps are reported, never interpolated.
- Pistacio / SOL: OHLCV window contains 126 missing candle slots; gaps are reported, never interpolated.
- QI / SOL: OHLCV window contains 1 missing candle slots; gaps are reported, never interpolated.
- STRK / USDC: OHLCV window contains 91 missing candle slots; gaps are reported, never interpolated.
- PQC / SOL: OHLCV window contains 145 missing candle slots; gaps are reported, never interpolated.

## Sources

- `GET /onchain/networks/solana/trending_pools` @ 2026-12-08T09:56:56Z
- `GET /onchain/networks/solana/pools/Fe7bpDYCs74GqiCUF14HwgUMToPKV1d9mDYVX5BTohFr/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:56:52Z
- `GET /onchain/networks/solana/pools/AYzvYWV6Q2pHWs18JRAesCZUzxRp6JVg8WavWbVmk1Gs/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:56:58Z
- `GET /onchain/networks/solana/pools/2SsqUyn6b56CVFYPuntD7Yjz9XMZVVjEq6CFySjof46c/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:56:59Z
- `GET /onchain/networks/solana/pools/GR2Fb1RPzX6xqwFEx1TF3hNAuckDhxvG21Vqf2yNz5JL/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:00Z
- `GET /onchain/networks/solana/pools/8XCYgR5xjribxgmvmLeGD6xtKXwLHfVE9A9bYcJSQUHa/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:01Z
- `GET /onchain/networks/solana/pools/GjEKrkpqLEyWAH8spViksbdXsQBJA3tBsihwih4MEbNn/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:02Z
- `GET /onchain/networks/solana/pools/Ho1aSG6WGH1FfXdEHrK2f4Ggt1Hoxo9s5jcLMDqeyeBz/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:03Z
- `GET /onchain/networks/solana/pools/EqPDoXhYAgtupSPYUXnGxWyiGNKH1ZiFCVqCDJvQjH9k/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:04Z
- `GET /onchain/networks/solana/pools/FpyosQzp5ijfrxqqBVNm67rfam7VsbVNAm7PUf8Yvt1c/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:05Z
- `GET /onchain/networks/solana/pools/22CfmLna8Bsh7xrbyvGSs6NdD31iFj1UFVnwB7EberWU/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:07Z
- `GET /onchain/networks/solana/pools/2TAgfogn8JRwwTnsGKUa6WUT5Xdv1iMEzfEDMor68X9C/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:08Z
- `GET /onchain/networks/solana/pools/HMzvsEEmtzHhvZNw9uwbaG85HCTmFnkbhzUx16cy7ca3/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:09Z
- `GET /onchain/networks/solana/pools/bFFhKc4dHsiBBzgC4NkGWoWvmTQBJkq2NXTFS73PAHN/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:11Z
- `GET /onchain/networks/solana/pools/cb4GFRgEitfu5qtxfRMiqzsaVPwgbD3HEor4cs2jFpn/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:12Z
- `GET /onchain/networks/solana/pools/GjvW8JQSpKG5ogjyD3zozfaeJSShTajS5ZFrexT8L12k/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:12Z
- `GET /onchain/networks/solana/pools/HAUVBmNthCFmG9SRXMvZ1GAXNpU955hkPdSAsC2cx4C8/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:14Z
- `GET /onchain/networks/solana/pools/Eq9tFRMHQ2y7pu9Cp1J8WfQMtQWxCm6KqG3E8XqHAxUg/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:15Z
- `GET /onchain/networks/solana/pools/zxTpi4BtaWX3mgdAPoezkMD1hxx8CdeCfrqXMWvSCLX/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:16Z
- `GET /onchain/networks/solana/pools/9DZawbWrDrYrNRgp3J4wSp3tZ5ihzqQsw5qJQMJxJFqf/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:17Z
- `GET /onchain/networks/solana/pools/6qUUCwD9fyRafora8XVmdApQBxCkbUiZTMkcYD47rWsS/ohlcv/hour?aggregate=1&limit=721` @ 2026-12-08T09:57:18Z

_Paper-trading research only. PoolBacktest never connects a wallet, signs, or sends transactions, and nothing here is financial advice. Past simulated performance does not predict future returns._

Data provided by [CoinGecko](https://www.coingecko.com).
