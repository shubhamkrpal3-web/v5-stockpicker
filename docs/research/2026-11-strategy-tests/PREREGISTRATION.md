# Chart setups + fundamentals ("techno-funda") test: pre-registration

Written 2026-11-28, before any result of this test was computed. Nothing here is changed after seeing results.
Scratch research only; nothing live is touched.

## Common ground (identical to the step29 momentum bake-off)
- Universe: at each month-end, NSE EQ stocks with raw close >= Rs 20, at least 240 valid closes in the last 252
  sessions, top 500 by 63-session median traded value. Membership applies to the following month.
- Prices: split/bonus adjusted OHLC for signals and P&L; dividends excluded everywhere (Nifty 500 is a price index too).
- Costs: 0.35% per side on traded value. Cash earns nothing.
- Periods: design 2018-01..2021-12, holdout 2022-01..2026-11-27, full, and the paper period from 15 Jun 2026.
- Baselines: Nifty 500 (buy and hold) and EW500 (equal weight universe, monthly), from step29.
- Qualifies only if it beats BOTH baselines on CAGR in BOTH periods with max drawdown no worse than Nifty 500's
  + 10 points in both periods.

## Chart setups (standard published rules, not tuned)
Signals use the close of day t; orders fill at the open of day t+1.

| Code | Entry signal at close t | Exit |
|---|---|---|
| S1 BREAKOUT_52W | close above the highest close of the prior 251 sessions, and traded value >= 1.5 x its prior 50-session average | stop 8% below the fill; or close below the 50-day average |
| S2 TREND_TEMPLATE | Minervini's 8 criteria (close > 150-day and 200-day averages; 150 > 200; 200-day average higher than 21 sessions ago; 50 > 150 and 50 > 200; close > 50-day; close >= 1.30 x 52-week low; close >= 0.75 x 52-week high; RS percentile >= 70 in the universe) and close above the highest close of the prior 20 sessions | stop 8% below the fill; or close below the 50-day average |
| S3 DONCHIAN_55_20 | close above the highest close of the prior 55 sessions (Turtle system 2) | fixed stop at fill - 2 x ATR20; or close below the lowest close of the prior 20 sessions |
| S4 PULLBACK_RSI2 | close above the 200-day average and 2-period RSI below 10 (Connors) | close above the 5-day average; no stop, no time limit |
| S5 GOLDEN_CROSS | 50-day average crosses above the 200-day average | 50-day average back below the 200-day average; no stop |

Portfolio mechanics, all setups: 20 slots; each entry is 5% of equity marked at the previous close, capped by cash,
no leverage (an entry below 1% of equity is skipped). When signals exceed free slots, the highest RS score goes first,
RS = 0.4 C/C[-63] + 0.2 C/C[-126] + 0.2 C/C[-189] + 0.2 C/C[-252] (the usual IBD-style approximation). Signals only
from current universe members; a held stock ignores new signals; re-entry is allowed after an exit. At each open, exits
are processed before entries. Stops are checked every session, including the entry session: open at or below the
stop fills at the open, otherwise a low at or below the stop fills at the stop. A rule exit fills at the next open.
A holding with no price for 10 consecutive sessions is closed at its last close.

## Fundamentals overlay: QUALITY = the live V5 quality gate, made point-in-time
- Source: Screener consolidated company pages (standalone figures where consolidated ones do not exist), annual
  columns only, fetched once on 2026-11-28.
- Point-in-time lag: a fiscal year ending in month M becomes usable from the end of month M+6 (FY Mar-2019 is usable
  from 30 Sep 2019); until then the previous fiscal year is used.
- Rules, with the live thresholds: ROCE % >= 12 (Ratios table); Borrowings / (Equity Capital + Reserves) <= 1 (Balance
  Sheet); Cash from Operating Activity > 0 (Cash Flow); market cap >= Rs 500 Cr (approximated as today's Screener
  market cap x adjusted close at t / latest adjusted close); page found. A missing value fails, as in the live gate.
- The live promoter-drop rule needs quarterly shareholding, which Screener shows only from late 2023, so it is treated
  as passing (the live gate also passes a missing value).
- The gate is evaluated at each month-end and applies to the following month.
- Variants: S1..S5 + QUALITY (entry filter), and the monthly strategies RAMOM + QUALITY and V5M + QUALITY (the gate
  filters the universe before ranking; otherwise the step29 engine unchanged). RAMOM and V5M without it are rerun.

## Reported for every variant (robustness, not selection)
1% cost per side; top-200 universe; 30 slots / 30 names; the 10 largest trades (or position-months) removed.
Trade statistics for the chart setups: trades, win rate, average win and loss, profit factor, holding days, exits by
stop. Survivorship: the share of universe member-months with no Screener page, and the next-month return of those
names against the rest.

## Chart examples for the report
For each setup, the most recent closed winning trade and the most recent closed losing trade (selected by that rule,
not by eye).

## Amendment 1 (2026-11-28, during the run): ETFs are not stocks
While checking fundamentals coverage I found that the "EQ series" universe also contains exchange-traded funds
(gold, silver, liquid, Nifty and sector ETFs trade in the EQ series). The intended universe was "a Nifty-500-like
investable set" of companies, and the step29 momentum bake-off held many ETFs (risk-adjusted momentum held 17-18 ETFs
out of 20 in Jan-Feb 2026: gold, silver and near-riskless liquid funds, whose tiny volatility inflates return/vol).
Correction, applied to every strategy and to the EW500 baseline alike: a symbol is an ETF if it never has a market
cap in the 2023-2026 master history (NSE publishes market cap for companies only) and has no Screener company page,
or if it is an older ETF-named symbol with no page. ETFs are removed before the top-500 cut. Results are reported
both ways (as first run, and corrected); the corrected ones are the valid ones. The step29 bake-off is rerun with the
same correction. No other rule changes.

## Amendment 2 (2026-11-28, before any fundamentals result was computed)
On stocks only, the step29 ranking between the two momentum definitions changed (risk-adjusted momentum led in
2018-21, plain 12-month momentum in 2022-26). So that the fundamentals overlay is not tested on one of them only,
12-month momentum (MOM12, the step29 definition) is added with and without the quality gate. It is labelled as added
after the fact. No other rule changes.
