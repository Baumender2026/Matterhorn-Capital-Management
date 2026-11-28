#!/usr/bin/env python3
"""Fill the generated blocks of the Round 3 report, and export it.

    python3 scripts/build_round3_report.py            refresh report/round3-strategies.dc.html
    python3 scripts/build_round3_report.py --xlsx     also write report/pdf/Matterhorn_Round3_Portfolio.xlsx
    python3 scripts/build_round3_report.py --pdf      also export report/pdf/Matterhorn_Round3_Strategies.pdf
                                                      (scripts/check_report.py: stops if a page overflows)

The text of the report is written by hand. Only the blocks between <!-- auto:NAME --> and <!-- /auto:NAME --> are rewritten:
  r3-holdings, r3-quant, r3-trades   the portfolio description and the trades (pages 12-13), from the list entered in
                                     Bloomberg PRTU: Round 3 AMC/Macro/Macro TA - copy/r7_portfolio.csv (macro notebook 02 §6),
                                     with the cash entered in PRTU, and the sectors of Round 3 AMC/Quant/Strategy/r3_holdings.csv
  r3-risk                            the ex-ante risk table, read from the output of macro notebook 02 §5
  r2-perf, r2-attribution            the Round 2 performance (pages 9-10), from report/figures/round3-round2_performance.json
                                     (scripts/round2_performance.py, promoted with scripts/promote.py)
It stops if the trade list does not add up (shares x price + cash = NAV, no negative or fractional shares, one price
date, the sleeves of plan step B13). The page numbers in the footers are rewritten every time.
"""

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_round2_report as r2b                                 # noqa: E402  (formatting helpers and the Round 2 layout)

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "report" / "round3-strategies.dc.html"
PDF = REPO / "report" / "pdf" / "Matterhorn_Round3_Strategies.pdf"
XLSX = REPO / "report" / "pdf" / "Matterhorn_Round3_Portfolio.xlsx"
FIGURES = REPO / "report" / "figures"
R3 = REPO / "Round 3 AMC"
TRADES = R3 / "Macro" / "Macro TA - copy" / "r7_portfolio.csv"
HOLD = R3 / "Quant" / "Strategy" / "r3_holdings.csv"
MACRO02 = R3 / "Macro" / "Macro TA - copy" / "02_round3_macro_lecture.ipynb"

PRTU_CASH = 12638.61         # B14, 28 Nov 2026: the cash entered in PRTU. r7_portfolio.csv has 12,638.69 (Round 3 AMC/README.md §4)
OLD_CASH = 8707.90           # the Round 2 cash, entered in PRTU on 8 Nov 2026 (data/holdings.json)
PRICE_DATE = "2026-11-27"    # the guidelines: Bloomberg uses the closes of Friday 27 November
PRTU_DATE = "28 November 2026"
ETFS = ["VTI", "VEA", "IEMG", "BND", "BNDX", "TIP", "GLD", "BCI"]
ROUND2 = ["NVDA", "PEP", "ABBV", "DRI"]
MACRO = ["BNDX", "BND"]      # macro notebook 02 §5, PICKS: they hold their SAA weight and the macro sleeve ("SAA + Macro")
NAMES = {
    "VTI": "Vanguard Total Stock Market ETF", "VEA": "Vanguard FTSE Developed Markets ETF",
    "IEMG": "iShares Core MSCI Emerging Markets ETF", "BND": "Vanguard Total Bond Market ETF",
    "BNDX": "Vanguard Total International Bond ETF", "TIP": "iShares TIPS Bond ETF", "GLD": "SPDR Gold Shares",
    "BCI": "abrdn Bloomberg All Commodity Strategy K-1 Free ETF",
    "NVDA": "NVIDIA", "PEP": "PepsiCo", "ABBV": "AbbVie", "DRI": "Darden Restaurants",
    "ASND": "Ascendis Pharma (ADR)", "CBOE": "Cboe Global Markets", "CF": "CF Industries", "CHE": "Chemed",
    "CL": "Colgate-Palmolive", "COKE": "Coca-Cola Consolidated", "COP": "ConocoPhillips", "CVX": "Chevron",
    "DINO": "HF Sinclair", "EOG": "EOG Resources", "EXEL": "Exelixis", "FAST": "Fastenal", "GWW": "W.W. Grainger",
    "HALO": "Halozyme Therapeutics", "HRB": "H&R Block", "JNJ": "Johnson & Johnson", "KO": "Coca-Cola",
    "LMT": "Lockheed Martin", "MNST": "Monster Beverage", "MO": "Altria", "MPC": "Marathon Petroleum",
    "MUSA": "Murphy USA", "OXY": "Occidental Petroleum", "PM": "Philip Morris International", "PSX": "Phillips 66",
    "VLO": "Valero Energy", "VRSN": "VeriSign", "WST": "West Pharmaceutical Services", "XOM": "Exxon Mobil",
}
MONO, SANS, DASH = r2b.MONO, r2b.SANS, r2b.DASH
pct, num, usd, minus, esc = r2b.pct, r2b.num, r2b.usd, r2b.minus, r2b.esc
table, title, caption = r2b.table, r2b.title, r2b.caption


def sign(v):
    return minus(f"{v:+,.0f}") if v else "0"


# ---------------------------------------------------------------- the portfolio entered in PRTU

def w_saa():
    h = json.loads((REPO / "data" / "holdings.json").read_text(encoding="utf-8"))
    r1 = next(r for r in h["rounds"] if r["id"] == "Round 1")
    return pd.Series({x["ticker"]: float(x["target_weight"]) for x in r1["holdings"] if x["ticker"] in ETFS})


def load_portfolio():
    """r7_portfolio.csv with PRTU's cash: positions, NAV, and the checks of plan step B13."""
    raw = pd.read_csv(TRADES, index_col=0)
    file_cash = float(raw.loc["CASH", "USD"])
    p = raw.drop(index="CASH").copy()
    sec = pd.read_csv(HOLD, index_col=0)["sector"]
    p["value"] = p["shares"] * p["price"]
    p["sector"] = [sec.get(t, "") if s == "Quant" else "" for t, s in zip(p.index, p["sleeve"])]
    problems = []
    if set(p["price date"]) != {PRICE_DATE}:
        problems.append(f"price dates {sorted(set(p['price date']))}, expected {PRICE_DATE}")
    if (p["shares"] < 0).any() or (p["shares"] % 1 != 0).any():
        problems.append("negative or fractional shares")
    if abs(file_cash - PRTU_CASH) > 0.10:
        problems.append(f"the file's cash {file_cash:,.2f} is not PRTU's {PRTU_CASH:,.2f} (± 0.10)")
    expect = {t: ("Round 2" if t in ROUND2 else "SAA + Macro" if t in MACRO else "SAA" if t in ETFS else "Quant") for t in p.index}
    bad = [t for t in p.index if p.loc[t, "sleeve"] != expect[t]]
    if bad:
        problems.append(f"sleeves not as in B13: {bad}")
    if set(ETFS + ROUND2) - set(p.index):
        problems.append(f"missing positions {sorted(set(ETFS + ROUND2) - set(p.index))}")
    if (p.loc[p["sleeve"] == "Quant", "sector"] == "").any():
        problems.append("a quant stock has no sector in r3_holdings.csv")
    net = float((p["trade"] * p["price"]).sum())
    if abs(net - (OLD_CASH - file_cash)) > 0.02:
        problems.append(f"trades net {net:,.2f} != old cash - new cash {OLD_CASH - file_cash:,.2f}")
    if (p["value"] - p["USD"]).abs().max() > 0.01:
        problems.append("shares x price differs from the USD column")
    if problems:
        raise SystemExit("r7_portfolio.csv does not add up:\n  " + "\n  ".join(problems))
    nav = float(p["value"].sum()) + PRTU_CASH
    p["w"] = p["value"] / nav
    saa = w_saa()
    frac = p.loc["VTI", "weight"] / saa["VTI"]                    # every SAA ETF at the same fraction of its SAA weight
    off = [t for t in ETFS if t not in MACRO and abs(p.loc[t, "weight"] / saa[t] - frac) > 1e-9]
    if off:
        raise SystemExit(f"SAA ETFs not at the same fraction of their SAA weight: {off}")
    macro = {t: p.loc[t, "weight"] - frac * saa[t] for t in MACRO}
    return p, nav, file_cash, frac, macro


def name(t):
    return NAMES.get(t) or t


def holdings_block(p, nav, frac, macro, qpage):
    head = [("Security", "left", "width:31%;"), ("Bloomberg ticker", "left"), ("Ccy", "left"), ("Sleeve", "left"),
            ("Shares", "right"), ("Trade", "right"), ("Price", "right"), ("Weight", "right")]
    rows = []
    for t in ETFS + ROUND2:
        x = p.loc[t]
        rows.append(([(esc(name(t)), SANS), (x["Bloomberg"], MONO), ("USD", SANS), (x["sleeve"], SANS), f'{x["shares"]:,.0f}',
                      sign(x["trade"]), num(x["price"]), pct(x["w"])], ""))
    q = p[p["sleeve"] == "Quant"]
    rows.append(([(f"Quant sleeve: {len(q)} stocks, page {qpage}", SANS), "", ("USD", SANS), ("Quant", SANS), "",
                  f"{int((q['trade'] > 0).sum())} buys", "", pct(q["w"].sum())], ""))
    rows.append(([(f"Cash, as entered in PRTU ({usd(PRTU_CASH, 2)})", SANS), "", ("USD", SANS), "", "", "", "",
                  pct(PRTU_CASH / nav)], "muted"))
    total = float(p["w"].sum()) + PRTU_CASH / nav
    rows.append(([(f"Total, the NAV ({usd(nav)})", SANS), "", ("USD", SANS), "", "", "", "", pct(total)], "total"))
    note = (f"Price date: close of Friday 27 November 2026 (Bloomberg), the same for every position; entered in Bloomberg PRTU on "
            f"{PRTU_DATE}, into the existing portfolio. Weight = shares × price / NAV. Whole shares, rounded down; the rest is cash: "
            f"USD {PRTU_CASH:,.2f} in PRTU (the trade list of macro notebook 02 §6 has USD 12,638.69, a USD 0.08 rounding difference). "
            f"Every SAA ETF sits at {pct(frac, 1)} of its SAA weight, so the SAA mix does not change; BNDX and BND also hold the macro "
            f"sleeve ({' + '.join(f'{t} {pct(v, 1)}' for t, v in macro.items())} of the NAV), each in one row.")
    return (title("Portfolio description, as entered in Bloomberg PRTU") + table(head, rows, size=10.5, pad=3.5)
            + caption(note))


def quant_block(p, nav):
    q = p[p["sleeve"] == "Quant"].copy()
    order = q["sector"].value_counts()
    q["k"] = q["sector"].map(lambda s: (-order[s], s))
    q = q.assign(nm=[name(t) for t in q.index]).sort_values(["k", "nm"])
    head = [("Security", "left", "width:31%;"), ("Bloomberg ticker", "left"), ("Ccy", "left"), ("Sector", "left"),
            ("Shares", "right"), ("Trade", "right"), ("Price", "right"), ("Weight", "right")]
    rows = [([(esc(x["nm"]), SANS), (x["Bloomberg"], MONO), ("USD", SANS), (esc(x["sector"]), SANS), f'{x["shares"]:,.0f}',
              sign(x["trade"]), num(x["price"]), pct(x["w"])], "") for _, x in q.iterrows()]
    rows.append(([(f"Quant sleeve, total ({usd(q['value'].sum())})", SANS), "", ("USD", SANS), "", "", "", "", pct(q["w"].sum())], "total"))
    return title(f"The quant sleeve: the {len(q)} stocks of the screen, in equal weights") + table(head, rows, size=10, pad=2.5)


def trades_block(p, file_cash):
    b, s = p[p["trade"] > 0], p[p["trade"] < 0]
    bq = b[b["sleeve"] == "Quant"]
    bo = [t for t in b.index if t not in bq.index]
    usd_b = float((b["trade"] * b["price"]).sum())
    usd_s = float(-(s["trade"] * s["price"]).sum())
    so = sorted(s.index, key=lambda t: (t not in ROUND2, ETFS.index(t) if t in ETFS else ROUND2.index(t)))
    bo = sorted(bo, key=lambda t: (t not in ROUND2, ETFS.index(t) if t in ETFS else 0))
    txt = (f"{len(b) + len(s)} trades, {len(b)} buys and {len(s)} sells, all entered together in PRTU on {PRTU_DATE} at the closes of "
           f"27 November. <strong style=\"font-weight:600;\">Buys, {usd(usd_b)}:</strong> the {len(bq)} quant stocks, "
           f"{', '.join(bo)}. <strong style=\"font-weight:600;\">Sells, {usd(usd_s)}:</strong> {', '.join(so)}. The Round 2 stocks go to "
           f"2% of the NAV each, so NVDA is topped up and PEP, ABBV and DRI are cut; the SAA ETFs go to the same fraction of their SAA "
           f"weight, and BNDX and BND add the macro sleeve. The cash goes from USD {OLD_CASH:,.2f} to USD {PRTU_CASH:,.2f}.")
    return (title("The trades for PRTU") + f'<p style="margin:0;font-size:12px;line-height:1.5;">{txt}</p>')


# ---------------------------------------------------------------- the risk table of macro notebook 02 §5

def risk_from_notebook():
    nb = json.loads(MACRO02.read_text(encoding="utf-8"))
    text, tables = [], []
    for c in nb["cells"]:
        for o in c.get("outputs", []) if c["cell_type"] == "code" else []:
            if o["output_type"] == "stream":
                text.append("".join(o["text"]))
            elif "text/html" in o.get("data", {}):
                tables.append("".join(o["data"]["text/html"]))
    text = "\n".join(text)
    tab = next((t for t in tables if "Round 3 with macro" in t), None)
    te = re.search(r"we invest w_M = ([\d.]+)% of the NAV \(([^)]*)\): TE = ([\d.]+)%", text)
    win = re.search(r"Months used: (\d+) \(([A-Z][a-z]{2} \d{4}) - ([A-Z][a-z]{2} \d{4})\)", text)
    if not (tab and te and win):
        raise SystemExit("macro notebook 02 §5: the risk table, the sizing line or the window is missing: run the notebook")
    rows = []
    for r in re.findall(r"<tr.*?</tr>", re.sub(r"<style.*?</style>", "", tab, flags=re.S), flags=re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, flags=re.S)]
        rows.append(cells)
    head, body = rows[0], {r[0]: r[1:] for r in rows[1:]}
    if head[1:] != ["SAA", "Round 3 before macro", "Round 3 with macro"]:
        raise SystemExit(f"macro notebook 02 §5: unexpected columns {head}")
    return body, te.group(3), te.group(1), te.group(2), win.groups()


def risk_block():
    body, te, w_m, split, (n, a, b) = risk_from_notebook()
    labels = [("Volatility (annual)", "Volatility, annual"), ("VaR 5%, 1 month", "1-month 5% VaR"),
              ("Tracking error vs SAA", "Tracking error vs the SAA")]
    head = [("", "left"), ("SAA", "right"), ("Before macro", "right"), ("With macro", "right")]
    rows = [([(lab, SANS)] + [minus(v) for v in body[k]], "") for k, lab in labels]
    note = (f"Macro notebook 02 §5: {n} monthly USD returns, {a} – {b}; VaR = 1.645 × σ / √12. Before macro: the Round 2 stocks "
            f"(8%) and the quant sleeve (12.5%); with macro: plus {w_m}% in {split}. The ex-ante tracking error is {te}%, within "
            f"the 7% budget; the portfolio's volatility and VaR are those of the SAA.")
    return title("Ex-ante risk against the SAA") + table(head, rows, size=11.5, pad=4) + caption(note)


# ---------------------------------------------------------------- the Round 2 performance (pages 9-10)

def points(x, d=2):
    return minus(f"{x * 100:+.{d}f}")


def spct(x, d=2):
    """Signed percentage; a value that rounds to zero prints as 0.00%, not as -0.00%."""
    return pct(0.0 if round(x * 100, d) == 0 else x, d, True)


def nav_chart2(perf):
    """The NAV of the portfolio and of the SAA alone, index 6 November = 100 (the style of the Round 2 report's Figure 1)."""
    t_, INK, MUTED, LINE_B, REF = r2b.t_, r2b.INK, r2b.MUTED, r2b.LINE_B, r2b.REF
    W, X0, X1, Y0, Y1 = 600, 40, 520, 10, 184
    s = perf["nav_series"]
    vals = [p["index"] for p in s] + [p["saa_index"] for p in s] + [100]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.12 or 0.5
    lo, hi = lo - pad, hi + pad
    step = r2b.nice_step(hi - lo)
    X = lambda i: X0 + i / max(len(s) - 1, 1) * (X1 - X0)
    Y = lambda v: Y1 - (v - lo) / (hi - lo) * (Y1 - Y0)
    body = ""
    v = (int(lo / step) + 1) * step
    while v < hi:
        body += f'<line x1="{X0}" x2="{X1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{LINE_B}" stroke-width="0.8"></line>'
        body += t_(32, Y(v) + 3, f"{v:.1f}", "end")
        v += step
    for i in sorted({0, len(s) - 1, *range(0, len(s), 5)}):
        body += t_(X(i), 202, pd.Timestamp(s[i]["date"]).strftime("%d.%m"))
    for key, colour, width, dash in (("saa_index", REF, 1.4, ' stroke-dasharray="5 4"'), ("index", INK, 2, "")):
        pts = " ".join(f"{X(i):.1f},{Y(p[key]):.1f}" for i, p in enumerate(s))
        body += f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="{width}"{dash}></polyline>'
    a, b = s[-1]["index"], s[-1]["saa_index"]
    ya, yb = Y(a), Y(b)
    if abs(ya - yb) < 11:                                         # keep the two end labels apart
        ya, yb = (ya - 6, yb + 6) if ya < yb else (ya + 6, yb - 6)
    body += t_(X1 + 6, ya + 3, f"Portfolio {a:.2f}", "start", 10, INK, "Geist")
    body += t_(X1 + 6, yb + 3, f"SAA alone {b:.2f}", "start", 10, MUTED, "Geist")
    return f'<svg viewBox="0 0 {W} 210" style="width:100%;height:auto;display:block;overflow:visible;">{body}</svg>'


def r2_blocks(perf):
    m, s, a, ea, n = perf["metrics"], perf["saa"], perf["active"], perf["ex_ante_start"], perf["trading_days"]
    mio = lambda x: f"{x / 1e6:.1f}M"
    b = {"r2-stats": r2b.stat_row([
        ("Return", pct(m["total_return"], 2, True), f'USD {mio(perf["nav_start"])} → {mio(perf["nav_end"])}'),
        ("Realised volatility", pct(m["realised_vol"]), f"{n} daily returns · ex ante {pct(ea['vol'])}"),
        ("Sharpe ratio", num(m["sharpe"]), f"{n} daily returns · 1-month T-bill"),
        ("SAA alone", pct(s["total_return"], 2, True), f"same closes · deviation {points(a['return'])} points")])}
    legend = [("Portfolio", f"display:inline-block;width:14px;height:2px;background:{r2b.INK};"),
              ("SAA alone", f"display:inline-block;width:14px;height:0;border-top:1.5px dashed {r2b.REF};")]
    b["r2-figure"] = r2b.figure("NAV, index 6 November = 100", legend, nav_chart2(perf))
    dates = f"{pd.Timestamp(perf['start_date']):%d.%m.%y}–{pd.Timestamp(perf['as_of']):%d.%m.%y}"
    head = [("", "left", "width:40%;"), ("Round 2 portfolio", "right"), ("SAA alone", "right"), ("Difference", "right")]
    dd = lambda x: f"{pd.Timestamp(x['max_drawdown_from']):%d.%m} → {pd.Timestamp(x['max_drawdown_to']):%d.%m}"
    rows = [([(f"Return, {dates}", SANS), pct(m["total_return"], 2, True), pct(s["total_return"], 2, True),
              f"{points(a['return'])} points"], ""),
            ([("Volatility, realised, annualised", SANS), pct(m["realised_vol"]), pct(s["realised_vol"]),
              f"{points(m['realised_vol'] - s['realised_vol'])} points"], ""),
            ([("Sharpe ratio", SANS), num(m["sharpe"]), num(s["sharpe"]), minus(f"{m['sharpe'] - s['sharpe']:+.2f}")], ""),
            ([(f"Maximum drawdown ({dd(m)})", SANS), pct(m["max_drawdown"]), pct(s["max_drawdown"]),
              f"{points(m['max_drawdown'] - s['max_drawdown'])} points"], ""),
            ([("Tracking error against the SAA, realised", SANS), pct(a["realised_te"]), DASH, f"ex ante {pct(ea['te'])}"], ""),
            ([("Ex-ante volatility, 6 November", SANS), pct(ea["vol"]), pct(ea["vol_saa"]),
              f"{points(ea['vol'] - ea['vol_saa'])} points"], ""),
            ([("1-month 5% VaR, ex ante, 6 November", SANS), pct(ea["var_1m_95"]), pct(ea["var_saa"]),
              f"{points(ea['var_1m_95'] - ea['var_saa'])} points"], "")]
    b["r2-table"] = (title("Performance and risk, against the SAA alone") + table(head, rows, size=11.5, pad=4)
                     + caption(f"{n} trading days, closes. Volatility, Sharpe ratio and tracking error are annualised from {n} daily "
                               "returns, fewer than the 20 our website waits for: indicative only. Sharpe ratio on returns in excess of "
                               "the 1-month T-bill (FRED DGS1MO). SAA alone: the NAV of 6 November at the SAA weights of Round 1, held. "
                               f"Ex ante: the Round 2 report, 60 monthly returns ({ea['window'][0]} – {ea['window'][1]})."))
    head = [("Position", "left", "width:24%;"), ("Shares", "right"), ("Price 06.11", "right"), ("Price 27.11", "right"),
            ("Weight 06.11", "right"), ("SAA weight", "right"), ("Return", "right"), ("Contribution", "right"),
            ("Against the SAA", "right")]
    rows = []
    groups = {g["name"]: g for g in perf["groups"]}
    for gname, sleeve in (("SAA ETFs", "SAA"), ("Round 2 stocks", "Round 2")):
        g = groups[gname]
        rows.append((f"{gname} · {pct(g['weight_start'])} of the NAV (SAA alone {pct(g['saa_weight'], 0)}) · return "
                     f"{pct(g['return'], 2, True)} · contribution {points(g['contribution'])} · against the SAA "
                     f"{points(g['active_contribution'])} points", "group"))
        for p in [x for x in perf["positions"] if x["sleeve"] == sleeve]:
            rows.append(([(f'<span style="{MONO}font-weight:600;">{p["ticker"]}</span> {esc(name(p["ticker"]))}', SANS),
                          f'{p["shares_start"]:,.0f}', num(p["price_start"]), num(p["price_now"]), pct(p["weight_start"]),
                          pct(p["saa_weight"]), spct(p["return"]), spct(p["contribution"]),
                          spct(p["active_contribution"])], ""))
    rows.append(([(f"Cash ({usd(perf['cash'], 2)})", SANS), "", "", "", pct(perf["cash"] / perf["nav_start"]), pct(0),
                  pct(0, 2, True), pct(0, 2, True), pct(0, 2, True)], "muted"))
    rows.append(([("Portfolio", SANS), "", "", "", pct(1), pct(1), pct(m["total_return"], 2, True), pct(m["total_return"], 2, True),
                  pct(a["return"], 2, True)], "total"))
    b["r2-attribution"] = (title("Positions and contribution to the return, 6 to 27 November") + table(head, rows, size=10.5, pad=3.5)
                           + caption("Return of each position with dividends reinvested (none went ex in the period). Contribution = change "
                                     "in the value of the position / NAV on 6 November: they add up to the return of the portfolio. Against "
                                     "the SAA = (weight − SAA weight) × return: they add up to the return of the portfolio minus that of "
                                     f"the SAA alone, {points(a['return'])} points."))
    b["r2-contribution"] = r2b.figure("Contribution, by position", [], contribution_chart2(perf))
    return b


def contribution_chart2(perf):
    """Contribution of each position to the return, horizontal bars from zero; narrow, to sit beside the text."""
    t_, INK, LINE_B = r2b.t_, r2b.INK, r2b.LINE_B
    rows = sorted([p for p in perf["positions"] if p["shares_start"]], key=lambda p: p["contribution"], reverse=True)
    lim = max(abs(p["contribution"]) for p in rows) * 1.45 or 0.001      # room for the value labels
    W, X0, X1, top, rh = 330, 40, 322, 4, 15.5
    X = lambda c: X0 + (c + lim) / (2 * lim) * (X1 - X0)
    H = top + rh * len(rows) + 18
    step = r2b.nice_step(2 * lim, 4)
    body = ""
    v = -int(lim / step) * step
    while v <= lim + 1e-12:
        x = X(v)
        body += (f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{top + rh * len(rows)}" '
                 f'stroke="{INK if abs(v) < 1e-12 else LINE_B}" stroke-width="0.8"></line>')
        body += t_(x, H - 3, minus(f"{v * 100:+.1f}%" if abs(v) > 1e-12 else "0"), size=8.5)
        v += step
    for i, p in enumerate(rows):
        y = top + i * rh + 3
        x0, x1 = sorted((X(0), X(p["contribution"])))
        body += t_(X0 - 6, y + 8.5, p["ticker"], "end", 9, INK)
        body += f'<rect x="{x0:.1f}" y="{y:.1f}" width="{max(x1 - x0, 0.6):.1f}" height="10" fill="{INK}"></rect>'
        right = p["contribution"] >= 0
        body += t_((x1 + 4) if right else (x0 - 4), y + 8.5, pct(p["contribution"], 2, True), "start" if right else "end", 8.5)
    return f'<svg viewBox="0 0 {W} {H:.0f}" style="width:100%;height:auto;display:block;overflow:visible;">{body}</svg>'


# ---------------------------------------------------------------- assemble

def replace_block(doc, name_, content, required=True):
    pat = re.compile(rf"(<!-- auto:{re.escape(name_)} -->)[\s\S]*?(<!-- /auto:{re.escape(name_)} -->)")
    if not pat.search(doc):
        if required:
            raise SystemExit(f"{SOURCE.name}: no <!-- auto:{name_} --> block")
        return doc, False
    return pat.sub(lambda m: f"{m.group(1)}\n{content}\n{m.group(2)}", doc, count=1), True


def assemble():
    doc = SOURCE.read_text(encoding="utf-8")
    p, nav, file_cash, frac, macro = load_portfolio()
    labels = [re.search(r'data-screen-label="([^"]*)"', x).group(1) for x in r2b.sections(doc)]
    qpage = next(i for i, lab in enumerate(labels, 1) if "Quant positions" in lab)     # the page of the quant stocks
    blocks = {"r3-holdings": holdings_block(p, nav, frac, macro, qpage), "r3-risk": risk_block(),
              "r3-quant": quant_block(p, nav), "r3-trades": trades_block(p, file_cash)}
    for k, v in blocks.items():
        doc, _ = replace_block(doc, k, v)
    perf_path = FIGURES / "round3-round2_performance.json"
    filled_r2 = False
    if perf_path.exists():
        perf = json.loads(perf_path.read_text(encoding="utf-8"))
        for k, v in r2_blocks(perf).items():
            doc, filled = replace_block(doc, k, v)
            filled_r2 = filled_r2 or filled
    doc, total = r2b.renumber(doc)
    if doc != SOURCE.read_text(encoding="utf-8"):                 # keep the file's date when nothing changed (PDF check)
        SOURCE.write_text(doc, encoding="utf-8", newline="\n")
    print(f"{SOURCE.relative_to(REPO)}: {total} pages; portfolio of {PRICE_DATE}: {len(p)} positions, NAV {usd(nav, 2)} "
          f"(PRTU cash {usd(PRTU_CASH, 2)}); Round 2 performance {'filled' if filled_r2 else 'not filled'}")
    return p, nav


def write_xlsx(p, nav):
    """The portfolio description as a workbook: the same positions, trades and risk as pages 12-13."""
    body, te, w_m, split, (n, a, b) = risk_from_notebook()
    order = ETFS + ROUND2 + sorted(p.index[p["sleeve"] == "Quant"], key=lambda t: (p.loc[t, "sector"], name(t)))
    port = pd.DataFrame([{"Security": name(t), "Bloomberg ticker": p.loc[t, "Bloomberg"], "Currency": "USD",
                          "Sleeve": p.loc[t, "sleeve"], "Sector": p.loc[t, "sector"] or None, "Shares": int(p.loc[t, "shares"]),
                          "Price (USD)": float(p.loc[t, "price"]), "Price date": PRICE_DATE,
                          "Value (USD)": round(float(p.loc[t, "value"]), 2), "Weight": float(p.loc[t, "w"])} for t in order])
    port.loc[len(port)] = {"Security": "Cash, as entered in PRTU", "Bloomberg ticker": None, "Currency": "USD", "Sleeve": None,
                           "Sector": None, "Shares": None, "Price (USD)": None, "Price date": None,
                           "Value (USD)": PRTU_CASH, "Weight": PRTU_CASH / nav}
    port.loc[len(port)] = {"Security": "Total (NAV)", "Bloomberg ticker": None, "Currency": "USD", "Sleeve": None, "Sector": None,
                           "Shares": None, "Price (USD)": None, "Price date": None, "Value (USD)": round(nav, 2),
                           "Weight": float(p["w"].sum()) + PRTU_CASH / nav}
    tr = pd.DataFrame([{"Bloomberg ticker": p.loc[t, "Bloomberg"], "Security": name(t), "Side": "Buy" if p.loc[t, "trade"] > 0 else "Sell",
                        "Shares before (Round 2)": int(p.loc[t, "old shares"]), "Trade": int(p.loc[t, "trade"]),
                        "Shares after": int(p.loc[t, "shares"]), "Price (USD)": float(p.loc[t, "price"]),
                        "Trade value (USD)": round(float(p.loc[t, "trade"] * p.loc[t, "price"]), 2)}
                       for t in order if p.loc[t, "trade"] != 0])
    risk = pd.DataFrame({"": ["Volatility, annual", "1-month 5% VaR", "Tracking error vs the SAA"],
                         "SAA": body["Volatility (annual)"][:1] + body["VaR 5%, 1 month"][:1] + body["Tracking error vs SAA"][:1],
                         "Before macro": [body[k][1] for k in ("Volatility (annual)", "VaR 5%, 1 month", "Tracking error vs SAA")],
                         "With macro": [body[k][2] for k in ("Volatility (annual)", "VaR 5%, 1 month", "Tracking error vs SAA")]})
    about = pd.DataFrame({"Matterhorn Capital Management · AMC 2026 Round 3 · Group 3": [
        "Portfolio description: the complete portfolio after the Round 3 trades, as entered in Bloomberg PRTU on 28 November 2026.",
        "Prices: closes of Friday 27 November 2026 (Bloomberg), the same date for every position. All positions are in USD.",
        f"NAV: USD {nav:,.2f} = positions at the 27 Nov closes + cash USD {PRTU_CASH:,.2f} (as entered in PRTU).",
        f"Ex-ante tracking error against the SAA: {te}% (budget 7%), macro notebook 02 §5, {n} monthly USD returns {a} – {b}.",
        "Source: Round 3 AMC/Macro/Macro TA - copy/r7_portfolio.csv (macro notebook 02 §6); report pages 12-13 show the same tables.",
        "Built by scripts/build_round3_report.py --xlsx."]})
    XLSX.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(XLSX, engine="openpyxl") as w:
        port.to_excel(w, sheet_name="Portfolio", index=False)
        tr.to_excel(w, sheet_name="Trades", index=False)
        risk.to_excel(w, sheet_name="Risk", index=False)
        about.to_excel(w, sheet_name="About", index=False)
        for ws in w.book.worksheets:
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(60, max(10, max(len(str(c.value or "")) for c in col) + 2))
        ws = w.book["Portfolio"]
        for r in ws.iter_rows(min_row=2):
            r[9].number_format = "0.00%"
            r[8].number_format = "#,##0.00"
            r[5].number_format = "#,##0"
    print(f"wrote {XLSX.relative_to(REPO)}: {len(port) - 2} positions, cash, total; {len(tr)} trades")


def main():
    ap = argparse.ArgumentParser(description="Fill the Round 3 report's generated blocks and export it.")
    ap.add_argument("--xlsx", action="store_true", help=f"also write {XLSX.relative_to(REPO)}")
    ap.add_argument("--pdf", action="store_true", help=f"also export {PDF.relative_to(REPO)} (check_report.py)")
    args = ap.parse_args()
    p, nav = assemble()
    if args.xlsx:
        write_xlsx(p, nav)
    if args.pdf:
        r = subprocess.run([sys.executable, str(REPO / "scripts" / "check_report.py"), str(SOURCE), "--pdf", str(PDF)], cwd=REPO)
        sys.exit(r.returncode)


if __name__ == "__main__":
    main()
