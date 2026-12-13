# Intraday setups: pre-registration

Written 2026-12-13, before any intraday data was downloaded. Nothing here changes after results are seen; any later
change is an amendment, dated and reported with both versions.

Why a test first: our daily-data tests (docs/research/2026-11-strategy-tests) found that short-term chart setups
lose money after costs. An intraday recommendation is only worth sending if a setup survives the same kind of test
on intraday data with Zerodha's intraday charges. Until one does, the live desk may run setups in paper mode,
labelled as untested, never as recommendations.

## Data
- Zerodha Kite Connect historical 1-minute candles (needs the Kite Connect plan with historical data), for the
  longest span available, at least 2 years.
- Periods: the first 60% of sessions is the design period, the last 40% the holdout.

## Universe (each month)
- The 100 most traded NSE stocks over the previous 63 sessions (median traded value, from our own price history,
  point in time), raw close >= Rs 50, ETFs removed (data/reference/etf_symbols.csv).
- A stock is skipped on a day it has a corporate action (data/market_database/corporate_actions.csv). Results days,
  ASM/GSM lists and price bands are not available historically: not filtered in the test (disclosed).

## Setups (long and short; one trade per stock per day, the first trigger)
| Code | Signal (on 5-minute bars built from 1-minute candles) | Stop | Target | Time exit |
|---|---|---|---|---|
| I1 ORB15 | Opening range = high and low of 09:15-09:29. A 5-minute bar between 09:30 and 14:00 closes above the range high (long) or below the range low (short). Only if the range is 0.4%-2.5% of the price | the opposite end of the range | 2R | 15:10 |
| I2 VWAP pullback | 10:00-14:00. Long: price above the day's open; a 5-minute bar's low trades at or below the session VWAP and the next 5-minute bar closes back above it; the session high was set at least 15 minutes earlier. Short: the mirror image | beyond the lowest low (highest high) of the last three 5-minute bars, by 0.05% | 2R | 15:10 |

R = the distance from entry to stop. A setup whose stop distance is under 0.3% or over 2.5% of the price is skipped.

## Execution model
- Entry at the open of the 1-minute candle after the signal bar closes, plus slippage.
- Stop: when a candle trades through the stop, the fill is the stop or the candle's open if it gapped past, minus
  slippage. Target: filled at the target (a limit order). If one candle touches both, the stop is assumed first.
- Time exit at 15:10, at that candle's close minus slippage. Zerodha squares off MIS positions from about 15:20.
- Slippage per side: 3 bps for the 50 most traded stocks, 6 bps for the next 50.
- Charges: Zerodha intraday (MIS) on both orders, v5_modules/zerodha_charges.py.

## Risk rules (the same in the test and, with your amounts, in live use)
- Size from risk: quantity = R_rupees / stop distance, whole shares; the notional of one trade is capped at
  5 x R_rupees x 100 (the leverage Zerodha allows intraday is about 5 times the margin).
- At most 3 trades open at once and 6 entries a day; when several signals arrive together, the one with the larger
  5-minute traded value goes first.
- Daily loss limit: after losses of 3R in a day, no new entries that day.
- No entries after 14:00; everything is closed by 15:10.
- The test uses R_rupees = 1,000 as a unit (charges are not proportional, so it matters a little). It is not a
  budget: live amounts are yours to set, and nothing is recommended until you set them.

## What is reported (per setup, longs and shorts together, design / holdout / full)
Trades, win rate, average result in R after costs (expectancy), profit factor, maximum drawdown in R, the t-statistic
of daily results, results by month, and the results with slippage doubled and without the 5 best days.

## The bar for live recommendations (per setup)
- Expectancy at least +0.10R per trade after all costs in both the design and the holdout periods.
- Profit factor at least 1.2 in both periods.
- t-statistic of daily results at least 2.0 over the whole sample, from at least 300 trades.
- Still positive expectancy in both periods with slippage doubled, and without the 5 best days.

A setup that passes then runs in paper mode on the live desk for 4 weeks before any message is called a
recommendation. A setup that fails is reported and not used.
