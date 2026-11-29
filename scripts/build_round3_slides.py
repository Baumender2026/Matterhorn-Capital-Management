"""Build report/round3-slides.html (the Round 3 deck) from the Round 2 deck, report/round2-slides.html.

Keeps the head, the runtime, the cover and closing artwork, the team slide and the closing script of the Round 2
deck byte for byte, and rebuilds every other slide from the markup of the Round 2 slide type it reuses (same style
strings), filled with the Round 3 content. Numbers: the Round 3 report (report/round3-strategies.dc.html and
report/pdf/Matterhorn_Round3_Strategies_v2.pdf) and its data files. The deck source is generated: edit this script,
not the HTML, then re-export report/pdf/Matterhorn_Round3_Slides.pdf (http + Playwright, as for the Round 2 deck).

Run from the repo root:  python -I scripts/build_round3_slides.py
"""
import csv
import html
import json
import math
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path.cwd()
DECK = REPO / "report" / "round3-slides.html"
OLD = REPO / "report" / "round2-slides.html"
PERF = REPO / "report" / "figures" / "round3-round2_performance.json"
BACKTEST = REPO / "Round 3 AMC" / "Quant" / "Strategy" / "r3_backtest.csv"

src = OLD.read_text(encoding="utf-8")          # always start from the untouched Round 2 deck
head, rest = src.split("<section ", 1)
rest = "<section " + rest
body, tail = rest.rsplit("</section>", 1)
tail = "</section>" + tail                       # "</section>\n\n</x-import>..." -> keep everything after the last section
tail = tail[len("</section>"):]
old_sections = {re.search(r'data-label="([^"]+)"', s).group(1): s
                for s in re.findall(r"<section .*?</section>", rest, flags=re.S)}

MONO = "font-family:'Geist Mono',monospace;"
LOGO = '<svg width="28" height="28" viewBox="0 0 32 32"><path d="M2.94 25.24A16 16 0 1 1 29.06 25.24L16 12.18ZM16 12.18V32A16 16 0 0 0 26.54 28.04Z" fill="#111111"></path></svg>'
SUB = '<sub style="font-size:75%;line-height:0;">{}</sub>'


def note(s):
    return html.escape(s, quote=True)


def section(label, gap, notes, parts, skip=False):
    sk = " data-deck-skip" if skip else ""
    return (f'<section data-label="{label}"{sk} data-screen-label="{label}" data-speaker-notes="{note(notes)}" '
            f"style=\"background:#ffffff;color:#111111;font-family:'Geist',sans-serif;padding:80px 112px 56px;display:flex;flex-direction:column;gap:{gap}px;\">\n"
            + "\n".join(parts) + "\n</section>")


def header(kicker, title, sub=None):
    out = ['  <div style="display:flex;flex-direction:column;gap:20px;">',
           f"    <span style=\"{MONO}font-size:24px;letter-spacing:0.72px;text-transform:uppercase;color:#615e5b;\">{kicker}</span>",
           f'    <h2 style="margin:0;font-size:80px;line-height:1.05;font-weight:500;letter-spacing:-2.4px;">{title}</h2>']
    if sub:
        out.append(f'    <span style="font-size:26px;line-height:1.4;color:#615e5b;">{sub}</span>')
    out.append("  </div>")
    return "\n".join(out)


def header_appendix(kicker, title):
    return ('  <div style="display:flex;flex-direction:column;gap:16px;">\n'
            f"    <span style=\"{MONO}font-size:24px;letter-spacing:0.72px;text-transform:uppercase;color:#615e5b;\">{kicker}</span>\n"
            f'    <h2 style="margin:0;font-size:64px;line-height:1.05;font-weight:500;letter-spacing:-1.9px;">{title}</h2>\n'
            "  </div>")


def source(text):
    return f'  <span style="font-size:24px;line-height:1.4;color:#615e5b;">{text}</span>'


def footer(n, auto=False):
    mt = "margin-top:auto;" if auto else ""
    return (f"  <div style=\"{mt}display:flex;justify-content:space-between;align-items:center;{MONO}font-size:24px;color:#615e5b;\">"
            f'<span style="display:flex;align-items:center;gap:14px;">{LOGO}Matterhorn Capital Management</span><span>{n:02d}</span></div>')


def takeaways(title, items):
    out = ['    <div style="display:flex;flex-direction:column;">',
           f"      <span style=\"{MONO}font-size:24px;letter-spacing:0.72px;text-transform:uppercase;color:#615e5b;padding-bottom:20px;\">{title}</span>"]
    for i, (t, d) in enumerate(items):
        if i == 0:
            b = "border-top:1.5px solid #111111;"
        elif i == len(items) - 1:
            b = "border-top:1px solid #d8d3cc;border-bottom:1px solid #d8d3cc;"
        else:
            b = "border-top:1px solid #d8d3cc;"
        out.append(f'      <div style="display:flex;flex-direction:column;gap:10px;padding:28px 0;{b}">'
                   f'<span style="font-size:32px;font-weight:500;letter-spacing:-0.4px;">{t}</span>'
                   f'<span style="font-size:26px;line-height:1.4;color:#615e5b;">{d}</span></div>')
    out.append("    </div>")
    return "\n".join(out)


def tile88(label, value, sub, min_h=False):
    mh = "min-height:64.8px;" if min_h else ""
    return ('<div style="background:#f3efeb;border-radius:32px;padding:44px 48px;display:flex;flex-direction:column;justify-content:space-between;gap:16px;">'
            f'<span style="font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#111111;">{label}</span>'
            f"<div style=\"display:flex;flex-direction:column;gap:8px;\"><span style=\"{MONO}font-size:88px;font-weight:500;line-height:1;letter-spacing:-1.8px;\">{value}</span>"
            f'<span style="font-size:24px;line-height:1.35;color:#615e5b;{mh}">{sub}</span></div></div>')


def tile64(label, value, sub, dark=False):
    if dark:
        return ('<div style="background:#111111;color:#ffffff;border-radius:32px;padding:30px 40px;display:flex;flex-direction:column;justify-content:space-between;gap:16px;">'
                f'<span style="font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#ffffff;">{label}</span>'
                f"<div style=\"display:flex;flex-direction:column;gap:8px;\"><span style=\"{MONO}font-size:64px;font-weight:500;line-height:1;letter-spacing:-1.2px;\">{value}</span>"
                f'<span style="font-size:24px;line-height:1.35;color:rgba(255,255,255,0.75);">{sub}</span></div></div>')
    return ('<div style="background:#f3efeb;border-radius:32px;padding:30px 40px;display:flex;flex-direction:column;justify-content:space-between;gap:16px;">'
            f'<span style="font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#111111;">{label}</span>'
            f"<div style=\"display:flex;flex-direction:column;gap:8px;\"><span style=\"{MONO}font-size:64px;font-weight:500;line-height:1;letter-spacing:-1.2px;\">{value}</span>"
            f'<span style="font-size:24px;line-height:1.35;color:#615e5b;">{sub}</span></div></div>')


def case_column(kicker, title, text):
    return ('<div style="display:flex;flex-direction:column;gap:14px;border-top:1.5px solid #111111;padding-top:22px;min-height:0;">'
            f"<span style=\"{MONO}font-size:24px;letter-spacing:0.72px;text-transform:uppercase;color:#615e5b;\">{kicker}</span>"
            f'<span style="font-size:32px;font-weight:500;letter-spacing:-0.4px;line-height:1.2;">{title}</span>'
            f'<span style="font-size:26px;line-height:1.4;color:#615e5b;">{text}</span></div>')


def case_slide(label, notes, kicker, title, sub, tiles, columns, src_text, n):
    parts = [header(kicker, title, sub),
             '  <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:24px;">',
             *["    " + t for t in tiles],
             "  </div>",
             '  <div style="flex:1;display:grid;grid-template-columns:repeat(3,1fr);gap:48px;min-height:0;">',
             *["    " + case_column(*c) for c in columns],
             "  </div>",
             source(src_text), footer(n)]
    return section(label, 32, notes, parts)


def compare_table(cols, heads, rows):
    """The 'Four stocks' table: a label column and value columns. rows: (label, [cells], kind) kind in mono/text."""
    out = [f'  <div style="flex:1;display:grid;grid-template-columns:{cols};align-content:start;font-size:26px;line-height:1.25;">',
           '    <div style="padding:20px 0 16px;border-bottom:1.5px solid #111111;display:flex;align-items:flex-end;"><span style="font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#615e5b;">'
           + heads[0] + "</span></div>"]
    for top, bottom in heads[1:]:
        out.append('    <div style="padding:20px 24px 16px;border-bottom:1.5px solid #111111;text-align:right;display:flex;flex-direction:column;gap:6px;">'
                   f'<span style="font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#111111;">{top}</span>'
                   f'<span style="font-size:24px;color:#615e5b;">{bottom}</span></div>')
    for i, (lab, cells, kind) in enumerate(rows):
        b = "1.5px solid #111111" if i == len(rows) - 1 else "1px solid #e9eaeb"
        out.append(f'    <div style="padding:12px 0;border-bottom:{b};">{lab}</div>')
        for c in cells:
            if kind == "mono":
                out.append(f"    <div style=\"padding:12px 24px;border-bottom:{b};{MONO}text-align:right;\">{c}</div>")
            else:
                out.append(f'    <div style="padding:12px 24px;border-bottom:{b};text-align:right;">{c}</div>')
    out.append("  </div>")
    return "\n".join(out)


def grey(s):
    return f'<span style="color:#615e5b;">{s}</span>'


def pct(x, d=2, sign=True):
    s = f"{x:+.{d}f}%" if sign else f"{x:.{d}f}%"
    return s.replace("-", "−")


# ------------------------------------------------------------------ data
perf = json.loads(PERF.read_text(encoding="utf-8"))
pos = {p["ticker"]: p for p in perf["positions"]}
nav = perf["nav_series"]

# ------------------------------------------------------------------ slides
S = []
labels = []


def add(sec):
    S.append(sec)


# 01 Cover: the Round 2 cover, with the Round 3 label, title, date and notes
cover = old_sections["01 Cover"]
cover = re.sub(r'data-speaker-notes="[^"]*"', 'data-speaker-notes="' + note(
    "Two tactical sleeves on top of our SAA, inside one 7% tracking-error budget. A quant sleeve, BABQM: 29 Russell 1000 "
    "stocks that are low-beta, profitable and rising, at 12.5% of the NAV. A macro sleeve: a regime rule that reads today's "
    "US economy as stagflation and holds high-grade bonds, BNDX and BND, at 7.5%. The four Round 2 stocks stay, at 2% each. "
    "Priced at the closes of 27 November 2026 and held to 27 December. NAV on 27.11.26: USD 96.8M. Ex-ante tracking error "
    "against the SAA: 2.27%, inside the 7% budget.") + '"', cover, count=1)
for a, b in [("AMC 2026 · Round 2 · Group 3", "AMC 2026 · Round 3 · Group 3"),
             ("Tactical Deviation — Round 2", "Quant and Macro — Round 3"),
             (">12.11.26<", ">01.12.26<")]:
    assert cover.count(a) == 1, a
    cover = cover.replace(a, b)
add(cover)

# 02 Agenda
def agenda_item(num, name, page, first_row):
    b = "border-top:1.5px solid #111111;" if first_row else "border-top:1px solid #d8d3cc;border-bottom:1px solid #d8d3cc;"
    return (f'    <div style="display:grid;grid-template-columns:96px 1fr auto;align-items:baseline;gap:24px;padding:32px 0;{b}">'
            f"<span style=\"{MONO}font-size:32px;\">{num}</span><span style=\"font-size:44px;font-weight:500;letter-spacing:-1px;\">{name}</span>"
            f"<span style=\"{MONO}font-size:24px;color:#615e5b;\">p. {page:02d}</span></div>")


AGENDA_PAGES = {"01": 4, "02": 8, "03": 12, "04": 15}
add(section("02 Agenda", 56,
            "Four parts, in the order of the Round 3 guidelines: the performance of the Round 2 portfolio, the quant strategy "
            "and Checkpoint 1, the macro strategy and Checkpoint 2, and the portfolio as entered in Bloomberg PRTU.",
            [header("00 — Agenda", "What we will cover"),
             '  <div style="flex:1;display:grid;grid-template-columns:1fr 1fr;gap:0 80px;align-content:start;">',
             agenda_item("01", "Performance of Round 2", AGENDA_PAGES["01"], True),
             agenda_item("03", "The macro strategy", AGENDA_PAGES["03"], True),
             agenda_item("02", "The quant strategy", AGENDA_PAGES["02"], False),
             agenda_item("04", "Portfolio description", AGENDA_PAGES["04"], False),
             "  </div>",
             f"  <div style=\"display:flex;justify-content:space-between;align-items:center;{MONO}font-size:24px;color:#615e5b;\">"
             f'<span style="display:flex;align-items:center;gap:14px;">{LOGO}Matterhorn Capital Management</span><span>02</span></div>']))

# 03 Section divider: the Round 2 divider with the new title, line and notes
div = old_sections["03 Section divider"]
div = re.sub(r'data-speaker-notes="[^"]*"', 'data-speaker-notes="' + note(
    "First, the Round 2 portfolio, from the close of Friday 6 November 2026, entered in Bloomberg PRTU on 8 November, to "
    "the close of Friday 27 November 2026: 14 trading days.") + '"', div, count=1)
for a, b in [(">Performance of Round 1<", ">Performance of Round 2<"),
             ("From the close of 16 October to the close of 6 November: 15 trading days.",
              "From the close of 6 November to the close of 27 November: 14 trading days.")]:
    assert div.count(a) == 1, a
    div = div.replace(a, b)
add(div)

K1 = "01 — Performance of Round 2"
m = perf["metrics"]
add(section("04 Round 2 results", 40,
            "The Round 2 portfolio from the close of Friday 6 November 2026, entered in Bloomberg PRTU on 8 November, to the "
            "close of Friday 27 November 2026: 14 trading days. Our own computation, with the method of our website and of the "
            "Round 2 report: closes, equal to Bloomberg's on 6 and 27 November, and dividends reinvested as in PRTU. Return "
            "−1.41%: USD 98.2M → 96.8M. The SAA alone, the NAV of 6 November at the SAA weights of Round 1, held, lost 2.22% at "
            "the same closes: the tactical deviation added 0.81 point. Realised volatility 14.11% (SAA alone 14.13%) and Sharpe "
            "ratio −2.04 (SAA alone −3.09), on returns in excess of the 1-month T-bill (FRED DGS1MO), are annualised from 14 "
            "daily returns, fewer than the 20 our website waits for: indicative only. Maximum drawdown −5.11%, from 09.11.26 to "
            "20.11.26 (SAA alone −5.46%). Realised tracking error 3.95% against the SAA, against 2.50% ex ante. Ex ante on 6 "
            "November: volatility 8.69% (SAA 8.40%), 1-month 5% VaR 4.13% (SAA 3.99%).",
            [header(K1, "Round 2: the results"),
             '  <div style="flex:1;display:grid;grid-template-columns:repeat(3,1fr);grid-template-rows:1fr 1fr;gap:24px;">',
             "    " + tile88("Return", pct(m["total_return"] * 100), "USD 98.2M → 96.8M"),
             "    " + tile88("Realised volatility", pct(m["realised_vol"] * 100, sign=False), "14 daily returns · ex ante 8.69%"),
             "    " + tile88("Sharpe Ratio", f"{m['sharpe']:.2f}".replace("-", "−"), "14 daily returns · 1-month T-bill"),
             "    " + tile88("Maximum drawdown", pct(m["max_drawdown"] * 100), "09.11.26 → 20.11.26"),
             "    " + tile88("SAA alone", pct(perf["saa"]["total_return"] * 100), "Same closes · deviation +0.81 points"),
             "    " + tile88("Tracking error", pct(perf["active"]["realised_te"] * 100, sign=False), "Realised, vs the SAA · ex ante 2.50%"),
             "  </div>",
             source("Source: Round 3 report, page 9. 06.11.26–27.11.26; realised figures from 14 daily returns, indicative only."),
             footer(4)]))

# 05 NAV chart: portfolio (solid) against the SAA alone (dashed), viewBox 40 20 490 185 as in Round 2
vals = [p["index"] for p in nav] + [p["saa_index"] for p in nav]
lo, hi = min(vals), max(vals)
pad = 0.1 * (hi - lo)
lo, hi = lo - pad, hi + pad
ny = lambda v: 20 + 185 * (hi - v) / (hi - lo)
nx = lambda i: 40 + 490 * i / (len(nav) - 1)
pts_p = " ".join(f"{nx(i):.1f},{ny(p['index']):.1f}" for i, p in enumerate(nav))
pts_s = " ".join(f"{nx(i):.1f},{ny(p['saa_index']):.1f}" for i, p in enumerate(nav))
grid = []
for g in (100, 98, 96):
    top = (ny(g) - 20) / 185 * 100
    grid.append(f'      <div style="position:absolute;left:0;right:0;top:{top:.2f}%;border-top:1.5px solid #d8d3cc;">'
                f"<span style=\"position:absolute;left:-110px;top:-15px;{MONO}font-size:24px;color:#615e5b;\">{g:.1f}</span></div>")
dates = [p["date"] for p in nav]
xl = []
for d in ("2026-11-06", "2026-11-13", "2026-11-20", "2026-11-27"):
    i = dates.index(d)
    xl.append(f'<span style="position:absolute;left:{100 * i / (len(nav) - 1):.2f}%;transform:translateX(-50%);">{d[8:10]}.{d[5:7]}</span>')
end_p = nav[-1]["index"]
chart_nav = "\n".join([
    '  <div style="flex:1;display:grid;grid-template-columns:2fr 1fr;gap:56px;min-height:0;">',
    '    <div style="background:#f3efeb;border-radius:32px;padding:44px 56px 40px;display:flex;flex-direction:column;gap:28px;min-height:0;">',
    '      <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:40px;">',
    f"        <div style=\"display:flex;flex-direction:column;gap:10px;\"><span style=\"font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#111111;\">NAV · index 6 November = 100</span><span style=\"{MONO}font-size:64px;font-weight:500;line-height:1;\">{end_p:.2f}</span></div>",
    '        <div style="display:flex;gap:40px;font-size:24px;color:#615e5b;">',
    '          <span style="display:flex;align-items:center;gap:12px;"><span style="width:32px;height:3px;background:#111111;"></span>Round 2 portfolio</span>',
    '          <span style="display:flex;align-items:center;gap:12px;"><span style="width:32px;height:0;border-top:3px dashed #888888;"></span>SAA alone</span>',
    "        </div>",
    "      </div>",
    '      <div style="flex:1;position:relative;margin-left:110px;margin-right:40px;margin-bottom:40px;">',
    *grid,
    '        <svg viewBox="40 20 490 185" preserveAspectRatio="none" style="position:absolute;inset:0;width:100%;height:100%;overflow:visible;">',
    f'          <polyline points="{pts_s}" fill="none" stroke="#888888" stroke-width="2.5" stroke-dasharray="8 6" stroke-linejoin="round" vector-effect="non-scaling-stroke"></polyline>',
    f'          <polyline points="{pts_p}" fill="none" stroke="#111111" stroke-width="3.5" stroke-linejoin="round" vector-effect="non-scaling-stroke"></polyline>',
    "        </svg>",
    f"        <div style=\"position:absolute;left:0;right:0;bottom:-46px;height:30px;{MONO}font-size:24px;color:#615e5b;\">{''.join(xl)}</div>",
    "      </div>",
    "    </div>",
    takeaways("Takeaways", [("+0.81 point vs the SAA", "−1.41% for the portfolio, −2.22% for the SAA alone, at the same closes."),
                            ("Both fell about 5%", "Between 9 and 20 November; part of it came back in the last week."),
                            ("Volatility above ex ante", "Realised 14.1% on 14 daily returns, against the ex-ante 8.7%.")]),
    "  </div>"])
add(section("05 NAV against the SAA", 40,
            "NAV of the fund, index 6 November = 100, against the SAA alone: the NAV of 6 November at the SAA weights of Round 1, "
            "held, at the same closes. The portfolio ends at 98.59, the SAA alone at 97.78: the tactical deviation added 0.81 "
            "point. Both portfolios fell about 5% between 9 and 20 November and recovered part of it in the last week. Realised "
            "volatility, 14.1% for both, was far above the ex-ante 8.7% in a month of market stress (our outlook: VIX 27.5 on 26 "
            "November). Over 14 daily returns these figures, the Sharpe ratio of −2.04 included, say little about skill.",
            [header(K1, "NAV of the fund since 6 November"), chart_nav,
             source("Source: Round 3 report, page 9. Closes; dividends reinvested, as in Bloomberg PRTU. SAA alone: the NAV of 6 November at the SAA weights."),
             footer(5)]))

# 06 Contribution by position (axis ±1.0%, as in Round 2)
order = sorted(pos.values(), key=lambda p: -p["contribution"])
rows = []
for p in order:
    c = p["contribution"] * 100
    w = abs(c) / 1.0 * 50
    lab = pct(c)
    base = ('<div style="position:absolute;left:0;top:0;bottom:0;border-left:1.5px solid #d8d3cc;"></div>'
            '<div style="position:absolute;right:0;top:0;bottom:0;border-left:1.5px solid #d8d3cc;"></div>'
            '<div style="position:absolute;left:50%;top:0;bottom:0;border-left:2px solid #111111;"></div>')
    if c >= 0:
        bar = (f'<div style="position:absolute;left:50.00%;width:{w:.2f}%;top:14px;bottom:14px;background:#111111;border-radius:0 6px 6px 0;"></div>'
               f"<span style=\"position:absolute;left:calc({50 + w:.2f}% + 14px);top:50%;transform:translateY(-50%);{MONO}font-size:24px;background:#f3efeb;padding:0 6px;\">{lab}</span>")
    else:
        bar = (f'<div style="position:absolute;left:{50 - w:.2f}%;width:{w:.2f}%;top:14px;bottom:14px;background:#888888;border-radius:6px 0 0 6px;"></div>'
               f"<span style=\"position:absolute;right:calc({50 + w:.2f}% + 14px);top:50%;transform:translateY(-50%);{MONO}font-size:24px;color:#615e5b;background:#f3efeb;padding:0 6px;\">{lab}</span>")
    rows.append(f'        <div style="flex:1;display:grid;grid-template-columns:110px 1fr;gap:24px;align-items:stretch;">'
                f"<span style=\"{MONO}font-size:24px;font-weight:500;display:flex;align-items:center;\">{p['ticker']}</span>"
                f'<div style="position:relative;">{base}{bar}</div></div>')
chart_contr = "\n".join([
    '  <div style="flex:1;display:grid;grid-template-columns:2fr 1fr;gap:56px;min-height:0;">',
    '    <div style="background:#f3efeb;border-radius:32px;padding:44px 56px 40px;display:flex;flex-direction:column;gap:20px;min-height:0;">',
    '      <span style="font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#111111;">Contribution to the return, by position</span>',
    '      <div style="flex:1;display:flex;flex-direction:column;min-height:0;">',
    *rows,
    "      </div>",
    f"      <div style=\"display:grid;grid-template-columns:110px 1fr;gap:24px;\"><span></span><div style=\"position:relative;height:30px;{MONO}font-size:24px;color:#615e5b;\"><span style=\"position:absolute;left:0%;transform:translateX(-50%);\">−1.0%</span><span style=\"position:absolute;left:50%;transform:translateX(-50%);\">0</span><span style=\"position:absolute;left:100%;transform:translateX(-50%);\">+1.0%</span></div></div>",
    "    </div>",
    takeaways("By sleeve", [("SAA ETFs −1.74%", "78.04% of the NAV. Gold −0.89 point, commodities −0.42."),
                            ("Round 2 stocks +0.32%", "21.95% of the NAV. Darden +0.49 point, NVIDIA −0.35."),
                            ("Against the SAA +0.81", "Stocks +0.32; SAA losses we did not hold +0.49, mostly gold.")]),
    "  </div>"])
add(section("06 Contribution by position", 40,
            "Contribution to the return, by position. Real assets explain the loss: gold (GLD) fell 10.2% and cost 0.89 point, "
            "commodities (BCI) fell 4.3% and cost 0.42 point. NVIDIA fell 19.4% and cost 0.35 point, the three equity ETFs 0.33 "
            "point together, and the bond ETFs were nearly flat (−0.09 point). Darden was the best position (+7.5%, +0.49 point), "
            "then PepsiCo (+2.3%, +0.18 point); AbbVie was flat. By sleeve: the SAA ETFs, 78.04% of the NAV, returned −2.22% and "
            "contributed −1.74 points; the Round 2 stocks, 21.95%, returned +1.48% and contributed +0.32. Against the SAA alone, "
            "Darden and PepsiCo added 0.67 point and NVIDIA took away 0.35, so the stocks added 0.32 net; holding less of the "
            "SAA ETFs saved another 0.49 point, 0.25 of it in gold.",
            [header(K1, "Which positions are behind the result"), chart_contr,
             source("Source: Round 3 report, page 10. Contribution = change in the value of the position / NAV on 6 November."),
             footer(6)]))

# 07 The Round 2 stocks: the 'Four stocks' table
def mos(t):
    return {"NVDA": "+25.1% → +55.2%", "PEP": "+13.3% → +10.7%", "ABBV": "+21.4% → +21.2%", "DRI": "+16.3% → +8.2%"}[t]


T4 = ["NVDA", "PEP", "ABBV", "DRI"]
tbl = compare_table("1.5fr repeat(4,1fr)", ["Stock", ("NVDA", "NVIDIA"), ("PEP", "PepsiCo"), ("ABBV", "AbbVie"), ("DRI", "Darden")], [
    ("Catalyst date", ["17 Nov", "Late 2026<br>" + grey("coming months"), "By 30 Nov<br>" + grey("about 3 Dec"), "18 Dec"], "text"),
    ("Occurred?", ["Yes, beat the guide", "Not yet", "Rinvoq approved", "Not yet"], "text"),
    ("Price 06.11 → 27.11, USD", [f"{pos[t]['price_start']:.2f} → {pos[t]['price_now']:.2f}" for t in T4], "mono"),
    ("Return", [pct(pos[t]["return"] * 100) for t in T4], "mono"),
    ("Contribution", [pct(pos[t]["contribution"] * 100) for t in T4], "mono"),
    ("Margin of safety, 06.11 → 27.11", [mos(t) for t in T4], "mono"),
    ("Weight 27.11, before the trade", [pct(pos[t]["weight_now"] * 100, 1, sign=False) for t in T4], "mono"),
    ("Trade to 2% of the NAV, shares", ["+3,250", "−40,671", "−12,960", "−20,389"], "mono"),
])
add(section("07 Round 2 stocks", 40,
            "All four stocks stay, at 2% of the NAV each: 8% together, from 22.6% at the prices of 27 November. The cut frees "
            "capital and tracking error for the two new strategies; each position keeps a catalyst still ahead or a valuation "
            "gap that remains. NVIDIA: the catalyst came and beat, revenue USD 115.8bn against the 108bn guide and a Q4 guide of "
            "USD 130bn, but the stock fell 19% on governance news and worries about AI spending; at USD 150.49 our Round 2 value "
            "gives a 55% margin, on growth these events make less certain, so we keep a small position and buy it back up to 2% "
            "(+3,250 shares, USD 0.49M). PepsiCo: the supply-chain update still awaits an investor meeting with no date, and the "
            "cost actions have produced only reported job cuts; a margin of 10.7%, below our 25% rule, is worth 2%, not the 8.1% "
            "it had reached. AbbVie: Rinvoq was approved in vitiligo on 23 November; the CMS prices of that day have none for "
            "Botox, whose selection a court had vacated on 29 October; the stock is flat and the 21.2% margin remains. Darden: "
            "its results on 18 December fall inside the challenge; after a 7.5% rise the margin is down to 8.2%, so we keep the "
            "catalyst at 2% and take profit on the rest. The fair values are those of Round 2, not re-estimated.",
            [header(K1, "The Round 2 stocks: kept, at 2% each"), tbl,
             source("Source: Round 3 report, page 11. Fair values of the Round 2 report, not re-estimated. Trade: shares bought or sold in PRTU."),
             footer(7)]))

# 08-11 The quant strategy
K2 = "02 — The quant strategy · Checkpoint 1"
add(case_slide("08 BABQM factor",
               "BABQM is a defensive multi-factor strategy: every month it buys the top 2% of the Russell 1000, about 30 stocks, "
               "on a score that averages three percentile ranks, low beta, quality and momentum, in equal weights. Low beta is the "
               "core: low-beta stocks have earned about as much as high-beta stocks, with less risk, because investors who cannot "
               "borrow buy high-beta stocks instead (Frazzini and Pedersen, 2014). Quality (return on assets, last 12 months) and "
               "momentum (12-1 month total return) remove the low-beta stocks that are calm for a bad reason, weak profits or a "
               "falling price: the defensive trap. In our backtest, Nov 2006 – Oct 2026, adding them raised the low-beta rank's "
               "Sharpe ratio from 0.46 to 0.56 and its beta from 0.54 to 0.68. Long-only: we cannot short or borrow, so the "
               "sleeve keeps a beta below 1, a defensive equity position with a factor tilt, not a market-neutral factor. On 27 "
               "November the screen holds 29 stocks, score rank 98 to 100: 9 energy, 6 consumer staples, 6 health care, none of "
               "the Round 2 stocks. Each at 0.43% of the NAV, 12.5% in total, the cap W_Q_MAX.",
               K2, "BABQM: low beta, quality and momentum",
               "Russell 1000 · top 2% on the score, about 30 stocks · equal weights · held from 27 November to 27 December",
               [tile64("In the screen", "29", "stocks, score rank 98–100"),
                tile64("Weight", "12.5%", "of the NAV · 0.43% each"),
                tile64("Beta", "0.68", "Russell 1000, 2006–2026"),
                tile64("Sharpe ratio", "0.56", "0.28 after the × 0.5 discount", dark=True)],
               [("Low beta · the core", "The security market line is too flat",
                 "Investors who cannot borrow buy high-beta stocks instead, so these become too expensive. Field: EQY_BETA."),
                ("Quality", "Profitable firms are neglected",
                 "It drops low-beta firms that are calm only because the business is weak. Field: return on assets, LTM."),
                ("Momentum", "Investors react slowly to news",
                 "It keeps out the defensive stocks whose price is already falling. Field: 12-1 month total return.")],
               "Source: Round 3 report, CP1.1–CP1.2, pages 3–4. Score = average of the three percentile ranks; screen AMC R3 BABQM in EQS.", 8))

add(case_slide("09 Why now and the risks",
               "Why now, from the 27 November close to 27 December. Our market outlook of 26 November reads stress: the VIX at "
               "27.5, up 9.1 points in a month, the S&P 500 down 6.4% over the month and the US high-yield spread at 369 bp, 41 bp "
               "wider. Futures price a 98.6% probability of a 25 bp Fed hike on 9 December, and the outlook's takeaway is to "
               "avoid adding risk before the FOMC. The round asks for an equity factor sleeve, and in this month we prefer a "
               "defensive one: in the months when the Russell 1000 fell, BABQM lost 2.5% on average, against 3.9% for the index. "
               "We do not expect it to beat the market in four weeks; we expect it to hold up better if the stress continues. Risk "
               "or behaviour? Mostly behaviour and constraints: leverage aversion and benchmarking, structural, so we expect the "
               "premium to persist, though it can be crowded. The risks: a sharp rebound (April–May 2026: −2.8% against +15.7%); "
               "rising long-term yields, as in January 2022 and December 2024, with a hawkish dot plot possible on 9 December; "
               "funding and crowding; and concentration, 9 of the 29 stocks are energy companies, an oil bet while Brent fell 18% "
               "in the month to 26 November.",
               K2, "Why now, and the risks",
               "Our market outlook of 26 November: stress, and a Fed hike priced for 9 December",
               [tile64("VIX", "27.5", "+9.1 points in a month"),
                tile64("S&amp;P 500", "−6.4%", "over the month"),
                tile64("US high-yield spread", "369 bp", "41 bp wider"),
                tile64("Fed hike, 9 Dec", "98.6%", "priced by futures, 25 bp", dark=True)],
               [("Why now", "A defensive tilt in a stressed month",
                 "When the Russell 1000 fell, BABQM lost 2.5% a month on average, against 3.9% for the index."),
                ("Risk or behaviour?", "Mostly behaviour and constraints",
                 "Leverage limits and benchmarked mandates keep low beta cheap. They are structural, so the premium should persist."),
                ("The risks", "A rebound, yields and oil",
                 "It lags rallies (−2.8% vs +15.7%, April–May 2026) and falls when long yields jump; 9 of 29 stocks are energy.")],
               "Source: Round 3 report, CP1.1, page 3. Market outlook: Bloomberg data of 26 November 2026 (Market_Outlook_27nov.xlsx).", 9))

# 10 The backtest: growth of USD 1, log scale (BABQM solid, Russell 1000 dashed)
bt = list(csv.DictReader(BACKTEST.open(encoding="utf-8")))
gq, gr = [1.0], [1.0]
for row in bt:
    gq.append(gq[-1] * (1 + float(row["BABQM"])))
    gr.append(gr[-1] * (1 + float(row["Russell 1000"])))
lo_l, hi_l = math.log2(0.5) - 0.15, math.log2(8) + 0.15
ly = lambda v: 20 + 185 * (hi_l - math.log2(v)) / (hi_l - lo_l)
lx = lambda i: 40 + 490 * i / (len(gq) - 1)
pq = " ".join(f"{lx(i):.1f},{ly(v):.1f}" for i, v in enumerate(gq))
pr = " ".join(f"{lx(i):.1f},{ly(v):.1f}" for i, v in enumerate(gr))
gridl = []
for g, lab in ((8, "8"), (4, "4"), (2, "2"), (1, "1"), (0.5, "0.5")):
    top = (ly(g) - 20) / 185 * 100
    gridl.append(f'      <div style="position:absolute;left:0;right:0;top:{top:.2f}%;border-top:1.5px solid #d8d3cc;">'
                 f"<span style=\"position:absolute;left:-110px;top:-15px;{MONO}font-size:24px;color:#615e5b;\">{lab}</span></div>")
bdates = ["2006-10-31"] + [r["Rebalance Date"] for r in bt]
xlb = []
for y in (2008, 2012, 2016, 2020, 2024):
    i = bdates.index(f"{y}-01-31")
    xlb.append(f'<span style="position:absolute;left:{100 * i / (len(bdates) - 1):.2f}%;transform:translateX(-50%);">{y}</span>')
chart_bt = "\n".join([
    '  <div style="flex:1;display:grid;grid-template-columns:2fr 1fr;gap:56px;min-height:0;">',
    '    <div style="background:#f3efeb;border-radius:32px;padding:44px 56px 40px;display:flex;flex-direction:column;gap:28px;min-height:0;">',
    '      <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:40px;">',
    f"        <div style=\"display:flex;flex-direction:column;gap:10px;\"><span style=\"font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#111111;\">Growth of USD 1 · log scale</span><span style=\"{MONO}font-size:64px;font-weight:500;line-height:1;\">{gq[-1]:.2f}</span></div>",
    '        <div style="display:flex;gap:40px;font-size:24px;color:#615e5b;">',
    '          <span style="display:flex;align-items:center;gap:12px;"><span style="width:32px;height:3px;background:#111111;"></span>BABQM</span>',
    '          <span style="display:flex;align-items:center;gap:12px;"><span style="width:32px;height:0;border-top:3px dashed #888888;"></span>Russell 1000</span>',
    "        </div>",
    "      </div>",
    '      <div style="flex:1;position:relative;margin-left:110px;margin-right:40px;margin-bottom:40px;">',
    *gridl,
    '        <svg viewBox="40 20 490 185" preserveAspectRatio="none" style="position:absolute;inset:0;width:100%;height:100%;overflow:visible;">',
    f'          <polyline points="{pr}" fill="none" stroke="#888888" stroke-width="2.5" stroke-dasharray="8 6" stroke-linejoin="round" vector-effect="non-scaling-stroke"></polyline>',
    f'          <polyline points="{pq}" fill="none" stroke="#111111" stroke-width="3.5" stroke-linejoin="round" vector-effect="non-scaling-stroke"></polyline>',
    "        </svg>",
    f"        <div style=\"position:absolute;left:0;right:0;bottom:-46px;height:30px;{MONO}font-size:24px;color:#615e5b;\">{''.join(xlb)}</div>",
    "      </div>",
    "    </div>",
    takeaways("Takeaways", [("USD 5.38 against 7.95", "Sharpe 0.56 with a beta of 0.68; the Russell 1000 0.65, BAB alone 0.46."),
                            ("Less of the falls", "In an average down month it lost 65% of the index's fall."),
                            ("Validation: 0.42", "2016–2026, against 0.82 for the index. Neither alpha is significant.")]),
    "  </div>"])
add(section("10 Quant backtest", 40,
            "Growth of USD 1 from the end of October 2006, on a log scale, with the monthly EQBT returns of r3_backtest.csv: "
            "BABQM ends at 5.38, the Russell 1000 at 7.95 and BAB, low beta alone, at 4.01. The rule: Russell 1000 members at "
            "each date, score rank of at least 98, equal weights, rebalanced monthly, turnover 26.7% a month. BABQM earned a "
            "Sharpe ratio of 0.56 with a beta of 0.68, against 0.65 for the index and 0.46 for BAB alone. In an average up month "
            "it earned 72% of the index's gain; in an average down month it lost 65% of the index's fall. Our protocol: tune on "
            "2006–2015, freeze the rule at the end of 2015, test it on 2016–2026. Frozen in 2015, the rule would have chosen "
            "BABQM (0.72, against 0.38 for BAB alone); in validation it fell to 0.42, against 0.82 for the index in ten years of a "
            "strong, high-beta bull market. Neither alpha is significant: BABQM's case is a lower-risk equity tilt, not a "
            "market-beating one.",
            [header(K2, "The backtest, November 2006 to October 2026"), chart_bt,
             source("Source: Round 3 report, CP1.3, page 5. Monthly EQBT returns (r3_backtest.csv), USD 1 at the end of October 2006; BAB alone ends at 4.01."),
             footer(10)]))

tbl_q = compare_table("1.5fr repeat(3,1fr)", ["Nov 2006 – Oct 2026", ("BABQM", "our strategy"), ("BAB", "low beta only"), ("R1000", "Russell 1000")], [
    ("Mean return, annualised", ["9.46%", "7.92%", "11.63%"], "mono"),
    ("Volatility, annualised", ["14.22%", "13.87%", "15.58%"], "mono"),
    ("Sharpe ratio (t-statistic)", ["0.56 (2.49)", "0.46 (2.05)", "0.65 (2.89)"], "mono"),
    ("Beta on the Russell 1000", ["0.68", "0.54", "1.00"], "mono"),
    ("Alpha, annualised (t-statistic)", ["+1.10% (0.52)", "+0.95% (0.38)", "—"], "mono"),
    ("Maximum drawdown", ["−44.7%", "−42.9%", "−51.1%"], "mono"),
    ("Sharpe, tuning 2006–2015", ["0.72", "0.38", "0.45"], "mono"),
    ("Sharpe, validation 2016–2026", ["0.42", "0.52", "0.82"], "mono"),
    ("Sharpe after the × 0.5 discount", ["0.28", "—", "—"], "mono"),
])
add(section("11 Quant results", 40,
            "The results, Nov 2006 – Oct 2026, 240 months, from quant notebook 02 §3: mean, volatility and tracking error on "
            "total returns; Sharpe ratio, CAPM alpha and beta on excess returns over the 1-month T-bill. BABQM: mean 9.46%, "
            "volatility 14.22%, Sharpe 0.56 (t = 2.49), beta 0.68, alpha +1.10% a year (t = 0.52), tracking error 10.84% "
            "against the index, maximum drawdown −44.7% (May 2007 to February 2009), 1-month 5% VaR 6.75%, exceeded in 4.6% "
            "of the months. The discount: we halve the full-sample Sharpe ratio, the Class 4 rule of thumb. The raw 0.56 "
            "overstates what we expect: we chose among 9 trials, eight of them run on the full 2006–2026 sample, so the "
            "validation years were visible when we chose. We do not discount more: 0.28 is already below the validation years' "
            "0.42, and BABQM's own parameters were never varied. With t = 2.49 the Sharpe ratio has a standard error of about "
            "0.22; at 0.28 we do not expect BABQM to beat the Russell 1000 (0.65) per unit of risk: its case is its lower beta.",
            [header(K2, "Results, validation and the discount"), tbl_q,
             source("Source: Round 3 report, CP1.3, pages 5–6 (quant 02 §3). Tuning Nov 2006 – Dec 2015, validation Jan 2016 – Oct 2026."),
             footer(11)]))

# 12-14 The macro strategy
K3 = "03 — The macro strategy · Checkpoint 2"
add(case_slide("12 Macro regime",
               "We implement Strategy A, the regime rule, because it turns an observable macro view into one liquid position, "
               "with exit events we can date. On the October data it reads the economy as stagflation: growth below trend (CFNAI "
               "3-month average −0.05) and inflation rising (CPI 3.7% year on year, against 3.0% a year earlier). In the 86 "
               "stagflation months since 1991, BNDX had the best Sharpe ratio of our eight asset classes (0.75, t = 2; BND 0.71), "
               "and our three equity ETFs had negative ones (VTI −0.06, VEA −0.48, IEMG −0.42). Funded pro rata from the SAA, the "
               "sleeve sells a slice that is about one third equities and one quarter gold and commodities, and buys bonds: the "
               "portfolio's ex-ante volatility falls from 8.7% to 8.4%, the level of the SAA. The instruments: BNDX holds "
               "investment-grade bonds outside the US, hedged into dollars; BND is its US counterpart; both are already in our "
               "SAA. The data cannot tell them apart (Sharpe 0.75 against 0.71, standard error of the difference 0.12), so we hold "
               "both in their SAA proportion, 55/45, and log the split as a fourth trial: a bet on yields, not on currencies. Risk "
               "premium or bias? Mostly the term premium, plus a timing claim we cannot prove. We cap the sleeve at 7.5% because "
               "we are not confident about the regime: the growth signal is borderline, the TA's ISM rule reads overheating, and "
               "breakevens and commodity prices fell over the past month. Strategy B, country value and momentum, is not traded: "
               "Sharpe 0.44 against 0.45 for an equal-weighted basket of the same 21 countries, and its top pick, Korea, would "
               "have added a second semiconductor bet next to NVDA.",
               K3, "The regime rule reads stagflation",
               "Strategy A, rule T2 · growth up if the CFNAI 3-month average is above 0 · inflation rising if CPI y/y beats a year earlier",
               [tile64("Growth · CFNAI", "−0.05", "Below trend, in October"),
                tile64("Inflation · CPI", "3.7%", "y/y; 3.0% a year earlier"),
                tile64("Stagflation months", "86", "Since 1991 · BNDX best"),
                tile64("Macro sleeve", "7.5%", "BNDX 4.1% + BND 3.4%", dark=True)],
               [("Why it should pay", "Bonds led in stagflation",
                 "Since 1991, BNDX had the best Sharpe ratio of our eight asset classes (0.75; BND 0.71); our equity ETFs were negative."),
                ("The instruments", "BNDX and BND, 55/45",
                 "The data cannot tell them apart (0.75 against 0.71, standard error 0.12): we hold both, a bet on yields, not on currencies."),
                ("Why only 7.5%", "We are not sure of the regime",
                 "The growth signal is borderline, the TA's ISM rule reads overheating and breakevens fell. Bonds had positive Sharpe ratios in every regime.")],
               "Source: Round 3 report, section 2 and CP2.1–CP2.2, pages 7–8 (03b §4). Signals: the October data, known on 27 November.", 12))


def t3_head(cols, cells):
    out = [f'<div style="display:grid;grid-template-columns:{cols};font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#615e5b;line-height:1.2;">']
    for i, (c, kind) in enumerate(cells):
        if i == 0 or kind == "left":
            pl = "0" if i == 0 else "16px"
            out.append(f'<div style="padding:24px {pl} 16px;border-bottom:1.5px solid #111111;display:flex;align-items:flex-end;">{c}</div>'
                       if i else f'<div style="padding:24px 0 16px;border-bottom:1.5px solid #111111;display:flex;align-items:flex-end;">{c}</div>')
        elif kind == "hl":
            out.append(f'<div style="background:#f3efeb;border-radius:32px 32px 0 0;padding:24px 24px 16px;text-align:right;border-bottom:1.5px solid #111111;display:flex;align-items:flex-end;justify-content:flex-end;">{c}</div>')
        else:
            out.append(f'<div style="padding:24px 16px 16px;text-align:right;border-bottom:1.5px solid #111111;display:flex;align-items:flex-end;justify-content:flex-end;">{c}</div>')
    return "".join(out) + "</div>"


def t3_row(cols, cells, bold=False, last=False):
    fw = "font-weight:500;" if bold else ""
    b = "1.5px solid #111111" if last else "1px solid #e9eaeb"
    out = [f'<div style="display:grid;grid-template-columns:{cols};font-size:28px;{fw}">']
    for i, (c, kind) in enumerate(cells):
        if i == 0:
            out.append(f'<div style="padding:22px 0;border-bottom:{b};">{c}</div>')
        elif kind == "left":
            out.append(f'<div style="padding:22px 16px;border-bottom:{b};">{c}</div>')
        elif kind == "hl":
            if last:
                out.append(f"<div style=\"background:#f3efeb;padding:22px 24px;border-radius:0 0 32px 32px;border-bottom:1.5px solid #111111;{MONO}text-align:right;\">{c}</div>")
            else:
                out.append(f"<div style=\"background:#f3efeb;padding:22px 24px;border-bottom:1px solid #d8d3cc;{MONO}text-align:right;\">{c}</div>")
        else:
            out.append(f"<div style=\"padding:22px 16px;border-bottom:{b};{MONO}text-align:right;\">{c}</div>")
    return "".join(out) + "</div>"


def tm(s):
    return f"<span style=\"{MONO}font-weight:500;\">{s}</span>"


C13 = "1.5fr 1.9fr 1fr 1fr 1fr 1fr"
add(section("13 Macro trials", 40,
            "The backtest, Class 4. We declared three trials before running them (03b §0). Each holds the SAA asset class with "
            "the best past Sharpe ratio in the current regime, estimated on earlier months only. We chose on 2002–2013 and "
            "checked once on 2014–2026. T1, the TA's rule, growth up if the ISM PMI is above 50: 0.01, 0.54, 0.30 over "
            "2002–2026. T2, our main rule and the one we trade, growth up if the CFNAI 3-month average is above 0: 0.54, 0.48, "
            "0.51. T3, the CFNAI 12-month average: 0.53, −0.10, 0.20. Our SAA over T2's months: 0.64. T2 led in the choice window "
            "and kept most of its Sharpe ratio in the check; over the full period, however, it did not beat the SAA, and its "
            "alpha is not significant (1.9% a year, t = 0.86). After the × 0.5 discount: 0.25. The ranking across trials is "
            "unstable, and the check is not fully clean, because we had seen whole-sample regime tables before running 03b. "
            "Holding BNDX and BND rather than BNDX alone is a fourth trial. On risk, T2's maximum drawdown was −22.9% against "
            "−26.3% for the SAA. Strategy B, country value and momentum with our profitability-adjusted value signal, did not "
            "beat an equal-weighted basket of the same 21 countries (Sharpe 0.44 against 0.45; mean information coefficient "
            "−0.004), and its top pick, Korea, would have added a second semiconductor bet next to NVDA: we left it out. "
            "Neither candidate beat its benchmark in the backtest, and we say so.",
            [header(K3, "The backtest: three trials, declared first"),
             '  <div style="display:flex;flex-direction:column;">',
             "    " + t3_head(C13, [("Trial", ""), ("Growth up if", "left"), ("2002–13 · choose", ""), ("2014–26 · check", ""), ("2002–26", ""), ("× 0.5", "hl")]),
             "    " + t3_row(C13, [(tm("T1") + " the TA's rule", ""), ("ISM PMI &gt; 50", "left"), ("0.01", ""), ("0.54", ""), ("0.30", ""), ("0.15", "hl")]),
             "    " + t3_row(C13, [(tm("T2") + " main, traded", ""), ("CFNAI 3-month average &gt; 0", "left"), ("0.54", ""), ("0.48", ""), ("0.51", ""), ("0.25", "hl")], bold=True),
             "    " + t3_row(C13, [(tm("T3"), ""), ("CFNAI 12-month average &gt; 0", "left"), ("0.53", ""), ("−0.10", ""), ("0.20", ""), ("0.10", "hl")]),
             "    " + t3_row(C13, [("Our SAA, T2's months", ""), ("no regime view", "left"), ("—", ""), ("—", ""), ("0.64", ""), ("—", "hl")], last=True),
             "  </div>",
             '  <div style="flex:1;display:grid;grid-template-columns:repeat(3,1fr);gap:48px;min-height:0;">',
             "    " + case_column("T2 · chosen, not proven", "Did not beat our SAA",
                                  "0.51 against 0.64; alpha t = 0.86."),
             "    " + case_column("The check", "Not fully clean",
                                  "We had seen the regime tables first."),
             "    " + case_column("Strategy B · left out", "Sharpe 0.44 against 0.45",
                                  "Its top pick, Korea: a second chip bet."),
             "  </div>",
             source("Source: Round 3 report, pages 2 and 7 (03b §3). Annualised Sharpe ratios of monthly excess returns over the 3-month T-bill; indices, no costs."),
             footer(13)]))

# 14 Risk and the exit: the valuation layout (table left, three cards right)
def ex_cell_date(s, last=False):
    b = "1.5px solid #111111" if last else "1px solid #e9eaeb"
    return f"<div style=\"padding:20px 16px 20px 0;border-bottom:{b};{MONO}\">{s}</div>"


def ex_cell(s, last=False):
    b = "1.5px solid #111111" if last else "1px solid #e9eaeb"
    return f'<div style="padding:20px 16px;border-bottom:{b};">{s}</div>'


exit_rows = [("10 Dec", "CPI, November", "2.7% y/y or less, its level a year earlier: inflation no longer rising"),
             ("21 Dec", "CFNAI, November", "3-month average above 0: growth back above trend"),
             ("Any day", "10-year Treasury yield", "30 bp or more above its 27 November close, which already prices the hike")]
grid_exit = ['<div style="display:grid;grid-template-columns:170px 1fr 1.6fr;font-size:30px;">',
             '<div style="padding:0 16px 12px 0;border-bottom:1.5px solid #111111;font-size:24px;font-weight:500;color:#615e5b;">Date</div>',
             '<div style="padding:0 16px 12px;border-bottom:1.5px solid #111111;font-size:24px;font-weight:500;color:#615e5b;">Event</div>',
             '<div style="padding:0 16px 12px;border-bottom:1.5px solid #111111;font-size:24px;font-weight:500;color:#615e5b;">We close the sleeve if</div>']
for i, (d, e, x) in enumerate(exit_rows):
    last = i == len(exit_rows) - 1
    grid_exit += [ex_cell_date(d, last), ex_cell(e, last), ex_cell(x, last)]
grid_exit.append("</div>")


def card48(label, value, sub, dark=False):
    if dark:
        return ('<div style="flex:1 1 auto;background:#111111;color:#ffffff;border-radius:32px;padding:24px 32px;display:flex;flex-direction:column;justify-content:space-between;gap:8px;">'
                f'<span style="font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#ffffff;">{label}</span>'
                f"<span style=\"{MONO}font-size:48px;font-weight:500;line-height:1;letter-spacing:-1px;\">{value}</span>"
                f'<span style="font-size:24px;line-height:1.35;color:rgba(255,255,255,0.75);">{sub}</span></div>')
    return ('<div style="flex:1 1 auto;background:#f3efeb;border-radius:32px;padding:24px 32px;display:flex;flex-direction:column;justify-content:space-between;gap:8px;">'
            f'<span style="font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#111111;">{label}</span>'
            f"<span style=\"{MONO}font-size:48px;font-weight:500;line-height:1;letter-spacing:-1px;\">{value}</span>"
            f'<span style="font-size:24px;line-height:1.35;color:#615e5b;">{sub}</span></div>')


add(section("14 Macro risk and exit", 40,
            "If the regime changes or the catalyst fails. The sleeve lags the SAA if equities rally, and loses money if bond "
            "yields rise. The main risk is rates: the 9 December hike is priced, so the decision itself should barely move bond "
            "prices, but the guidance on 2027 rates and the CPI print of 10 December could, by lifting the 5–10 year yields that "
            "drive both ETFs. A hawkish surprise would hit bonds and equities together, as in 2022. If the regime turns out to "
            "be overheating or slowdown, equities would have been the better holding, and the sleeve lags the SAA slice it "
            "replaces. The skewness of rule T2 was +0.61 over 2002–2026, against −0.97 for our SAA over T2's months; its maximum "
            "drawdown −22.9%, against −26.3% for the SAA. The portfolio is frozen until 27 December; these are the events on "
            "which we would close the sleeve: the November CPI on 10 December at 2.7% y/y or less, its level a year earlier, "
            "unlikely since CPI was 3.7% in September; the November CFNAI on 21 December with a 3-month average above 0; and, any "
            "day, a 10-year Treasury yield 30 bp or more above its 27 November close, which already prices the hike. Caveats: "
            "CFNAI is revised; two CPI prints are missing and carried forward from September; indices, not ETFs, with no fees; "
            "and a borderline growth signal, on which the TA's ISM rule reads overheating instead.",
            [header(K3, "If the regime changes: the exit"),
             '  <div style="flex:1;display:grid;grid-template-columns:1fr 500px;gap:48px;min-height:0;">',
             '    <div style="display:flex;flex-direction:column;font-size:24px;line-height:1.25;">',
             f"      <span style=\"{MONO}font-size:24px;letter-spacing:0.72px;text-transform:uppercase;color:#615e5b;padding-bottom:16px;\">The exit condition · frozen to 27 December</span>",
             "      " + "".join(grid_exit),
             '      <span style="padding-top:14px;font-size:24px;line-height:1.4;color:#615e5b;">The main risk is rates: the Fed guidance of 9 December or the CPI of 10 December could lift the 5–10 year yields.</span>',
             "    </div>",
             '    <div style="display:flex;flex-direction:column;gap:14px;min-height:0;">',
             "      " + card48("Skewness · rule T2", "+0.61", "2002–2026 · our SAA −0.97"),
             "      " + card48("Maximum drawdown · T2", "−22.9%", "SAA −26.3% · 03b §3"),
             "      " + card48("TE with the sleeve", "2.27%", "Ex ante, against the SAA · limit 7%", dark=True),
             "    </div>",
             "  </div>",
             source("Source: Round 3 report, CP2.3–CP2.4, page 8. Release dates: BLS (CPI, 10 Dec), Chicago Fed (CFNAI, 21 Dec)."),
             footer(14)]))

# 15-17 Portfolio description
K4 = "04 — Portfolio description"
add(section("15 TE budget and caps", 40,
            "Round 3 adds two tactical strategies to the Strategic Asset Allocation of Round 1, which stays the benchmark of every "
            "deviation. With the four Round 2 stocks, they share one ex-ante tracking-error budget of 7% a year against the SAA, "
            "measured on 60 monthly USD returns. The settings: TE_MAX 7%; TE_QUANT 5%, the target for the Round 2 stocks and the "
            "quant sleeve, sized first; TE_TARGET 6.5% with the macro sleeve; W_Q_MAX 12.5% and W_M_MAX 7.5%, the caps decided "
            "on 28 November. Both caps bind: applied mechanically, the targets would put 34% of the NAV in the quant stocks and, "
            "with the 20% cap we first set, 20% in hedged global bonds, 54% of the fund in two strategies whose backtests do not "
            "beat their benchmarks. We cap the sleeves by capital instead: 12.5% in the quant stocks, 7.5% in the macro sleeve, "
            "2% in each Round 2 stock and 72% in the SAA. The caps size each bet to the strength of its evidence and keep the SAA "
            "as the core of the fund for a month in which we cannot trade. With the caps, the ex-ante tracking error is 2.27%; "
            "the portfolio's ex-ante volatility is 8.4% and its 1-month 5% VaR 4.0%, those of the SAA.",
            [header(K4, "Sized by the caps, inside the 7% budget"),
             '  <div style="flex:1;display:flex;flex-direction:column;gap:24px;min-height:0;">',
             '    <div style="flex:1;display:grid;grid-template-columns:repeat(4,1fr);gap:24px;">',
             "      " + tile88("SAA", "72.0%", "The Round 1 mix, 8 ETFs", min_h=True),
             "      " + tile88("Round 2 stocks", "8.0%", "NVDA, PEP, ABBV, DRI · 2% each", min_h=True),
             "      " + tile88("Quant · BABQM", "12.5%", "29 stocks · cap W_Q_MAX", min_h=True),
             "      " + tile88("Macro · regimes", "7.5%", "BNDX 4.1%, BND 3.4% · cap W_M_MAX", min_h=True),
             "    </div>",
             '    <div style="background:#111111;color:#ffffff;border-radius:32px;padding:36px 48px;display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:56px;">',
             f"      <div style=\"display:flex;flex-direction:column;gap:10px;\"><span style=\"font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#ffffff;\">Ex-ante TE vs SAA</span><span style=\"{MONO}font-size:56px;font-weight:500;line-height:1;\">2.27%</span></div>",
             '      <span style="font-size:26px;line-height:1.4;color:rgba(255,255,255,0.75);">Both caps bind: the 5% target alone would put 34.0% of the NAV in the quant stocks, and bonds move so little against the SAA that the 6.5% target sets no limit on the macro sleeve.</span>',
             f"      <div style=\"display:flex;flex-direction:column;gap:10px;\"><span style=\"font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#ffffff;\">Ex-ante volatility</span><span style=\"{MONO}font-size:56px;font-weight:500;line-height:1;\">8.4%</span><span style=\"font-size:24px;color:rgba(255,255,255,0.75);\">SAA 8.4% · VaR 4.0%</span></div>",
             "    </div>",
             "  </div>",
             source("Source: Round 3 report, pages 2 and 12. Ex ante against the SAA, 60 monthly USD returns, Nov 2021 – Oct 2026 (macro 02 §5)."),
             footer(15)]))

PCOLS = "120px 1fr 1fr 140px 130px"


def ptable_head(cols, names, align_right_from=1):
    cells = "".join(f'<span style="text-align:right;">{n}</span>' if i >= align_right_from else f"<span>{n}</span>" for i, n in enumerate(names))
    return (f'      <div style="display:grid;grid-template-columns:{cols};gap:16px;padding:0 0 14px;border-bottom:1.5px solid #111111;'
            f'font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#615e5b;">{cells}</div>')


def ptable_row(cols, first, cells, last=False, text_cols=()):
    b = "1.5px solid #111111" if last else "1px solid #e9eaeb"
    out = f"<span style=\"{MONO}font-weight:500;\">{first}</span>"
    for j, c in enumerate(cells):
        if j in text_cols:
            out += f"<span>{c}</span>"
        else:
            out += f"<span style=\"{MONO}text-align:right;\">{c}</span>"
    return f'      <div style="display:grid;grid-template-columns:{cols};gap:16px;padding:11px 0;border-bottom:{b};">{out}</div>'


etf_rows = [("VTI", "21,143", "−1,941", "359.40", "7.85%"), ("VEA", "106,772", "−8,825", "66.86", "7.37%"),
            ("IEMG", "100,675", "−7,932", "70.84", "7.37%"), ("BND", "175,684", "+32,960", "71.38", "12.95%"),
            ("BNDX", "325,641", "+60,205", "47.61", "16.01%"), ("TIP", "100,676", "−9,392", "105.67", "10.99%"),
            ("GLD", "23,245", "+303", "334.40", "8.03%"), ("BCI", "366,766", "−18,979", "23.57", "8.93%")]
stock_rows = [("NVDA", "12,868", "+3,250", "150.49", "2.00%"), ("PEP", "13,392", "−40,671", "144.60", "2.00%"),
              ("ABBV", "6,634", "−12,960", "291.88", "2.00%"), ("DRI", "7,960", "−20,389", "243.26", "2.00%"),
              ("Quant", "29 stocks", "29 buys", "—", "12.50%")]
add(section("16 Portfolio description", 40,
            "The complete portfolio after the Round 3 trades, as entered in Bloomberg PRTU on 28 November 2026, into the existing "
            "portfolio, at the close of Friday 27 November 2026 for every position: 41 positions and the cash, all in USD. Every "
            "SAA ETF sits at 72.0% of its SAA weight, so the SAA mix does not change; BNDX and BND also hold the macro sleeve, "
            "BNDX 4.1% and BND 3.4% of the NAV, each in one row. The four Round 2 stocks are at 2% each and the quant sleeve, 29 "
            "stocks, at 12.5%. Weight = shares × price / NAV. Whole shares, rounded down; the rest is cash: USD 12,638.61 in PRTU. "
            "The NAV: USD 96,827,577. The trades: 41 in all, 33 buys and 8 sells. Buys, USD 17,909,014: the 29 quant stocks, "
            "NVDA, BND, BNDX and GLD. Sells, USD 17,912,945: PEP, ABBV, DRI, VTI, VEA, IEMG, TIP and BCI. The cash goes from "
            "USD 8,707.90 to USD 12,638.61.",
            [header(K4, "As entered in Bloomberg PRTU"),
             '  <div style="flex:1;display:grid;grid-template-columns:1fr 1fr;gap:64px;min-height:0;">',
             '    <div style="display:flex;flex-direction:column;font-size:24px;line-height:1.25;">',
             '      <span style="font-size:24px;line-height:1.4;color:#615e5b;padding-bottom:16px;">ETFs: 72.0% of each SAA weight; BND and BNDX add the macro sleeve</span>',
             ptable_head(PCOLS, ["Ticker", "Shares", "Trade", "Price", "Weight"]),
             *[ptable_row(PCOLS, r[0], r[1:], last=(i == len(etf_rows) - 1)) for i, r in enumerate(etf_rows)],
             "    </div>",
             '    <div style="display:flex;flex-direction:column;font-size:24px;line-height:1.25;min-height:0;">',
             '      <span style="font-size:24px;line-height:1.4;color:#615e5b;padding-bottom:16px;">Stocks: the Round 2 stocks at 2% each, the quant sleeve at 12.5%</span>',
             ptable_head(PCOLS, ["Ticker", "Shares", "Trade", "Price", "Weight"]),
             *[ptable_row(PCOLS, r[0], r[1:], last=(i == len(stock_rows) - 1)) for i, r in enumerate(stock_rows)],
             '      <div style="flex:1;display:flex;flex-direction:column;gap:20px;margin-top:28px;min-height:0;">',
             f"        <div style=\"flex:1;background:#f3efeb;border-radius:32px;padding:26px 36px;display:flex;justify-content:space-between;align-items:center;gap:24px;\"><span style=\"font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#111111;\">Total · 100.00%</span><span style=\"{MONO}font-size:44px;font-weight:500;line-height:1;\">USD 96,827,577</span></div>",
             f"        <div style=\"flex:1;background:#111111;color:#ffffff;border-radius:32px;padding:26px 36px;display:flex;justify-content:space-between;align-items:center;gap:24px;\"><span style=\"font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#ffffff;\">Leftover cash · 0.01%</span><span style=\"{MONO}font-size:44px;font-weight:500;line-height:1;\">USD 12,638.61</span></div>",
             "      </div>",
             "    </div>",
             "  </div>",
             source("Source: Round 3 report, page 12. Close of 27 November 2026 for every position; entered in PRTU on 28 November 2026. Whole shares, rounded down."),
             footer(16)]))

quant = [("CVX", "Energy", "1,964", "212.45"), ("COP", "Energy", "3,050", "136.80"), ("EOG", "Energy", "2,806", "148.70"),
         ("XOM", "Energy", "2,605", "160.18"), ("DINO", "Energy", "4,804", "86.87"), ("MPC", "Energy", "1,159", "359.80"),
         ("OXY", "Energy", "7,704", "54.17"), ("PSX", "Energy", "1,723", "242.12"), ("VLO", "Energy", "1,267", "329.39"),
         ("MO", "Staples", "5,428", "76.89"), ("KO", "Staples", "4,285", "97.40"), ("COKE", "Staples", "1,897", "219.99"),
         ("CL", "Staples", "4,183", "99.76"), ("MNST", "Staples", "9,799", "42.59"), ("PM", "Staples", "2,222", "187.80"),
         ("ASND", "Health care", "1,493", "279.48"), ("CHE", "Health care", "740", "563.86"), ("EXEL", "Health care", "6,173", "67.61"),
         ("HALO", "Health care", "4,402", "94.80"), ("JNJ", "Health care", "1,514", "275.51"), ("WST", "Health care", "1,139", "366.17"),
         ("FAST", "Industrials", "7,814", "53.41"), ("LMT", "Industrials", "688", "605.88"), ("GWW", "Industrials", "291", "1,431.87"),
         ("HRB", "Cons. discr.", "8,851", "47.15"), ("MUSA", "Cons. discr.", "818", "510.02"), ("CBOE", "Financials", "1,188", "351.12"),
         ("VRSN", "Info. tech", "1,303", "320.20"), ("CF", "Materials", "3,492", "119.50")]
assert len(quant) == 29
QCOLS = "100px 1fr 100px 120px"
qcols = []
for chunk in (quant[0:10], quant[10:20], quant[20:29]):
    col = ['    <div style="display:flex;flex-direction:column;font-size:24px;line-height:1.25;">',
           ptable_head(QCOLS, ["Ticker", "Sector", "Shares", "Price"], align_right_from=2)]
    col += [ptable_row(QCOLS, r[0], r[1:], last=(i == len(chunk) - 1), text_cols=(0,)) for i, r in enumerate(chunk)]
    col.append("    </div>")
    qcols.append("\n".join(col))
add(section("17 Quant stocks", 40,
            "The quant sleeve holds the 29 stocks of the screen AMC R3 BABQM at the close of 27 November 2026 (quant 02 §6), in "
            "equal weights: 0.43% of the NAV each, 12.5% in total, USD 12,099,554. None was held before, so every row is a buy. "
            "By sector: energy 9, consumer staples 6, health care 6, industrials 3, consumer discretionary 2, and financials, "
            "information technology and materials 1 each; no sector reaches the 40% alarm of quant 02 §6. None of the Round 2 "
            "stocks is in the screen. With the other trades, 41 trades, 33 buys and 8 sells, all entered together in PRTU on 28 "
            "November 2026 at the closes of 27 November.",
            [header(K4, "The quant sleeve: 29 stocks, 0.43% each"),
             '  <div style="flex:1;display:grid;grid-template-columns:1fr 1fr 1fr;gap:64px;min-height:0;">',
             *qcols,
             "  </div>",
             source("Source: Round 3 report, page 13. All buys, at the closes of 27 November; total USD 12,099,554, 12.50% of the NAV."),
             footer(17)]))

# Team (skipped) and closing: the Round 2 slides, unchanged but for the footer number of the team slide
team = old_sections["21 Team"]
assert team.count("<span>20</span>") == 1
team = team.replace("<span>20</span>", "<span>18</span>").replace('data-label="21 Team"', 'data-label="18 Team"').replace('data-screen-label="21 Team"', 'data-screen-label="18 Team"')
add(team)
closing = old_sections["22 Closing"].replace('data-label="22 Closing"', 'data-label="18 Closing"').replace('data-screen-label="22 Closing"', 'data-screen-label="18 Closing"')
add(closing)

# 19 Appendix: the 9 trials, in the positions-table style of the Round 2 deck
ACOLS = "60px 360px 1fr 360px 110px 110px"
trials = [("1", "AMC R3 BABQM", "low beta + quality + momentum, score ≥ 98", "Russell 1000 · RIY", "0.53", "0.66"),
          ("2", "MCM Momentun Nov 26", "the rules of #3 on another universe", "S&amp;P 500 and two more* · RIY", "0.77", "1.06"),
          ("3", "AMC R3 MQE", "momentum + quality + earnings, top 30", "Russell 1000 · RIY", "0.55", "1.04"),
          ("4", "AMC R3 SVQ, quarterly", "small value + quality ≥ 99, quarterly", "Russell 2000 · RIY", "0.29", "1.21"),
          ("5", "AMC R3 MWC", "momentum + wealth creation ≥ 98", "Russell 1000 · RIY", "0.49", "1.13"),
          ("6", "AMC R3 SVQ", "small value + quality ≥ 99", "Russell 2000 · RTY", "0.35", "1.09"),
          ("7", "AMC R3 BAB", "low beta ≥ 98", "Russell 1000 · RIY", "0.48", "0.45"),
          ("8", "AMC R3 VMQ", "value + momentum + quality ≥ 98", "Russell 1000 · RIY", "0.49", "1.06"),
          ("9", "AMC R3 SCV", "small-cap value ≥ 98", "Russell 2000 · RTY", "0.30", "1.42")]
arows = [f'    <div style="display:grid;grid-template-columns:{ACOLS};gap:20px;padding:0 0 14px;align-items:end;border-bottom:1.5px solid #111111;font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#615e5b;line-height:1.2;">'
         '<span style="">#</span><span style="">EQBT model</span><span style="">Rule</span><span style="">Universe · benchmark</span><span style="text-align:right;">Sharpe</span><span style="text-align:right;">Beta</span></div>']
for i, (n, mdl, rule, uni, sh, be) in enumerate(trials):
    b = "1.5px solid #111111" if i == len(trials) - 1 else "1px solid #e9eaeb"
    fw = "font-weight:500;" if i == 0 else ""
    arows.append(f'    <div style="display:grid;grid-template-columns:{ACOLS};gap:20px;padding:9px 0;border-bottom:{b};{fw}">'
                 f"<span style=\"{MONO}font-weight:500;white-space:nowrap;\">{n}</span>"
                 f"<span style=\"{MONO}font-weight:500;white-space:nowrap;\">{mdl}</span>"
                 f'<span style="white-space:nowrap;">{rule}</span><span style="white-space:nowrap;">{uni}</span>'
                 f"<span style=\"{MONO}text-align:right;\">{sh}</span><span style=\"{MONO}text-align:right;\">{be}</span></div>")
add(section("19 Appendix trials", 36,
            "Every EQBT model we ran, on 25 November 2026, Oct 2006 – Oct 2026 (MCM Momentun: Dec 2010 – Nov 2026), equal "
            "weights, monthly unless stated; none left out. Sharpe and beta from Bloomberg's EQBT summary (BABQM: 0.56 and 0.68 "
            "in the notebook). Why BABQM and not the best trial? MCM Momentun's 0.77 is not comparable: it starts in December "
            "2010 and adds non-US stocks to the universe (S&P 500, Morningstar US Total Market, FTSE Developed ex US All Cap). On "
            "our universe its rules (trial 3, MQE) earned 0.55, about the same as BABQM's 0.53 in EQBT, with a beta of 1.04. "
            "BABQM's low beta, 0.68, fits our view for this month: a defensive tilt while market stress is high.",
            [header_appendix("A — Appendix", "The quant trials: all nine, none left out"),
             '  <div style="display:flex;flex-direction:column;font-size:24px;line-height:1.3;">',
             *arows,
             "  </div>",
             '  <div style="display:flex;flex-direction:column;gap:6px;font-size:24px;line-height:1.4;color:#615e5b;">',
             "    <span>Tested Strategies.xlsx: every EQBT model we ran on 25 November 2026, Oct 2006 – Oct 2026; Sharpe and beta from the EQBT summary.</span>",
             "    <span>*S&amp;P 500, Morningstar US Total Market, FTSE Developed ex US All Cap. Source: Round 3 report, CP1.3, page 6.</span>",
             "  </div>",
             footer(19, auto=True)]))

# 20 Appendix: sources
SCOLS = "300px 1fr"
srcs = [("Bloomberg", "EQS screen AMC R3 BABQM and EQBT backtests; BDH and BDP data of 28 Nov 2026; PRTU; market data of 26 Nov 2026"),
        ("Macro data", "Chicago Fed (CFNAI), BLS (CPI) and ISM (PMI), via Bloomberg; ALFRED vintages, St. Louis Fed"),
        ("Round 2 returns", "Yahoo Finance closes, equal to Bloomberg's on 6 and 27 Nov 2026; 1-month T-bill, FRED DGS1MO"),
        ("Literature", "Frazzini and Pedersen (2014); Asness, Frazzini and Pedersen (2019); Novy-Marx (2013); Jegadeesh and Titman (1993); Blitz and van Vliet (2007, 2018)"),
        ("Course", "F. Franzoni, Financial Modeling 2026, Classes 4, 6 and 7; TA sessions 6 and 7"),
        ("Company news", "NVIDIA, PepsiCo, AbbVie and Darden releases; CMS (23 Nov 2026); SEC filings; CNBC, BNN Bloomberg"),
        ("Release dates", "BLS (CPI, 10 Dec), Chicago Fed (CFNAI, 21 Dec), Federal Reserve (FOMC, 8–9 Dec 2026)"),
        ("Our code", "Round 3 notebooks: quant 01–02, macro 01, 03b, 04 and 02; scripts/round2_performance.py")]
srows = [f'    <div style="display:grid;grid-template-columns:{SCOLS};gap:20px;padding:0 0 14px;align-items:end;border-bottom:1.5px solid #111111;font-size:24px;font-weight:500;letter-spacing:0.72px;text-transform:uppercase;color:#615e5b;line-height:1.2;">'
         '<span style="">Data</span><span style="">Source</span></div>']
for i, (k, v) in enumerate(srcs):
    b = "1.5px solid #111111" if i == len(srcs) - 1 else "1px solid #e9eaeb"
    srows.append(f'    <div style="display:grid;grid-template-columns:{SCOLS};gap:20px;padding:9px 0;border-bottom:{b};">'
                 f'<span style="font-weight:500;">{k}</span><span>{v}</span></div>')
add(section("20 Appendix sources", 36,
            "The sources of the Round 3 report, page 14, grouped: Bloomberg (the EQS screen, the EQBT backtests, the data of 28 "
            "November and PRTU); the macro series (CFNAI, CPI, ISM PMI, and the ALFRED vintages); the closes of the Round 2 "
            "performance; the papers behind the three factors; the course; the company and agency news on the Round 2 stocks; "
            "the release dates of the exit events; and our notebooks and scripts, attached to the report.",
            [header_appendix("A — Appendix", "Sources"),
             '  <div style="display:flex;flex-direction:column;font-size:24px;line-height:1.3;">',
             *srows,
             "  </div>",
             '  <div style="display:flex;flex-direction:column;gap:6px;font-size:24px;line-height:1.4;color:#615e5b;">',
             "    <span>The full list, 21 sources with titles and dates: Round 3 report, page 14.</span>",
             "  </div>",
             footer(20, auto=True)]))

out = head + "\n\n".join(S) + "\n" + tail
DECK.write_text(out, encoding="utf-8", newline="\r\n")
print("written", DECK, len(out), "chars,", len(S), "sections")
