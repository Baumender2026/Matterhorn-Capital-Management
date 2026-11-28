#!/usr/bin/env python3
"""Write the Round 3 entry of data/holdings.json, so the website tracks the portfolio entered in PRTU (plan step C6).

    python3 scripts/round3_holdings.py

Shares: Round 3 AMC/Macro/Macro TA - copy/r7_portfolio.csv (macro notebook 02 §6), the list entered in Bloomberg PRTU on
28 Nov 2026 at the closes of 27 Nov 2026; the cash is PRTU's, USD 12,638.61 (the file has 12,638.69).
Target weights: the file's. Target risk contribution = w_i (V w)_i / w'V w at the target weights, with V = 12 x the
covariance of the 60 monthly excess returns of Nov 2021 - Oct 2026 (Quant/Strategy/r3_prices.csv and r3_rf.csv): the risk
model of the notebooks and of the report, so the ex-ante volatility must match macro notebook 02 §5 (8.4%).
Only the Round 3 entry of holdings.json is rewritten, in the file's own layout; the earlier rounds are left as they are.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_round3_report import NAMES, PRTU_CASH, ETFS, ROUND2      # noqa: E402

REPO = Path(__file__).resolve().parent.parent
HOLDINGS = REPO / "data" / "holdings.json"
R3 = REPO / "Round 3 AMC"
TRADES = R3 / "Macro" / "Macro TA - copy" / "r7_portfolio.csv"
PRICES, RF = R3 / "Quant" / "Strategy" / "r3_prices.csv", R3 / "Quant" / "Strategy" / "r3_rf.csv"
WINDOW = ("2021-11-30", "2026-10-31")
VOL_NOTEBOOK = 0.084                                              # macro 02 §5, "Round 3 with macro", one decimal


def main():
    cfg = json.loads(HOLDINGS.read_text(encoding="utf-8"))
    r1 = next(r for r in cfg["rounds"] if r["id"] == "Round 1")
    classes = {h["ticker"]: h["asset_class"] for h in r1["holdings"]}
    p = pd.read_csv(TRADES, index_col=0).drop(index="CASH")
    order = ETFS + ROUND2 + sorted(t for t in p.index if t not in ETFS + ROUND2)
    p = p.loc[order]
    nav = float((p["shares"] * p["price"]).sum()) + PRTU_CASH

    px = pd.read_csv(PRICES, index_col=0, parse_dates=True)
    rf = pd.read_csv(RF, index_col=0, parse_dates=True)["rf"]
    ex = px[order].pct_change().sub(rf, axis=0).loc[WINDOW[0]:WINDOW[1]]
    if len(ex) != 60 or ex.isna().any().any():
        raise SystemExit(f"risk model: {len(ex)} months, {int(ex.isna().sum().sum())} missing returns (need 60, none missing)")
    V = 12 * ex.cov().values
    w = p["weight"].values
    vol = float(np.sqrt(w @ V @ w))
    rc = w * (V @ w) / (w @ V @ w)
    if abs(round(vol, 3) - VOL_NOTEBOOK) > 0.0005:
        raise SystemExit(f"ex-ante volatility {vol:.4f} does not round to macro 02's {VOL_NOTEBOOK:.1%}")

    name_w = max(len(json.dumps(NAMES[t])) for t in order) + 1
    lines = []
    for i, t in enumerate(order):
        cls = classes.get(t, "Equity")                            # the Round 2 and quant stocks are equity
        lines.append("        { " + f'"ticker": {json.dumps(t) + ",":<8}"name": {json.dumps(NAMES[t]) + ",":<{name_w}} '
                     f'"asset_class": {json.dumps(cls) + ",":<14}"shares": {int(p.loc[t, "shares"]):<7}, '
                     f'"target_weight": {p.loc[t, "weight"]:.6f}, "target_risk_contribution": {rc[i]:.4f} }}'
                     + ("," if i < len(order) - 1 else ""))
    lines = [re.sub(r'"shares": (\d+)(\s*),', lambda m: f'"shares": {m.group(1)},{m.group(2)}', x) for x in lines]
    source = ("Round 3 report, portfolio description (pages 12-13): Round 3 AMC/Macro/Macro TA - copy/r7_portfolio.csv "
              "(macro notebook 02 §6), entered in Bloomberg PRTU on 28 Nov 2026 at the closes of 27 Nov 2026; cash USD 12,638.61 "
              "as in PRTU (the file has 12,638.69). Target weights: the file's. Target risk contribution = w_i(Vw)_i / w'Vw at "
              "the target weights, V = 12 x cov of the 60 monthly excess returns Nov 2021 - Oct 2026 (r3_prices.csv, r3_rf.csv: "
              f"the report's risk model, ex-ante volatility {vol:.2%})")
    entry = ("    {\n"
             '      "id": "Round 3",\n'
             '      "start_date": "2026-11-27",\n'
             f'      "starting_nav": {nav:.2f},\n'
             f'      "cash": {PRTU_CASH:.2f},\n'
             f'      "source": {json.dumps(source, ensure_ascii=False)},\n'
             '      "holdings": [\n' + "\n".join(lines) + "\n      ]\n"
             "    }")
    text = HOLDINGS.read_text(encoding="utf-8")
    m = re.search(r'    \{\n      "id": "Round 3",[\s\S]*?\n    \}(?=\n  \]\n\}\s*$)', text)
    if not m:
        raise SystemExit("data/holdings.json: the Round 3 entry is not the last entry of rounds")
    new = text[:m.start()] + entry + text[m.end():]
    json.loads(new)                                               # still valid JSON
    HOLDINGS.write_text(new, encoding="utf-8", newline="\n")
    print(f"data/holdings.json: Round 3 from 2026-11-27, {len(order)} holdings, cash USD {PRTU_CASH:,.2f}, "
          f"NAV USD {nav:,.2f}; ex-ante volatility {vol:.2%}; risk contributions add up to {rc.sum():.4f}")


if __name__ == "__main__":
    main()
