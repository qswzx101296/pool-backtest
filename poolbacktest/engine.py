"""Backtest engine with an explicit DEX cost model.

Simulation rules (paper trading only — no wallet, no real orders):

- Long-only spot on the pool's base token, priced in USD by the pool's
  OHLCV closes. No leverage, no shorting.
- Signals are computed at candle close and filled at the NEXT candle's
  open, so the strategy never trades on information from the future.
- Each entry invests a fixed notional (`trade_size_usd`, default $1,000),
  capped by available cash. Starting capital defaults to the trade size.
- Costs, charged on every fill:
    * Swap fee: `fee_pct` of notional (default 0.25%; Raydium fee tiers
      vary by pool — set --fee-pct to match the pool you are studying).
    * Slippage / price impact from constant-product pool mechanics.
      A pool with total reserve R (USD, both sides) holds ~R/2 on the
      quote side. Swapping notional S against x*y=k loses the fraction

          impact = S / (R/2 + S)

      of spot value (tokens received are worth S*(R/2)/(R/2+S) at spot).
      Buys therefore receive (1 - impact) of the spot token amount and
      sells receive (1 - impact) of spot proceeds. Impact is capped at
      50% and trades larger than 10% of reserve raise a warning.
      Reserve is the pool's current `reserve_in_usd` snapshot (the API
      exposes no reserve history), held constant over the window — a
      stated limitation, not hidden.
- The engine runs twice internally: gross (zero costs) and net (full
  costs), so cost drag is measured, not guessed.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .data import Candle

IMPACT_CAP = 0.50
LARGE_TRADE_RESERVE_FRACTION = 0.10


def price_impact(notional_usd: float, reserve_usd: float) -> float:
    """Constant-product price impact fraction for a swap of `notional_usd`."""
    if reserve_usd <= 0 or notional_usd <= 0:
        return IMPACT_CAP if notional_usd > 0 else 0.0
    return min(IMPACT_CAP, notional_usd / (reserve_usd / 2.0 + notional_usd))


@dataclass
class CostModel:
    fee_pct: float = 0.25
    reserve_usd: float = 0.0  # 0 = unknown -> slippage treated as cap, warned

    def buy(self, notional: float, spot_price: float) -> tuple[float, float, float]:
        """Return (tokens_received, fee_usd, slippage_usd) for a buy."""
        fee = notional * self.fee_pct / 100.0
        impact = price_impact(notional, self.reserve_usd)
        spendable = notional - fee
        tokens = spendable * (1 - impact) / spot_price
        slippage = spendable * impact
        return tokens, fee, slippage

    def sell(self, tokens: float, spot_price: float) -> tuple[float, float, float]:
        """Return (usd_received, fee_usd, slippage_usd) for a sell."""
        gross_value = tokens * spot_price
        impact = price_impact(gross_value, self.reserve_usd)
        after_impact = gross_value * (1 - impact)
        fee = after_impact * self.fee_pct / 100.0
        return after_impact - fee, fee, gross_value * impact


ZERO_COSTS = CostModel(fee_pct=0.0, reserve_usd=float("inf"))


@dataclass
class Trade:
    side: str  # "buy" | "sell"
    index: int  # candle index of the fill
    when: str
    price: float
    notional_usd: float
    fee_usd: float
    slippage_usd: float
    tokens: float
    pnl_usd: float | None = None  # set on sells (vs. entry cost basis)


@dataclass
class RunResult:
    equity: list[float]  # marked at each candle close
    trades: list[Trade] = field(default_factory=list)
    fees_paid: float = 0.0
    slippage_paid: float = 0.0
    final_cash: float = 0.0
    final_tokens: float = 0.0
    exposure: float = 0.0  # fraction of candles holding a position
    warnings: list[str] = field(default_factory=list)


def run(candles: list[Candle], targets: list[int], costs: CostModel,
        trade_size_usd: float = 1000.0, starting_capital: float | None = None) -> RunResult:
    """Simulate target positions with next-open fills."""
    capital = starting_capital if starting_capital is not None else trade_size_usd
    cash = capital
    tokens = 0.0
    cost_basis = 0.0  # USD spent on the open position (incl. entry costs)
    result = RunResult(equity=[])
    held = 0
    warned_large = False
    for i, candle in enumerate(candles):
        # Fill yesterday's signal at this candle's open.
        if i > 0:
            want = targets[i - 1]
            if want == 1 and tokens == 0.0 and cash > 0:
                notional = min(trade_size_usd, cash)
                if (costs.reserve_usd and costs.reserve_usd != float("inf")
                        and notional > LARGE_TRADE_RESERVE_FRACTION * costs.reserve_usd
                        and not warned_large):
                    result.warnings.append(
                        f"Trade size ${notional:,.0f} exceeds 10% of pool reserve "
                        f"(${costs.reserve_usd:,.0f}); price impact dominates results."
                    )
                    warned_large = True
                got, fee, slip = costs.buy(notional, candle.open)
                cash -= notional
                tokens = got
                cost_basis = notional
                result.fees_paid += fee
                result.slippage_paid += slip
                result.trades.append(Trade("buy", i, candle.when, candle.open,
                                           notional, fee, slip, got))
            elif want == 0 and tokens > 0:
                proceeds, fee, slip = costs.sell(tokens, candle.open)
                pnl = proceeds - cost_basis
                result.fees_paid += fee
                result.slippage_paid += slip
                result.trades.append(Trade("sell", i, candle.when, candle.open,
                                           proceeds, fee, slip, tokens, pnl_usd=pnl))
                cash += proceeds
                tokens = 0.0
                cost_basis = 0.0
        if tokens > 0:
            held += 1
        result.equity.append(cash + tokens * candle.close)
    result.final_cash = cash
    result.final_tokens = tokens
    result.exposure = held / len(candles) if candles else 0.0
    return result


@dataclass
class BacktestResult:
    net: RunResult
    gross: RunResult
    starting_capital: float

    @property
    def cost_drag_usd(self) -> float:
        return self.gross.equity[-1] - self.net.equity[-1]

    def verify(self, candles: list[Candle]) -> bool:
        """Sanity: final equity must equal cash + tokens marked at last close."""
        last = candles[-1].close
        for r in (self.net, self.gross):
            expect = r.final_cash + r.final_tokens * last
            if abs(expect - r.equity[-1]) > 1e-6 * max(1.0, abs(expect)):
                return False
        return True


def backtest(candles: list[Candle], targets: list[int], costs: CostModel,
             trade_size_usd: float = 1000.0) -> BacktestResult:
    net = run(candles, targets, costs, trade_size_usd)
    gross = run(candles, targets, ZERO_COSTS, trade_size_usd)
    return BacktestResult(net=net, gross=gross, starting_capital=trade_size_usd)
