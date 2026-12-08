"""Fixture-based unit tests: no network, synthetic series with known answers."""

import math
import unittest

from poolbacktest.data import Candle, InsufficientData, parse_ohlcv, require_candles
from poolbacktest.engine import CostModel, backtest, price_impact, run
from poolbacktest.metrics import annualized_pct, max_drawdown_pct, sharpe_ratio
from poolbacktest.strategies import breakout, ma_cross, sma


def candles_from_closes(closes, start_ts=1_700_000_000, step=3600):
    out = []
    for i, c in enumerate(closes):
        o = closes[i - 1] if i else c
        out.append(Candle(start_ts + i * step, o, max(o, c) * 1.001,
                          min(o, c) * 0.999, c, 1000.0))
    return out


class TestStrategies(unittest.TestCase):
    def test_sma(self):
        self.assertEqual(sma([1, 2, 3, 4], 2), [None, 1.5, 2.5, 3.5])

    def test_ma_cross_uptrend_goes_long(self):
        closes = [100.0] * 60 + [100.0 + i for i in range(1, 41)]
        targets = ma_cross(candles_from_closes(closes), fast=5, slow=20)
        self.assertEqual(targets[-1], 1)
        self.assertEqual(targets[10], 0)  # warm-up: no signal before slow SMA exists

    def test_ma_cross_downtrend_stays_flat(self):
        closes = [200.0 - i for i in range(80)]
        targets = ma_cross(candles_from_closes(closes), fast=5, slow=20)
        self.assertEqual(sum(targets), 0)

    def test_ma_cross_rejects_fast_ge_slow(self):
        with self.assertRaises(ValueError):
            ma_cross(candles_from_closes([1.0] * 10), fast=20, slow=5)

    def test_breakout_enters_and_trailing_stop_exits(self):
        closes = [100.0] * 30 + [110.0, 120.0, 130.0] + [100.0] * 5
        targets = breakout(candles_from_closes(closes), lookback=20, trail_pct=10.0)
        self.assertEqual(targets[30], 1)   # close 110 > prior high ~100.1
        self.assertEqual(targets[32], 1)   # still riding at 130
        self.assertEqual(targets[33], 0)   # 100 < 130 * 0.9 -> stopped out

    def test_breakout_no_entry_in_range(self):
        closes = [100.0 + (i % 3) for i in range(60)]
        targets = breakout(candles_from_closes(closes), lookback=20, trail_pct=10.0)
        self.assertEqual(sum(targets), 0)


class TestCostModel(unittest.TestCase):
    def test_price_impact_formula(self):
        # S=1000, R=100_000 -> 1000 / (50_000 + 1000)
        self.assertAlmostEqual(price_impact(1000.0, 100_000.0), 1000.0 / 51_000.0)

    def test_price_impact_cap_and_edges(self):
        self.assertEqual(price_impact(10_000.0, 100.0), 0.5)  # capped
        self.assertEqual(price_impact(0.0, 100_000.0), 0.0)
        self.assertEqual(price_impact(1000.0, 0.0), 0.5)  # unknown reserve -> cap

    def test_buy_charges_fee_and_slippage(self):
        cm = CostModel(fee_pct=0.25, reserve_usd=100_000.0)
        tokens, fee, slip = cm.buy(1000.0, spot_price=2.0)
        self.assertAlmostEqual(fee, 2.5)
        impact = 1000.0 / 51_000.0
        self.assertAlmostEqual(tokens, 997.5 * (1 - impact) / 2.0)
        self.assertAlmostEqual(slip, 997.5 * impact)

    def test_sell_roundtrip_loses_costs_on_flat_price(self):
        cm = CostModel(fee_pct=0.25, reserve_usd=100_000.0)
        tokens, _, _ = cm.buy(1000.0, spot_price=2.0)
        proceeds, _, _ = cm.sell(tokens, spot_price=2.0)
        self.assertLess(proceeds, 1000.0)
        self.assertGreater(proceeds, 900.0)  # sane magnitude, not catastrophic


class TestEngine(unittest.TestCase):
    def test_flat_price_net_below_gross(self):
        candles = candles_from_closes([100.0] * 100)
        targets = [0] * 10 + [1] * 50 + [0] * 40
        result = backtest(candles, targets, CostModel(0.25, 1_000_000.0), 1000.0)
        self.assertAlmostEqual(result.gross.equity[-1], 1000.0, places=6)
        self.assertLess(result.net.equity[-1], 1000.0)
        self.assertGreater(result.cost_drag_usd, 0)
        self.assertTrue(result.verify(candles))

    def test_next_open_fill_no_lookahead(self):
        # Price jumps at candle 5's open; signal set at candle 4 close must
        # fill at the jumped open, not the pre-jump close.
        closes = [100.0] * 5 + [200.0] * 5
        candles = candles_from_closes(closes)
        candles[5].open = 200.0
        targets = [0, 0, 0, 0, 1, 1, 1, 1, 1, 1]
        r = run(candles, targets, CostModel(0.0, float("inf")), 1000.0)
        buys = [t for t in r.trades if t.side == "buy"]
        self.assertEqual(len(buys), 1)
        self.assertEqual(buys[0].index, 5)
        self.assertEqual(buys[0].price, 200.0)
        self.assertAlmostEqual(r.equity[-1], 1000.0)  # bought at 200, still 200

    def test_rising_price_profit_and_win(self):
        closes = [100.0 + i for i in range(50)]
        candles = candles_from_closes(closes)
        targets = [1] * 40 + [0] * 10
        r = run(candles, targets, CostModel(0.0, float("inf")), 1000.0)
        sells = [t for t in r.trades if t.side == "sell"]
        self.assertEqual(len(sells), 1)
        self.assertGreater(sells[0].pnl_usd, 0)
        self.assertGreater(r.equity[-1], 1000.0)


class TestMetrics(unittest.TestCase):
    def test_max_drawdown_known_series(self):
        self.assertAlmostEqual(max_drawdown_pct([100, 120, 90, 130]), 25.0)

    def test_max_drawdown_monotonic_up_is_zero(self):
        self.assertEqual(max_drawdown_pct([1, 2, 3, 4]), 0.0)

    def test_sharpe_none_on_flat(self):
        self.assertIsNone(sharpe_ratio([100.0] * 50, "hour"))

    def test_sharpe_positive_on_steady_growth(self):
        eq = [100.0 * (1.001 ** i) for i in range(100)]
        s = sharpe_ratio(eq, "hour")
        self.assertIsNotNone(s)
        self.assertGreater(s, 0)

    def test_annualized(self):
        self.assertAlmostEqual(annualized_pct(0.10, 365.25), 10.0, places=6)
        self.assertIsNone(annualized_pct(-1.0, 30))


class TestData(unittest.TestCase):
    def _payload(self, rows):
        return {"data": {"attributes": {"ohlcv_list": rows}}}

    def test_parse_reverses_newest_first_and_counts_gaps(self):
        base = 1_700_000_000
        rows = [  # newest first, with candle at +2h missing
            [base + 3 * 3600, 4, 4, 4, 4, 10],
            [base + 1 * 3600, 2, 2, 2, 2, 10],
            [base, 1, 1, 1, 1, 10],
        ]
        series = parse_ohlcv(self._payload(rows), "hour", days=30)
        self.assertEqual(series.closes, [1.0, 2.0, 4.0])
        self.assertEqual(series.gaps, 1)

    def test_parse_empty_raises(self):
        with self.assertRaises(InsufficientData):
            parse_ohlcv(self._payload([]), "hour", days=30)

    def test_require_candles_refuses_short_series(self):
        base = 1_700_000_000
        rows = [[base + i * 3600, 1, 1, 1, 1, 10] for i in range(10)]
        series = parse_ohlcv(self._payload(rows), "hour", days=30)
        with self.assertRaises(InsufficientData):
            require_candles(series, 58, "strategy 'ma-cross'")

    def test_window_slicing(self):
        base = 1_700_000_000
        rows = [[base + i * 86400, 1, 1, 1, 1, 10] for i in range(60)]
        series = parse_ohlcv(self._payload(rows), "day", days=30)
        self.assertEqual(len(series.candles), 31)


if __name__ == "__main__":
    unittest.main()
