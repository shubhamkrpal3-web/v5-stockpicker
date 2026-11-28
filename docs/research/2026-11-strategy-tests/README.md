# Strategy tests, November 2026

Why V5's live strategy changed on 28 Nov 2026, with the evidence. Both tests fixed their rules before any result
was computed (`PREREGISTRATION.md`; the momentum test's rules are in the docstring of `scripts/step29_bakeoff.py`).
Report page: https://claude.ai/artifact/4nhsNKivnfMEe9fcMC5abL (private to the owner).

## Common ground

- Universe: at each month-end, the 500 most traded NSE stocks over 63 sessions (median traded value), raw close at
  least Rs 20, at least 240 valid closes in the last 252 sessions; **ETFs removed** (see the correction below).
- Costs 0.35% per side, cash earns nothing, split/bonus-adjusted prices without dividends (the Nifty 500 benchmark is
  the price index too).
- Periods: design 2018–2021, holdout 2022 – 27 Nov 2026. A strategy "passes the bar" only if it beats both the Nifty
  500 and an equal-weight basket of the same 500 stocks in both periods, with a worst fall no more than 10 points
  deeper than the Nifty 500's.

## Results (yearly return, worst fall)

| | 2018–21 | 2022–26 | worst fall 2022–26 |
|---|---|---|---|
| Nifty 500 | 11.8% | 9.8% | −18.8% |
| Equal weight, 500 stocks | 7.1% | 14.6% | −24.8% |
| V5 swing as run (weekly, 2-ATR stop, 4-ATR trail) | 14.1% | 7.0% | −15.6% |
| Chart setups, 5 standard rules | −8.5% to 22.6% | −9.4% to 7.5% | −26% to −42% |
| Chart setups + quality gate | −12.7% to 26.7% | −13.6% to 11.0% | −27% to −54% |
| **V5 score + quality gate, monthly, no stops** (now live as a paper account) | **24.4%** | **12.9%** | **−21.4%** |
| Risk-adjusted momentum | 31.3% | 17.5% | −38.1% |
| 12-month momentum | 19.5% | 26.7% | −37.2% |

No strategy passed the bar. The V5 score held monthly with the gate had the best return for its volatility (17.9% a
year over 2018–26 at 16.6% volatility) and falls close to the index's, but it trailed the equal-weight basket in
2022–26 and is sensitive to costs (about 6% a year in 2022–26 at 1% per side) and to the smaller stocks (about 6%
with only the 200 most traded). Full tables: `results_charts_fundamentals.json`, `results_momentum_stocks_only.json`.

## Fundamentals without hindsight

The quality gate (ROCE >= 12, borrowings/equity <= 1, operating cash flow > 0, market cap >= Rs 500 Cr) was tested
point-in-time for the first time: each company's 12-year annual history was read from its Screener page (fetched
once on 28 Nov 2026, 1,258 pages) and a fiscal year counts only from the end of the sixth month after it ends.
`data/fundamentals_annual_pit.parquet` holds the parsed annual figures and `data/quality_gate_pit.parquet` the gate
at every month-end. Limits: Screener shows today's version of past figures (restatements leak in slightly), the
quarterly promoter-holding rule cannot be tested before late 2023 (treated as passing, as the live gate treats a
missing value), and banks and lenders always fail (no ROCE or debt ratio on Screener), as they do live.

## Correction: ETFs in the universe

ETFs trade in NSE's EQ series, and the first momentum test (`results_momentum_with_etfs.json`) had them in its
universe. Risk-adjusted momentum held 17–18 ETFs out of 20 in Jan–Feb 2026 (gold, silver, near-riskless liquid
funds, whose tiny volatility inflates a return/volatility ranking). Corrected, its 2022–26 return is 17.5% a year,
not 22.4%, and its worst fall −38%, not −31%. `data/reference/etf_symbols.csv` lists the 48 ETFs found.

## Scripts

As run from a scratch folder on 28 Nov 2026 (paths inside point there; adjust them to re-run):
`step29_bakeoff.py`, `step29_checks.py` (momentum test and robustness), `step30_prep_data.py`,
`step30_fetch_screener.py`, `step30_parse_fundamentals.py`, `step30_finalize_etfs.py`, `step30_build_gate.py`,
`step30_techno_funda.py` (chart setups and the gate), `step30_bakeoff_noetf.py` (momentum test, stocks only),
`step30_etf_check.py`, and `step31_rehearse_monthly.py` (parity of the live code with the research engine, and an
end-to-end run of the paper account on real data).
