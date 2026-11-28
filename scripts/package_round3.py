#!/usr/bin/env python3
"""Build the Round 3 code delivery: report/pdf/Matterhorn_Round3_Code.zip (plan step C5).

    python3 scripts/package_round3.py

The zip keeps the folders of Round 3 AMC/, so every notebook finds its inputs where it reads them:
quant 01 and 02 with their CSVs and Bloomberg files, macro 01, 03b, 04 and 02 with the r7_*.csv files and Data/.
Left out: 03_strategy_A_regimes.ipynb (superseded by 03b: its table uses the whole sample), notes and plans.
A short HOW TO RUN.txt at the top gives the order of the notebooks.
"""
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
R3 = REPO / "Round 3 AMC"
OUT = REPO / "report" / "pdf" / "Matterhorn_Round3_Code.zip"
Q, M = "Quant/Strategy", "Macro/Macro TA - copy"
FILES = (["README.md", "save_bloomberg_values.py", "Macro/Market_Outlook_27nov.xlsx",
          f"{Q}/01_bloomberg_data.ipynb", f"{Q}/02_round3_lecture.ipynb", f"{Q}/README.md",
          f"{Q}/AMC 2026 Round 3 - Quant strategy in Bloomberg.pdf",
          f"{Q}/Data/r3_bloomberg_values.xlsx", f"{Q}/Bloomberg template/r3_bloomberg.xlsx",
          "Quant/Data/Tested Strategies.xlsx",
          f"{M}/01_bloomberg_macro_data.ipynb", f"{M}/03b_strategy_A_backtest.ipynb",
          f"{M}/04_strategy_B_countries.ipynb", f"{M}/02_round3_macro_lecture.ipynb", f"{M}/README.md",
          f"{M}/Bloomberg template/r7_bloomberg.xlsx", f"{M}/Data/r7_bloomberg_values.xlsx", f"{M}/Data/DataPython.xlsx",
          f"{M}/Data/r3_prices.csv", f"{M}/Data/r3_rf.csv", f"{M}/Data/r3_portfolio.csv"]
         + sorted(str(p.relative_to(R3)) for p in (R3 / Q).glob("r3_*.csv"))
         + sorted(str(p.relative_to(R3)) for p in (R3 / "Quant" / "Data" / "Backtest").glob("*.xlsx"))
         + sorted(str(p.relative_to(R3)) for p in (R3 / M).glob("r7_*.csv")))
EXCLUDED = ("03_strategy_A_regimes", ".DS_Store", "__pycache__", ".ipynb_checkpoints", "~$")
HOW_TO = """Matterhorn Capital Management · AMC 2026 Round 3 · Group 3 · the code

Run the notebooks in this order, each with Restart & Run All (Python 3, pandas, numpy, matplotlib, openpyxl);
each one reads the files written by the ones before it. Every notebook is saved here with its outputs.

  1. Round 3 AMC/Quant/Strategy/01_bloomberg_data.ipynb     the quant data: Bloomberg values file -> r3_*.csv
  2. Round 3 AMC/Quant/Strategy/02_round3_lecture.ipynb     the quant strategy (BABQM), its sizing (12.5%) and trades
  3. copy r3_prices.csv, r3_rf.csv and r3_portfolio.csv from Quant/Strategy/ to Macro/Macro TA - copy/Data/
  4. Round 3 AMC/Macro/Macro TA - copy/01_bloomberg_macro_data.ipynb   the macro data -> r7_*.csv
  5. Round 3 AMC/Macro/Macro TA - copy/03b_strategy_A_backtest.ipynb   Strategy A, the regime rule (traded)
     Round 3 AMC/Macro/Macro TA - copy/04_strategy_B_countries.ipynb   Strategy B, countries (not traded)
  6. Round 3 AMC/Macro/Macro TA - copy/02_round3_macro_lecture.ipynb   the macro sleeve (7.5%), the risk table
                                                                        and the final trade list r7_portfolio.csv

r7_portfolio.csv is the list entered in Bloomberg PRTU on 28 November 2026, at the closes of 27 November.
PRTU holds the same shares; its cash is USD 12,638.61 (the file has 12,638.69, a USD 0.08 rounding difference).
Round 3 AMC/README.md explains the decisions (sections 2 and 4). 03_strategy_A_regimes.ipynb is left out:
it is superseded by 03b, because its table uses the whole sample.
"""


def main():
    missing = [f for f in FILES if not (R3 / f).exists()]
    if missing:
        raise SystemExit("missing: " + ", ".join(missing))
    bad = [f for f in FILES if any(x in f for x in EXCLUDED)]
    if bad:
        raise SystemExit("excluded files listed: " + ", ".join(bad))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("HOW TO RUN.txt", HOW_TO)
        for f in sorted(set(FILES)):
            z.write(R3 / f, f"Round 3 AMC/{f}")
    print(f"wrote {OUT.relative_to(REPO)}: {len(set(FILES)) + 1} files, {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
