# Round 3 · Quant and macro

The working folder for Round 3 of the AMC 2026: the quant sleeve (BABQM) and the macro sleeve (Strategy A, BNDX and BND).

- **Deadline:** the report, the code and the portfolio description go to the TA by **Sun 29 Nov 2026, 23:59**.
- **Prices:** the trades are priced at the closes of **Fri 27 Nov 2026**.
- **Plan:** step numbers (A1, B7, …) refer to `Round 3 - Step-by-step plan (quant + macro).pdf` in this folder, which replaces the five-page quant plan.

## 1. Where things are

Paths are relative to this folder.

| What | Where |
|---|---|
| Plan (9 pages) | `Round 3 - Step-by-step plan (quant + macro).pdf` |
| Guidelines | `../course/guidelines/AMC 2026 - Round 3 guidelines.pdf` |
| Quant notebooks | `Quant/Strategy/01_bloomberg_data.ipynb` (data) · `Quant/Strategy/02_round3_lecture.ipynb` (strategy, sizing, trades) |
| Quant Bloomberg file | `Quant/Strategy/Bloomberg template/r3_bloomberg.xlsx`, saved as values to `Quant/Strategy/Data/r3_bloomberg_values.xlsx` |
| Quant trials | `Quant/Data/Tested Strategies.xlsx` · EQBT exports in `Quant/Data/Backtest/` |
| Macro notebooks | in `Macro/Macro TA - copy/`: `01_bloomberg_macro_data.ipynb` (data) · `03b_strategy_A_backtest.ipynb` (Strategy A, **traded**) · `04_strategy_B_countries.ipynb` (Strategy B, not traded) · `02_round3_macro_lecture.ipynb` (§5 sizing, §6 trades) |
| Macro Bloomberg file | `Macro/Macro TA - copy/Bloomberg template/r7_bloomberg.xlsx`, saved as values to `Macro/Macro TA - copy/Data/r7_bloomberg_values.xlsx` |
| Values-only copies (B4) | `save_bloomberg_values.py` |
| Market outlook | `Macro/Market_Outlook_27nov.xlsx` |
| Hand-off (B9) | `r3_prices.csv`, `r3_rf.csv`, `r3_portfolio.csv` from `Quant/Strategy/` to `Macro/Macro TA - copy/Data/` |
| Final trade list (PRTU) | `Macro/Macro TA - copy/r7_portfolio.csv` |
| Report (A7) | `report/round3-strategies.dc.html` (at the repo root): check and print with `scripts/check_report.py` |
| Superseded | `Macro/Macro TA - copy/03_strategy_A_regimes.ipynb`: its table uses the whole sample; 03b replaces it |
| TA originals (lectures and code) | class 6 and 7 slides, readings and exercises in `../course/slides/`; TA notebooks in `../course/ta-code/round3-quant/` and `../course/ta-code/round3-macro/` |

## 2. Decisions (28 Nov 2026)

### A1 · The macro strategy: Strategy A, in BNDX and BND

The macro sleeve holds **BNDX** (Vanguard Total International Bond ETF, USD hedged) and **BND** (Vanguard Total Bond Market ETF), in their SAA proportion: 55.3 % and 44.7 %. This was decided on 28 Nov; see "Final sizing" below.

- **Where the pick comes from:** the regime rule of `03b_strategy_A_backtest.ipynb`, main trial T2. Growth is "up" if the CFNAI 3-month average is above 0; inflation is "rising" if CPI y/y is above its level 12 months earlier. In each regime the rule holds the SAA asset class with the best past Sharpe, using only earlier months.
- **Today's reading:** Stagflation → BNDX (Sharpe 0.75, t = 2.0, 86 months). BND (0.71) cannot be told apart from it (z = 0.34, 03b §4b).
- **Strategy B** (country value and momentum, `04_strategy_B_countries.ipynb`) is not traded.
- **In the code:** `PICKS = ["BNDX", "BND"]` and `SLEEVE = W_SAA[PICKS] / W_SAA[PICKS].sum()` at the top of macro 02 §5.

Sentences for the report (macro part):

> We implement Strategy A because it turns an observable macro view into a single liquid position with dated exit events. The view is stagflation: growth below trend (CFNAI 3-month average −0.05) and inflation rising (CPI 3.7 % y/y against 3.0 % a year earlier). The position is hedged global bonds, which lower the portfolio's risk in a month in which our outlook shows elevated stress (VIX 27.5 on 26 November, up 9.1 points in a month).
>
> We leave Strategy B out: country value and momentum did not beat an equal-weighted basket of the same 21 countries (Sharpe 0.44 against 0.45; mean information coefficient −0.004), and its top pick, Korea, would add a second semiconductor bet next to NVDA.
>
> The macro sleeve holds BNDX and BND in their SAA proportion (55 % and 45 %). In the 86 stagflation months their Sharpe ratios cannot be told apart (0.75 and 0.71; difference 0.04, standard error 0.12; correlation 0.95), so we hold both rather than make a choice the data cannot support, and we log it as a fourth trial. Adding Strategy B would bring the equity risk our regime view tells us to avoid.
>
> Neither candidate beat its benchmark in the backtest: Strategy A earned a Sharpe ratio of 0.51 against 0.64 for our SAA over the same months (0.25 after the ×0.5 discount); Strategy B (0.44 against 0.45) did not either, and the TA's own version of the country strategy fell short too (0.37 against 0.46).

### A2 · The tracking-error split

The 7 % budget covers the Round 2 stocks, the quant sleeve and the macro sleeve together. Ex ante TE is measured against the SAA, on monthly USD returns over the last 60 months.

| Setting | Where | Value | Meaning |
|---|---|---|---|
| `TE_MAX` | quant 02 §0, macro 02 §0 | 0.07 | the Round 3 budget |
| `TE_QUANT` | quant 02 §0 | 0.05 | Round 2 stocks + quant sleeve, before the macro sleeve |
| `TE_TARGET` | macro 02 §0 | 0.065 | total target, with a 0.5 % buffer for price moves |
| `W_Q_MAX` | quant 02 §0 | 0.125 | cap on the quant sleeve, in % of the NAV (team decision, 28 Nov) |
| `W_M_MAX` | macro 02 §0 | 0.075 | cap on the macro sleeve, in % of the NAV (team decision, 28 Nov) |

- **The caps bind.**
  - The TE targets alone would put 34 % of the NAV in the quant stocks, and would allow a macro sleeve of about two thirds of the NAV, because bonds move little against the SAA.
  - The caps hold the two sleeves at 12.5 % and 7.5 %. The total TE is 2.27 %, well inside the 7 % budget; Round 3 sets no minimum.
- **Raising a cap** is a team decision, not something to tune.
- **The Round 2 stocks** (settled 27 Nov): NVDA, PEP, ABBV and DRI are kept at 2 % of the NAV each (`W_R2`, quant 02 §0), so w_A = 8 %. The reason for each one (catalyst, valuation) goes in report part 2.

### Final sizing (28 Nov, team decision)

**The final portfolio:**

| Sleeve | Weight of the NAV |
|---|---|
| Round 2 stocks | 2 % each (8 %) |
| Quant stocks | 12.5 % |
| Macro: BNDX + BND | 7.5 % |
| SAA ETFs, pro rata | the remaining 72 % |

**Where it is in the code:**
- quant 02: §0 sets `W_Q_MAX`, §7 explains why;
- macro 02: §0 sets `W_M_MAX`, §5 explains why;
- 03b §4b: the BNDX-vs-BND test.

Text for the report:

> The notebooks size each new sleeve to a tracking-error target (5 % for the Round 2 stocks and the quant sleeve, 6.5 % with the macro sleeve). Applied mechanically, they put 34 % of the NAV in the quant stocks and 20 % in hedged global bonds. That would be 54 % of the fund in two strategies whose backtests do not beat their benchmarks: the quant sleeve earned a Sharpe ratio of 0.56 against 0.65 for the Russell 1000, with no significant alpha, and the macro rule earned 0.51 against 0.64 for our SAA. It would also move the portfolio far from the allocation we chose in Round 1: 53.9 % in equity against 31.4 % in the SAA. We therefore cap the two sleeves by capital: 12.5 % of the NAV in the quant stocks and 7.5 % in the macro sleeve, with the Round 2 stocks at 2 % each and the remaining 72 % in the SAA. The caps size each bet to the strength of its evidence, and keep the SAA as the core of the fund for a month in which we cannot trade. The ex-ante tracking error is 2.27 %, within the 7 % budget. The portfolio's volatility (8.4 %) and one-month 5 % VaR (4.0 %) are those of the SAA. We set the caps after seeing the composition of the portfolio, not to improve a backtest: the signals, the stocks and the regime rule are unchanged.

### Working rules

- One person runs the laptop chain (section 3).
- Commit small, and run `git pull --rebase` before every push. The repository is public, and every push to `main` redeploys matterhorncapitalmanagement.com.

## 3. Owners

| Part of the report | Owner | With |
|---|---|---|
| Quant strategy + Checkpoint 1 | Filippo Selmi | Aaron Arauz |
| Macro strategy + Checkpoint 2 | Tommaso Rotondò | Elena Rocco |
| Round 2 performance | Giulia Musi | |
| Portfolio description and trades | Luca Di Pietro | |
| **Saturday laptop chain** (A8: quant 01 → quant 02 → hand-off → macro 01 → 03b and 04 → macro 02) | **Luca Di Pietro** | one person, so no file is overwritten halfway |

## 4. Saturday runbook (A8, Part B)

**Status on Sat 28 Nov, after the laptop chain**
- **B1–B4 done.** Filippo refreshed both templates on 28 Nov (end date 27 Nov) and saved the values copies with `save_bloomberg_values.py` (commit `740b7a2`).
- **B5 not redone** (team decision, 28 Nov). The report quotes the outlook of 26 Nov in `Macro/Market_Outlook_27nov.xlsx`, which holds values only.
- **B6 done.** PORT matches `OLD_SHARES` and `CASH_R2` in quant 02 §0. NAV at the 27 Nov close: USD 96,827,577.
- **B7–B13 done on 28 Nov.**
  - The six notebooks ran in the order below, each with Restart & Run All, and are saved with their outputs.
  - The same evening, quant 02, the hand-off, 03b and macro 02 were run again with the final sizing (§2).
  - Every CHECK passed, and the numbers match an independent calculation.
  - **Quant:**
    - 29 stocks; the largest sector is Energy, 9 of 29 (31 %); no overlap with Round 2;
    - w_Q 12.5 %, capped by `W_Q_MAX` (the 5 % TE target alone allows 34.0 %);
    - TE 2.21 %.
  - **Macro:**
    - Stagflation → BNDX and BND in their SAA proportion; they cannot be told apart (z = 0.34, 03b §4b);
    - w_M 7.5 % (BNDX 4.1 %, BND 3.4 %), capped by `W_M_MAX`;
    - TE 2.27 %.
  - **Risk (SAA / before macro / with macro):**
    - volatility 8.4 / 8.7 / 8.4 %;
    - 1-month 5 % VaR 4.0 / 4.1 / 4.0 %;
    - TE 0 / 2.2 / 2.3 %.
  - **Trade list** `Macro/Macro TA - copy/r7_portfolio.csv`: 41 positions, cash USD 12,638.69, checked (B13).
- **NVDA is a buy, not a trim** (team decision of 28 Nov: all four Round 2 stocks at 2 % each).
  - At the 27 Nov closes, PEP (8.1 %), ABBV (5.9 %) and DRI (7.1 %) are sold down.
  - NVDA is only 1.5 % (9,618 shares at USD 150.49), so the list **buys 3,250 NVDA (about USD 0.49 m)** and ends at 12,868 shares.
  - The report's Round 2 page (p. 10) presents NVDA as a top-up to 2 %, not as a trim.
- **B14 (PRTU): the cash entered is USD 12,638.61.** The trade file says USD 12,638.69, which is USD 0.08 more.
  - **The report uses PRTU's figure, everywhere**: the cash line, the portfolio description and the trades. The report's portfolio must equal PRTU (C4).
  - With it, the NAV is USD 96,814,938.28 in positions at the 27 Nov closes plus USD 12,638.61 cash, so **USD 96,827,576.89** (still USD 96,827,577 rounded). Cash is 0.013 % of the NAV.
  - Use the same cash for the website's Round 3 entry (C6).
  - `r7_portfolio.csv` stays as the notebook wrote it.

### People
- **Laptop chain:** Luca Di Pietro runs the whole chain, alone, so no file is overwritten halfway. Nobody else commits to `Round 3 AMC/` while it runs.
- **Terminal (B6, B14):**
  - Book the Bloomberg Lab.
  - For EQS/BEQS, log in with the account that saved the screen `AMC R3 BABQM` (BEQS only sees that account's private screens).
  - PORT and PRTU are needed on the account that owns the shared portfolio.
- If a refresh has to be redone, refresh all three workbooks in the same session: `Quant/Strategy/Bloomberg template/r3_bloomberg.xlsx`, `Macro/Macro TA - copy/Bloomberg template/r7_bloomberg.xlsx` and `Macro/Market_Outlook_27nov.xlsx`.
  - B3 check: compare the last price of TIP or GLD in the two values files. Not SPY: the quant Live sheet has no SPY. `save_bloomberg_values.py` already prints this comparison.
  - The quant values file goes to `Quant/Strategy/Data/`. The script creates that folder.
- For the A6 caveat on the terminal: `LEGATRUH Index DES`. Is it the Global Aggregate including USD bonds? BNDX holds only non-USD bonds.

### B6 · PORT (terminal), before the laptop chain
Note:
- the shares of every position and the cash, to compare with `OLD_SHARES` and `CASH_R2` (quant 02 §0, now the Round 2 entry of 8 Nov);
- the NAV at the 27 Nov close (our website shows USD 96,827,577);
- the Round 2 performance from 6 to 27 Nov: return, volatility, Sharpe, the portfolio against the SAA alone, and the attribution. Export or screenshot them for Giulia (report pages 9–10).

### The laptop chain, in this order: quant 01 → quant 02 → hand-off → macro 01 → 03b and 04 → macro 02
`git pull` first. On each notebook: Restart & Run All, then save it with its outputs.

**1. Quant 01 (B7)** writes `r3_holdings.csv`, `r3_prices.csv` and `r3_rf.csv`.
- CHECK: "screen 'AMC R3 BABQM', prices to Fri 27 Nov 2026"; 29 stocks (rehearsal); no missing price; no unknown sector (a "?" goes in `SECTOR_BY_HAND`); score 98–100; T-bill loaded.

**2. Quant 02 (B8).** First set `OLD_SHARES` and `CASH_R2` from PORT (B6), and delete the two "⚠️ check … PORT" comments (§0 and §7). Check `W_R2` (2 % each) and `TE_QUANT` (0.05).
- CHECK §6: the sector warning (above 40 %: accept it and say so in the report, or cap the sector, which counts as one more trial) and any overlap with the Round 2 stocks.
- CHECK §7: NAV close to PORT; TE close to 5 % (rehearsal 4.94 %); volatility and VaR next to the SAA's.
- CHECK §8: `r3_portfolio.csv` written, TE below 7 %.

**3. Hand-off (B9).** From the repo root:
```
cp "Round 3 AMC/Quant/Strategy/"r3_{prices,rf,portfolio}.csv "Round 3 AMC/Macro/Macro TA - copy/Data/"
head -1 "Round 3 AMC/Macro/Macro TA - copy/Data/r3_prices.csv"
```
- CHECK: the first line lists VTI … BCI and NVDA, PEP, ABBV, DRI, not SPY … DBC and GIS.

**4. Macro 01 (B10)** rewrites the `r7_*.csv` from the new values file.
- CHECK: the data end in October (the 27 Nov export has no November row); country ETFs 21 series, P/B for all 21; "holes" 0; months with |return| > 40 %: 0; "Live prices: 36 of 36".

**5. 03b and 04 (B11).**
- CHECK 03b:
  - "Regime for the trade month (November 2026), from the data of October 2026"; T2 → Stagflation;
  - "Pick: BNDX (Sharpe 0.75, t = 2.0, 86 months)";
  - §4b: BNDX against BND, z = 0.34; Sharpe 0.509 as tested against 0.506 with BNDX + BND.
  - If the pick changes, follow the rule (it was fixed in advance): set `PICKS` in macro 02 §5 and tell Tommaso and Elena.
- CHECK 04: for the record only, since Strategy B is not traded: "decision row 30 Nov 2026"; EWA, EWJ, EWH, EWY.

**6. Macro 02 (B12)**, §5 sizing and §6 trades.
- CHECK §5:
  - "Months used: 60 (Nov 2021 - Oct 2026)": compare it yourself with the 60 months of quant 02 §7; they must be the same. The notebook cannot check it, because both picks come from the quant file.
  - w_A = 8.0 %, w_Q = 12.5 %; "TE before macro" 2.21 %, below `TE_QUANT`.
  - "we invest w_M = 7.5% of the NAV (BNDX 4.1%, BND 3.4%) … (capped by W_M_MAX)".
  - TE with macro at most 6.5 % (2.27 %).
  - The table of volatility, 1-month 5 % VaR and TE for the SAA, before macro and with macro.
- CHECK §6:
  - NAV equal to PORT's; `r7_portfolio.csv` written.
  - "Weight by sleeve": SAA, Round 2 (0.08), Quant (0.125), and "SAA + Macro". "SAA + Macro" is the BNDX and BND rows, which hold their SAA weights plus their part of w_M.
  - "Macro sleeve: w_M = 7.5% of the NAV in BNDX, BND".

**7. Commit and push** the run in one commit, after `git pull --rebase`: the six notebooks with their outputs, `Quant/Strategy/r3_*.csv`, `Macro/Macro TA - copy/r7_*.csv`, `Macro/Macro TA - copy/Data/r3_*.csv` and `Macro/Macro TA - copy/r7_portfolio.csv`.

### B13 · Check the trade list (team) on `Macro/Macro TA - copy/r7_portfolio.csv`, before PRTU
- Shares × price + cash = NAV; the weights add up to 100 %; the cash is positive and small.
- Every SAA ETF sits at the same fraction of its SAA weight (0.72), **except BNDX and BND**.
  - Each of them is that fraction × its SAA weight, plus its part of w_M: BNDX 55.3 % and BND 44.7 % of the 7.5 %.
  - Each is one row, labelled "SAA + Macro".
- The `sleeve` column reads "Round 2" for NVDA, PEP, ABBV and DRI ("Round 2 + Quant" if quant 02 §6 flagged an overlap) and "Quant" for the screen stocks.
- Closed positions have 0 shares; no share count is negative; tickers are in Bloomberg format; `price date` is 2026-11-27 on every position.

### B14 · PRTU (terminal, Saturday or Sunday)
- Update the existing portfolio. Do not create a new one, so the performance history is kept.
- Enter the new share counts of `r7_portfolio.csv`: the SAA, Round 2, quant and macro trades together, at the 27 Nov closes.
- CHECK in PORT: every holding equals the file, the cash is right, and the portfolio is still shared with the TA. After this the portfolio cannot change until 27 Dec.

### Part C status (28 Nov, evening)
- **C1–C4 done.** The report is final: 15 pages, `report/pdf/Matterhorn_Round3_Strategies.pdf`.
  - Pages 12–13 come from `r7_portfolio.csv` with PRTU's cash (USD 12,638.61); pages 9–10 from `scripts/round2_performance.py` (our own computation: −1.41 % against −2.22 % for the SAA alone, deviation +0.81 point).
  - 03b now computes the SAA over each trial's own months: T2's SAA Sharpe is 0.64 (was 0.59). Macro 02 §5 and quant 02 §4 texts were corrected; the notebooks were re-run with identical outputs.
  - An independent review of the PDF against the sources was done; every finding is fixed.
- **C5:** `report/pdf/Matterhorn_Round3_Code.zip` (runs end to end from a clean unzip) and `report/pdf/Matterhorn_Round3_Portfolio.xlsx`. Luca sends the e-mail to riccardo.croci@usi.ch by Sun 29 Nov, 23:59.
- **C6 undone (28 Nov, team request):** Round 3 was published on the website (`cc5f973`) and then taken off it. `.github/workflows/static.yml` leaves the Round 3 files out of the deploy; they stay in this repository.
- **C6 redone (29 Nov):** Round 3 is back on the website: the holdings and weights (`data/holdings.json`, rebuilt `data/portfolio.json`), and in the footer the report only (`Matterhorn_Round3_Strategies_v2.pdf`, the version with the revised macro pages 7–8); the portfolio (xlsx) and code (zip) are not linked (team request). Neither workflow leaves Round 3 files out of the deploy any more.

### Before sending (Part C, Sunday)
- Report:
  - `grep -nE '<div data-draft|\[TO FILL' report/round3-strategies.dc.html` must print nothing.
  - Then `python3 scripts/check_report.py report/round3-strategies.dc.html --pdf report/pdf/Matterhorn_Round3_Strategies.pdf` must report no overflow.
- Notebooks (C4): all six re-run and saved with outputs, and no ⚠️ printed in any output. A printed ⚠️ is a problem to fix or explain.
- `03_strategy_A_regimes.ipynb` is superseded by 03b: leave it out of the delivery (C5).
