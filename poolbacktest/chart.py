"""Equity-curve PNG rendering with PIL (dark theme).

Top panel: net equity (teal), gross equity before costs (muted), and a
buy-and-hold curve normalized to the same starting capital (purple).
Buy/sell fills are marked with triangles. Bottom panel: drawdown %.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .data import Series
from .engine import BacktestResult
from .metrics import Metrics, drawdown_series, fmt_pct

BG = (11, 14, 26)
PANEL = (17, 22, 40)
GRID = (38, 46, 74)
TXT = (235, 240, 250)
MUT = (150, 160, 185)
TEAL = (45, 212, 191)
PURP = (167, 139, 250)
AMBER = (251, 191, 36)
RED = (248, 113, 113)
GREEN = (52, 211, 153)

_FONT_DIRS = ["/usr/share/fonts/truetype/dejavu"]


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for d in _FONT_DIRS:
        p = Path(d) / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def _scale(vals: list[float], lo_px: float, hi_px: float, pad: float = 0.06):
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or (abs(hi) * 0.1 or 1.0)
    lo -= span * pad
    hi += span * pad
    return lambda v: hi_px - (v - lo) / (hi - lo) * (hi_px - lo_px), lo, hi


def render_equity_png(path: str | Path, title: str, subtitle: str,
                      result: BacktestResult, series: Series, m: Metrics,
                      width: int = 1600, height: int = 1000) -> Path:
    im = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(im)
    fb = _font("DejaVuSans-Bold.ttf", 34)
    fs = _font("DejaVuSans.ttf", 22)
    fsm = _font("DejaVuSansMono.ttf", 20)
    faxis = _font("DejaVuSansMono.ttf", 18)

    d.text((48, 36), title, font=fb, fill=TXT)
    d.text((48, 84), subtitle, font=fs, fill=MUT)
    headline = (f"net {fmt_pct(m.net_return_pct)}   buy&hold {fmt_pct(m.buy_hold_pct)}   "
                f"max DD -{m.max_drawdown_pct:.2f}%   trades {m.closed_trades}   "
                f"cost drag ${m.cost_drag_usd:,.2f}")
    d.text((48, 118), headline, font=fsm, fill=TEAL)

    left, right = 120, width - 48
    eq_top, eq_bot = 180, 640
    dd_top, dd_bot = 700, 900
    d.rounded_rectangle([left - 16, eq_top - 16, right + 16, eq_bot + 16], 12,
                        fill=PANEL, outline=GRID, width=2)
    d.rounded_rectangle([left - 16, dd_top - 16, right + 16, dd_bot + 16], 12,
                        fill=PANEL, outline=GRID, width=2)

    closes = series.closes
    bh = [result.starting_capital * c / closes[0] for c in closes]
    net = result.net.equity
    gross = result.gross.equity
    n = len(net)
    ymap, lo, hi = _scale(net + gross + bh, eq_top, eq_bot)

    def x(i: int) -> float:
        return left + (right - left) * (i / max(1, n - 1))

    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        gy = eq_top + (eq_bot - eq_top) * frac
        d.line([left, gy, right, gy], fill=GRID, width=1)
        val = hi - (hi - lo) * frac
        d.text((left - 108, gy - 10), f"${val:,.0f}", font=faxis, fill=MUT)

    def plot(vals: list[float], color, w: int):
        pts = [(x(i), ymap(v)) for i, v in enumerate(vals)]
        if len(pts) > 1:
            d.line(pts, fill=color, width=w)

    plot(bh, PURP, 2)
    plot(gross, MUT, 2)
    plot(net, TEAL, 3)

    for t in result.net.trades:
        tx, ty = x(t.index), ymap(net[t.index])
        if t.side == "buy":
            d.polygon([(tx, ty - 14), (tx - 7, ty + 2), (tx + 7, ty + 2)], fill=GREEN)
        else:
            d.polygon([(tx, ty + 14), (tx - 7, ty - 2), (tx + 7, ty - 2)], fill=RED)

    lx = left + 8
    for label, color in [("net equity", TEAL), ("gross (no costs)", MUT),
                         ("buy & hold", PURP), ("buy ▲", GREEN), ("sell ▼", RED)]:
        d.rectangle([lx, eq_top + 8, lx + 22, eq_top + 20], fill=color)
        d.text((lx + 30, eq_top + 2), label, font=faxis, fill=TXT)
        lx += 30 + int(d.textlength(label, font=faxis)) + 26

    dd = drawdown_series(net)
    ddmap, ddlo, _ = _scale(dd + [0.0], dd_top, dd_bot, pad=0.02)
    zero_y = ddmap(0.0)
    pts = [(x(i), ddmap(v)) for i, v in enumerate(dd)]
    if len(pts) > 1:
        d.polygon([(left, zero_y)] + pts + [(right, zero_y)], fill=(80, 32, 40))
        d.line(pts, fill=RED, width=2)
    d.text((left - 108, dd_top - 2), "0%", font=faxis, fill=MUT)
    d.text((left - 108, dd_bot - 20), f"{ddlo:.1f}%", font=faxis, fill=MUT)
    d.text((left + 8, dd_top + 4), "drawdown (net)", font=faxis, fill=TXT)

    fy = height - 44
    attr = "PoolBacktest · paper trading only · Data provided by CoinGecko"
    d.text((48, fy), attr, font=faxis, fill=MUT)
    first_x = 48 + d.textlength(attr, font=faxis) + 36
    d.text((first_x, fy), series.first_when, font=faxis, fill=MUT)
    mid = f"{n} {series.timeframe} candles"
    mid_x = first_x + d.textlength(series.first_when, font=faxis) + 36
    d.text((mid_x, fy), mid, font=faxis, fill=MUT)
    last = series.last_when
    d.text((right - d.textlength(last, font=faxis), fy), last, font=faxis, fill=MUT)

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
    return path
