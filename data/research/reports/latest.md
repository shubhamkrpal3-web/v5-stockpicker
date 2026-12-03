# Research run — post_close — 2026-12-03 19:01 UTC

> Decision support for personal use. Not investment advice. No orders are placed. The default output is NO TRADE.

**Approved candidates: 0** · rejected: 33 · risk config: `example (not configured)`

## Risk budget

**Not configured: every candidate is rejected (NO TRADE).** Copy `config/risk_config.example.toml` to `config/risk_config.toml` and set:

- account.configured is false
- account.capital_inr not set
- limits.per_trade_max_loss_inr not set
- limits.daily_loss_limit_inr not set
- limits.max_drawdown_pct not set
- limits.max_gross_exposure_pct not set
- limits.max_net_exposure_pct not set
- limits.max_position_pct not set
- limits.max_sector_pct not set
- limits.max_open_positions not set

## Data quality

| dataset | status | last | lag (sessions) | allowed lag |
|---|---|---|---|---|
| equity_eod | FRESH | 20261203 | 0 | 0 |
| indices | FRESH | 20261203 | 0 | 1 |
| macro | FRESH | 20261203 | 0 | 3 |
| fno_summary | FRESH | 20261203 | 0 | 0 |
| participant_oi | FRESH | 20261203 | 0 | - |
| fii_dii_cash | STALE | 20261202 | 1 | - |
| corporate_actions | FRESH | 20261203 | 0 | - |
| fundamentals | FRESH | 20261203 | 0 | 30 |

Expected session: 20261203

## Market state

As of 2026-12-03: **RISK_NEU** · index NSE Nifty 500 · breadth 48% above 50-DMA · realised vol 15.3% · India VIX 15.31 · risk appetite z 0.351

Risk appetite components (z): inr_strength_20d +1.50, fii_index_futures_long_share -0.65, breadth +0.20

Institutional cash flows 2026-12-02: FII +1,288 cr, DII +2,268 cr (history: 9 sessions)

### Measured macro relationships (daily changes vs Nifty 500)

| factor | label | corr [95% CI] | 126d corr | 126d beta | sign agreement | best lead (k: corr) | n |
|---|---|---|---|---|---|---|---|
| gold_inr | weak | +0.021 [-0.02, +0.06] | 0.083 | 0.0419 | 0.52 | 1: +0.078 * | 2255 |
| gsec_10y_index | moderate | +0.097 [+0.06, +0.14] | 0.523 | 1.8151 | 0.74 | 1: -0.037 | 2413 |
| usdinr | stable | -0.105 [-0.14, -0.07] | -0.03 | -0.0479 | 0.86 | 2: -0.037 | 2403 |
| brent | moderate | +0.058 [+0.02, +0.10] | -0.366 | -0.0874 | 0.66 | 3: +0.094 * | 2257 |
| us10y_bp | stable | +0.067 [+0.03, +0.11] | -0.209 | -0.0004 | 0.77 | 4: -0.078 * | 2249 |
| sp500 | stable | +0.248 [+0.21, +0.29] | 0.085 | 0.0757 | 0.97 | 1: +0.276 * | 2249 |
| india_vix_change | stable | -0.609 [-0.63, -0.58] | -0.718 | -0.0073 | 1.0 | 2: -0.090 * | 2413 |
| fii_cash_net_cr | insufficient | | | | | | 9 |
| fii_idxfut_net_change | stable | +0.348 [+0.30, +0.39] | 0.381 | 0.0 | 1.0 | 2: +0.071 * | 1317 |

_Relationships are measured, not assumed. Same-day values for global series overlap hours after the Indian close; lead correlations (factor on day t-k vs India on day t) are the decision-relevant ones. * = significant at ~95%._

## Investment

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| FORCEMOT | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SUZLON | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| HBLENGINE | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| EMMVEE | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| POLYCAB | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| GODFRYPHLP | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| IRCTC | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| OFSS | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| NATIONALUM | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| GLAXO | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |

- NO TRADE note: Financial Services excluded: bank/NBFC metrics (NIM, credit cost, GNPA, capital adequacy) are not yet collected

## Swing

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| DRREDDY | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| INDHOTEL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| NYKAA | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ANANDRATHI | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| KOTAKBANK | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PNB | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ETERNAL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SHYAMMETL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| DLF | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| CASTROLIND | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SHREEJISPG | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| BHARTIARTL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SBC | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PHARMABEES | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| MANOMAY | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |


## Equity derivatives

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| KOTAKBANK | Bull call spread 25-Jan-2027 520/560 CE x1 lot (2000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PNB | Bull call spread 25-Jan-2027 150/168 CE x1 lot (8000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| INDHOTEL | Bull call spread 25-Jan-2027 920/1000 CE x1 lot (1000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ANANDRATHI | Bull call spread 25-Jan-2027 2480/2560 CE x1 lot (250) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| NYKAA | Bull call spread 25-Jan-2027 365/380 CE x1 lot (1575) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| DLF | Bull call spread 25-Jan-2027 820/840 CE x1 lot (950) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ETERNAL | Bull call spread 25-Jan-2027 380/420 CE x1 lot (2425) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| BHARTIARTL | Bull call spread 25-Jan-2027 2060/2240 CE x1 lot (475) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |

- NO TRADE note: views without a suitable contract: MANOMAY: not in the current NSE F&O contract list; CASTROLIND: not in the current NSE F&O contract list; PHARMABEES: not in the current NSE F&O contract list; DRREDDY: no liquid call at or above spot (OI >= 200); SHREEJISPG: not in the current NSE F&O contract list; SBC: not in the current NSE F&O contract list; SHYAMMETL: not in the current NSE F&O contract list
- NO TRADE note: bearish expressions: no validated bearish setup feeds this engine yet

## Intraday short

**NO TRADE**

- NO TRADE note: engine disabled in config (needs a live intraday feed)

## Recent material filings for candidate names

| symbol | published | category | subject | day-0 abnormal | CAR 0-4 | turnover x | expectation gap |
|---|---|---|---|---|---|---|---|
| BHARTIARTL | 2026-11-27T15:10:59 | order_win | Action(s) taken or orders passed | -0.0182 | -0.0261 | 0.43 | not assessed |
| DLF | 2026-11-30T17:16:03 | regulatory | General Updates | -0.013 | -0.0134 | 0.51 | not assessed |
| DRREDDY | 2026-11-28T17:12:18 | order_win | Action(s) initiated or orders passed | -0.0124 | 0.015 | 1.94 | not assessed |
| GLAXO | 2026-12-01T17:15:18 | order_win | Action(s) taken or orders passed | 0.0084 | 0.0414 | 0.3 | not assessed |
| GLAXO | 2026-11-26T15:35:29 | order_win | Action(s) taken or orders passed | -0.0063 | 0.0636 | 1.06 | not assessed |
| IRCTC | 2026-11-30T11:52:16 | regulatory | General Updates | -0.0063 | -0.0416 | 0.61 | not assessed |
| MANOMAY | 2026-11-26T18:03:53 | regulatory | Press Release | -0.0047 | -0.0043 | 2.58 | not assessed |
| NYKAA | 2026-12-02T14:29:27 | m_and_a | General Updates | 0.0071 | 0.0196 | 0.49 | not assessed |
| NYKAA | 2026-12-01T23:39:03 | credit_rating | Credit Rating | 0.0071 | 0.0196 | 0.49 | not assessed |
| SHYAMMETL | 2026-11-27T11:12:37 | m_and_a | General Updates | 0.0048 | 0.0439 | 0.47 | not assessed |
| SUZLON | 2026-12-01T13:11:15 | capital_raise | ESOP/ESOS/ESPS | -0.0099 | -0.0299 | 0.46 | not assessed |

---
Stops are planned controls, not guaranteed execution prices. Gaps, halts, thin order books and rejected or partial orders can make the realised loss exceed the planned amount.