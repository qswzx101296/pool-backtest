#!/usr/bin/env python3
"""Render example outputs as styled 1920x1080 screenshots."""

import re
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
EX = ROOT / "examples"
OUT = ROOT / "screenshots"
OUT.mkdir(exist_ok=True)

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FMB = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
BG = (11, 14, 26); PANEL = (17, 22, 40); TXT = (235, 240, 250); MUT = (150, 160, 185)
TEAL = (45, 212, 191); PURP = (167, 139, 250); AMBER = (251, 191, 36)
RED = (248, 113, 113); GREEN = (52, 211, 153)
W, H = 1920, 1080
MX, MY = 110, 70


def font(p, s):
    return ImageFont.truetype(p, s)


def clean(s):
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    return s.replace("`", "")


def new_card(command_line):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([MX - 40, MY - 40, W - MX + 40, H - MY + 40], 20,
                        fill=PANEL, outline=(38, 46, 74), width=2)
    for i, c in enumerate([RED, AMBER, GREEN]):
        d.ellipse([MX + i * 34, MY - 18, MX + i * 34 + 18, MY], fill=c)
    d.text((MX + 130, MY - 22), command_line, font=font(FM, 24), fill=MUT)
    return im, d


def num_color(text):
    if re.search(r"-\d", text) and "%" in text:
        return RED
    if re.search(r"\+\d", text) and "%" in text:
        return GREEN
    return TXT


def _reorder(lines):
    """Move the Results section up so screenshots lead with the numbers."""
    head, sections, current = [], {}, None
    for ln in lines:
        if ln.startswith("## "):
            current = ln[3:].strip()
            sections[current] = [ln]
        elif current is None:
            head.append(ln)
        else:
            sections[current].append(ln)
    order = ["Results", "Strategy & cost model", "Pool", "Trades (net run)"]
    out = list(head)
    for name in order:
        out.extend(sections.pop(name, []))
    for rest in sections.values():
        out.extend(rest)
    return out


def render_report(md_name, out_name, command_line, max_lines=26):
    lines = _reorder((EX / md_name).read_text(encoding="utf-8").splitlines())
    im, d = new_card(command_line)
    y = MY + 40
    shown = 0
    for raw in lines:
        if shown >= max_lines or y > H - MY - 30:
            break
        s = raw.rstrip()
        if not s:
            y += 12
            continue
        if s.startswith("!["):
            continue
        if s.startswith("# "):
            d.text((MX, y), clean(s[2:])[:64], font=font(FB, 38), fill=TXT)
            y += 54; shown += 1; continue
        if s.startswith("## "):
            d.text((MX, y), clean(s[3:]), font=font(FB, 29), fill=TEAL)
            y += 44; shown += 1; continue
        if s.startswith("|"):
            if set(s.replace("|", "").strip()) <= set("-: "):
                continue
            cells = [clean(c.strip()) for c in s.strip("|").split("|")]
            if len(cells) == 2:  # key-value table
                d.text((MX, y), cells[0][:44], font=font(FMB, 22), fill=TXT)
                d.text((MX + 640, y), cells[1][:58], font=font(FM, 22),
                       fill=num_color(cells[1]))
            else:  # leaderboard: shrink to fit
                x = MX
                widths = [46, 330, 150, 170, 150, 170, 130, 120, 110, 150]
                for j, c in enumerate(cells):
                    w = widths[j] if j < len(widths) else 150
                    f = font(FMB, 21) if j in (0, 1) else font(FM, 21)
                    col = TXT if j < 2 else num_color(c)
                    while c and d.textlength(c, font=f) > w - 8:
                        c = c[:-2].rstrip() + "…"
                    d.text((x, y), c, font=f, fill=col)
                    x += w
            y += 33; shown += 1; continue
        text = clean(s)
        col = TXT
        if text.startswith("Verdict:"):
            col = PURP
        elif text.startswith("Survivorship bias"):
            col = AMBER
        elif text.startswith("Generated") or text.startswith("Data provided"):
            col = MUT
        wrapped = textwrap.wrap(text, width=104)
        for wl in wrapped[:3]:
            if shown >= max_lines or y > H - MY - 30:
                break
            d.text((MX + (18 if text.startswith("- ") else 0), y), wl,
                   font=font(FR, 22), fill=col)
            y += 33; shown += 1
    im.save(OUT / out_name)
    print("wrote", out_name)


def render_chart_card(png_name, out_name, command_line, caption):
    im, d = new_card(command_line)
    chart = Image.open(EX / png_name).convert("RGB")
    y = MY + 60
    max_h = H - MY - 100 - y
    cw = W - 2 * MX
    ch = int(chart.height * cw / chart.width)
    if ch > max_h:
        ch = max_h
        cw = int(chart.width * ch / chart.height)
    chart = chart.resize((cw, ch), Image.LANCZOS)
    im.paste(chart, (MX + (W - 2 * MX - cw) // 2, y))
    d.text((MX, y + ch + 24), caption, font=font(FR, 23), fill=MUT)
    im.save(OUT / out_name)
    print("wrote", out_name)


if __name__ == "__main__":
    render_report("backtest-ray-usdc-ma-cross-30d.md", "backtest-ray.png",
                  "$ python3 -m poolbacktest backtest --token 4k3D...X6R --days 30")
    render_chart_card("backtest-claudia-sol-ma-cross-30d.png", "equity-chart.png",
                      "$ python3 -m poolbacktest backtest Fe7b...TohFr --days 30",
                      "Net vs gross equity, buy-and-hold benchmark, buy/sell markers, drawdown — "
                      "the strategy missed the spike and paid $50.35 in modeled costs.")
    render_report("scan-ma-cross-30d.md", "scan-leaderboard.png",
                  "$ python3 -m poolbacktest scan --days 30", max_lines=30)
    render_report("backtest-claudia-sol-ma-cross-30d.md", "backtest-claudia.png",
                  "$ python3 -m poolbacktest backtest Fe7b...TohFr --strategy ma-cross")
