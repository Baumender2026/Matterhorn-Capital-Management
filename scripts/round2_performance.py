#!/usr/bin/env python3
"""Round 2 results for the Round 3 report: the performance of the Round 2 portfolio from its start (close of Friday
6 November 2026) to a date, against the SAA alone, and what each position contributed. The guidelines allow "the
Bloomberg function PORT or your own computation"; this is our own, with the website's calculations
(scripts/update_portfolio.py), as scripts/round1_performance.py did for Round 1 in the Round 2 report:
same prices (Yahoo closes), dividends reinvested at the close before the ex-date as in Bloomberg PRTU, same T-bill.

    python scripts/round2_performance.py --end 2026-11-27    final: the guidelines measure Round 2 to Friday 27 November

The SAA alone: the Round 2 starting NAV invested at the SAA weights of Round 1 (data/holdings.json, scaled to add up
to 1), at the same closes, held to the end with the same dividend rule. The tactical deviation is the difference:
R_portfolio - R_SAA = sum over positions of (weight at the start - SAA weight) x return of the position.

Writes runs/round3/<as-of>/round2_performance.json; promote it with scripts/promote.py.
Stops if the closes do not match Bloomberg's (the prices of the Round 2 and Round 3 trades), if the numbers do not match
data/portfolio.json for the same date, or if the contributions do not add up to the returns.
"""

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import update_portfolio as up                                     # noqa: E402

REPO = Path(__file__).resolve().parent.parent
HOLDINGS, SITE = REPO / "data" / "holdings.json", REPO / "data" / "portfolio.json"
RUNS = REPO / "runs" / "round3"
ROUND2_PF = REPO / "report" / "figures" / "round2-portfolio.json"       # the Round 2 report: PRTU prices of 6 Nov, ex-ante risk
TRADES = REPO / "Round 3 AMC" / "Macro" / "Macro TA - copy" / "r7_portfolio.csv"   # Bloomberg closes of 27 Nov
TOL_PX = 0.01                                                     # USD: Yahoo and Bloomberg closes must agree to the cent


def r(x, d=8):
    return None if x is None else round(float(x), d)


def stats(nav, rf):
    """Return, realised volatility and Sharpe (daily, annualised), maximum drawdown and its dates."""
    daily = nav.pct_change().iloc[1:]
    index = 100 * nav / nav.iloc[0]
    dd = index / index.cummax() - 1
    trough = dd.idxmin()
    peak = index.loc[:trough].idxmax()
    vol = float(daily.std(ddof=1) * math.sqrt(up.TRADING_DAYS)) if len(daily) >= 2 else None
    sharpe = None
    if rf is not None and len(daily) >= 2:
        rf_d = rf.reindex(rf.index.union(daily.index)).ffill().reindex(daily.index) / 100.0 / up.TRADING_DAYS
        if not rf_d.isna().any():
            ex = daily - rf_d
            sharpe = float(ex.mean() / ex.std(ddof=1) * math.sqrt(up.TRADING_DAYS)) if ex.std(ddof=1) > 0 else None
    return {"total_return": r(nav.iloc[-1] / nav.iloc[0] - 1), "realised_vol": r(vol), "sharpe": r(sharpe),
            "max_drawdown": r(float(dd.min())), "max_drawdown_from": peak.date().isoformat(),
            "max_drawdown_to": trough.date().isoformat()}, daily


def compare_closes(px, day, ref, what):
    bad = [f"{t}: Yahoo {px.loc[day, t]:.4f}, Bloomberg {ref[t]:.4f}" for t in ref if abs(px.loc[day, t] - ref[t]) > TOL_PX]
    if bad:
        raise SystemExit(f"Closes of {day.date()} differ from {what}:\n  " + "\n  ".join(bad))


def compare_with_site(out):
    """The same numbers as the website, while it shows Round 2 ending on the same date."""
    site = json.loads(SITE.read_text(encoding="utf-8")) if SITE.exists() else {}
    row = next((x for x in site.get("rounds", []) if x.get("id") == "Round 2"), None)
    if not row or row.get("end_date") != out["as_of"]:
        return f"not compared: data/portfolio.json shows Round 2 to {row and row.get('end_date')}"
    pairs = [("start NAV", out["nav_start"], row["start_nav"], 0.01), ("end NAV", out["nav_end"], row["end_nav"], 0.01),
             ("return", out["metrics"]["total_return"], row["return"], 1e-6)]
    bad = [f"{n}: {a} here, {b} on the site" for n, a, b, tol in pairs if abs(a - b) > tol]
    if bad:
        raise SystemExit("Does not match data/portfolio.json for the same date:\n  " + "\n  ".join(bad))
    return "matches data/portfolio.json"


def main():
    ap = argparse.ArgumentParser(description="Round 2 performance, the SAA alone and the attribution, for the Round 3 report.")
    ap.add_argument("--end", required=True, help="Last date, YYYY-MM-DD (final: 2026-11-27)")
    ap.add_argument("--out", help="Output file. Default: runs/round3/<as-of>/round2_performance.json")
    args = ap.parse_args()

    cfg, rounds = up.load_config(HOLDINGS)
    r1 = next(x for x in rounds if x["id"] == "Round 1")
    r2 = next(x for x in rounds if x["id"] == "Round 2")
    end = pd.Timestamp(args.end)
    r2 = {**r2, "next_start": None}                               # measure Round 2 to --end, whatever comes next
    w_saa = pd.Series({h["ticker"]: float(h["target_weight"]) for h in r1["holdings"] if float(h["target_weight"]) > 0})
    w_saa = w_saa / w_saa.sum()                                   # 0.9999 in holdings.json (BIL's 0.01% went to 0)
    tickers = [h["ticker"] for h in r2["holdings"]]
    if set(w_saa.index) - set(tickers):
        raise SystemExit(f"SAA ETFs not in Round 2: {sorted(set(w_saa.index) - set(tickers))}")

    ny_now = datetime.now(ZoneInfo("America/New_York"))
    today = pd.Timestamp(ny_now.date())
    close, adj, div = up.download_prices(tickers, r2["start"] - pd.Timedelta(days=10), end + pd.Timedelta(days=1))
    keep = close.index <= end
    close, adj, div = close[keep], adj[adj.index.isin(close.index)], div[div.index.isin(close.index)]
    as_of = close[tickers].dropna().index.max()
    if as_of != end:
        raise SystemExit(f"No common close on {end.date()} (latest {as_of.date()})")

    # Yahoo's closes must be Bloomberg's: the 6 Nov prices of the Round 2 entry, the 27 Nov prices of the Round 3 trades
    pf2 = json.loads(ROUND2_PF.read_text(encoding="utf-8"))
    bbg6 = {**{e["ticker"]: float(e["price"]) for e in pf2["etfs"] if e["ticker"] in tickers},
            **{s["ticker"]: float(s["price"]) for s in pf2["stocks"]}}
    compare_closes(close, r2["start"], bbg6, "the Round 2 entry (report/figures/round2-portfolio.json)")
    if end == pd.Timestamp("2026-11-27"):
        bbg27 = pd.read_csv(TRADES, index_col=0)["price"].drop("CASH")
        compare_closes(close, end, {t: float(bbg27[t]) for t in tickers}, "Bloomberg (r7_portfolio.csv)")

    nav, cash, mv, px, units = up.round_nav(r2, close, div, as_of)
    saa_round = {"id": "SAA alone", "start": r2["start"], "next_start": None, "cash": 0.0, "dividends": r2.get("dividends", []),
                 "holdings": [{"ticker": t, "shares": float(nav.iloc[0]) * w / float(px.loc[r2["start"], t])} for t, w in w_saa.items()]}
    nav_s, _, mv_s, _, units_s = up.round_nav(saa_round, close, div, as_of)

    rf, rf_source = up.download_rf(range(r2["start"].year, today.year + 1))
    m, daily = stats(nav, rf)
    ms, daily_s = stats(nav_s, rf)
    active = daily - daily_s
    nav0, nav1 = float(nav.iloc[0]), float(nav.iloc[-1])

    positions = []
    for h in r2["holdings"]:
        t = h["ticker"]
        mv0, mv1 = float(mv[t].iloc[0]), float(mv[t].iloc[-1])
        ret = mv1 / mv0 - 1 if mv0 else 0.0
        w0, ws = mv0 / nav0, float(w_saa.get(t, 0.0))
        positions.append({
            "ticker": t, "name": h["name"], "asset_class": h["asset_class"], "sleeve": "SAA" if t in w_saa.index else "Round 2",
            "shares_start": float(h["shares"]), "shares_now": r(units[t].iloc[-1], 4),
            "price_start": r(px[t].iloc[0], 4), "price_now": r(px[t].iloc[-1], 4),
            "value_start": r(mv0, 2), "value_now": r(mv1, 2), "weight_start": r(w0), "weight_now": r(mv1 / nav1),
            "return": r(ret),                                     # total return of the position, dividends included
            "contribution": r((mv1 - mv0) / nav0),                # to the return of the portfolio
            "saa_weight": r(ws), "active_weight": r(w0 - ws),
            "active_contribution": r((w0 - ws) * ret),            # to the return against the SAA alone
        })
    gap = sum(p["contribution"] for p in positions) - m["total_return"]
    gap_a = sum((p["weight_start"] - p["saa_weight"]) * p["return"] for p in positions) - (m["total_return"] - ms["total_return"])
    if abs(gap) > 1e-7 or abs(gap_a) > 1e-7:
        raise SystemExit(f"The contributions do not add up: gap {gap:.3e} (return), {gap_a:.3e} (against the SAA)")

    groups = []
    for g in ("SAA", "Round 2"):
        ps = [p for p in positions if p["sleeve"] == g]
        groups.append({"name": "SAA ETFs" if g == "SAA" else "Round 2 stocks",
                       "weight_start": r(sum(p["weight_start"] for p in ps)), "weight_now": r(sum(p["weight_now"] for p in ps)),
                       "saa_weight": r(sum(p["saa_weight"] for p in ps)), "contribution": r(sum(p["contribution"] for p in ps)),
                       "active_contribution": r(sum(p["active_contribution"] for p in ps)),
                       "return": r(sum(p["value_now"] for p in ps) / sum(p["value_start"] for p in ps) - 1)})
    risk = pf2["risk"]
    out = {
        "about": "Round 2 performance from its start to as_of, against the SAA alone, written by scripts/round2_performance.py "
                 "with the website's calculations (scripts/update_portfolio.py).",
        "round": "Round 2", "start_date": r2["start"].date().isoformat(), "as_of": as_of.date().isoformat(),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "currency": "USD",
        "prices": "Yahoo Finance closes, equal to Bloomberg's on 6 and 27 Nov 2026 (checked to USD 0.01); dividends reinvested "
                  "at the close before the ex-date, as in Bloomberg PRTU",
        "nav_start": r(nav0, 2), "nav_end": r(nav1, 2), "cash": r(cash.iloc[-1], 2), "trading_days": len(daily),
        "metrics": {**m, "rf_source": rf_source, "min_days_for_stats": up.MIN_STATS_DAYS},
        "ex_ante_start": {"vol": r(risk["vol_new"]), "var_1m_95": r(risk["var_new"]), "te": r(risk["te"]), "vol_saa": r(risk["vol_saa"]),
                          "var_saa": r(risk["var_saa"]), "window": risk["window"], "source": "Round 2 report (report/figures/round2-portfolio.json)"},
        "saa": {"weights": {t: r(w) for t, w in w_saa.items()}, "nav_end": r(nav_s.iloc[-1], 2), **{k: v for k, v in ms.items()},
                "return": ms["total_return"], "cash_active": 0.0},
        "active": {"return": r(m["total_return"] - ms["total_return"]),
                   "realised_te": r(float(active.std(ddof=1) * math.sqrt(up.TRADING_DAYS))) if len(active) >= 2 else None},
        "positions": positions, "groups": groups,
        "nav_series": [{"date": d.date().isoformat(), "nav": r(v, 2), "index": r(100 * v / nav0, 6),
                        "saa_index": r(100 * float(nav_s[d]) / float(nav_s.iloc[0]), 6)} for d, v in nav.items()],
    }
    out["checks"] = {"contributions_add_up": True, "closes_match_bloomberg": True, "site": compare_with_site(out)}

    path = Path(args.out) if args.out else RUNS / out["as_of"] / "round2_performance.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"Round 2, {out['start_date']} to {out['as_of']} ({len(daily)} daily returns): return {m['total_return']:+.2%}, "
          f"volatility {m['realised_vol']:.2%}, Sharpe {m['sharpe']:.2f}, max drawdown {m['max_drawdown']:.2%}")
    print(f"  SAA alone: return {ms['total_return']:+.2%}, volatility {ms['realised_vol']:.2%}; tactical deviation "
          f"{out['active']['return'] * 100:+.2f} points; realised TE {out['active']['realised_te']:.2%}")
    for g in groups:
        print(f"  {g['name']}: weight {g['weight_start']:.2%} (SAA {g['saa_weight']:.2%}), return {g['return']:+.2%}, "
              f"contribution {g['contribution'] * 100:+.2f}, against the SAA {g['active_contribution'] * 100:+.2f} points")
    print(f"  check: {out['checks']['site']}; wrote {path.relative_to(REPO) if path.is_relative_to(REPO) else path}")


if __name__ == "__main__":
    main()
