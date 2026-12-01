# Research run — post_close — 2026-12-01 07:54 UTC

> Decision support for personal use. Not investment advice. No orders are placed. The default output is NO TRADE.

**Approved candidates: 0** · rejected: 29 · risk config: `example (not configured)`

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
| equity_eod | FRESH | 20261130 | 0 | 0 |
| indices | FRESH | 20261130 | 0 | 1 |
| macro | FRESH | 20261201 | 0 | 3 |
| fno_summary | FRESH | 20261130 | 0 | 0 |
| participant_oi | FRESH | 20261130 | 0 | - |
| fii_dii_cash | FRESH | 20261130 | 0 | - |
| corporate_actions | FRESH | 20261201 | 0 | - |
| fundamentals | FRESH | 20261201 | 0 | 30 |

Expected session: 20261130

## Market state

As of 2026-11-30: **RISK_NEU** · index NSE Nifty 500 · breadth 47% above 50-DMA · realised vol 15.5% · India VIX 16.16 · risk appetite z 0.57

Risk appetite components (z): inr_strength_20d +2.15, fii_index_futures_long_share -0.57, breadth +0.13

Institutional cash flows 2026-11-30: FII +6,305 cr, DII -2,306 cr (history: 7 sessions)

### Measured macro relationships (daily changes vs Nifty 500)

| factor | label | corr [95% CI] | 126d corr | 126d beta | sign agreement | best lead (k: corr) | n |
|---|---|---|---|---|---|---|---|
| gold_inr | weak | +0.021 [-0.02, +0.06] | 0.113 | 0.0578 | 0.51 | 1: +0.078 * | 2252 |
| gsec_10y_index | moderate | +0.097 [+0.06, +0.14] | 0.519 | 1.8108 | 0.73 | 1: -0.037 | 2410 |
| usdinr | stable | -0.105 [-0.14, -0.07] | -0.043 | -0.068 | 0.86 | 2: -0.036 | 2400 |
| brent | moderate | +0.058 [+0.02, +0.10] | -0.405 | -0.0916 | 0.66 | 3: +0.094 * | 2254 |
| us10y_bp | stable | +0.068 [+0.03, +0.11] | -0.139 | -0.0003 | 0.78 | 4: -0.079 * | 2246 |
| sp500 | stable | +0.248 [+0.21, +0.29] | 0.137 | 0.1283 | 0.97 | 1: +0.277 * | 2246 |
| india_vix_change | stable | -0.609 [-0.63, -0.58] | -0.716 | -0.0072 | 1.0 | 2: -0.090 * | 2410 |
| fii_cash_net_cr | insufficient | | | | | | 7 |
| fii_idxfut_net_change | stable | +0.348 [+0.30, +0.39] | 0.392 | 0.0 | 1.0 | 2: +0.071 * | 1314 |

_Relationships are measured, not assumed. Same-day values for global series overlap hours after the Indian close; lead correlations (factor on day t-k vs India on day t) are the decision-relevant ones. * = significant at ~95%._

## Investment

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| FORCEMOT | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SUZLON | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| GODFRYPHLP | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| IRCTC | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| HBLENGINE | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| EMMVEE | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| OFSS | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| NATIONALUM | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| POLYCAB | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| GLAXO | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |

- NO TRADE note: Financial Services excluded: bank/NBFC metrics (NIM, credit cost, GNPA, capital adequacy) are not yet collected

## Swing

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| INDHOTEL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| TECHM | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| DRREDDY | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ANANDRATHI | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| KOTAKBANK | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| LENSKART | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SHREEJISPG | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SHYAMMETL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SOUTHBANK | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| LIQUIDPLUS | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SBC | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| CASHIETF | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| MANOMAY | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| CRISIL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| MANBA | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |


## Equity derivatives

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| INDHOTEL | Bull call spread 25-Jan-2027 900/980 CE x1 lot (1000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| KOTAKBANK | Bull call spread 25-Jan-2027 520/550 CE x1 lot (2000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ANANDRATHI | Bull call spread 25-Jan-2027 2480/2560 CE x1 lot (250) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| DRREDDY | Bull call spread 25-Jan-2027 1370/1540 CE x1 lot (625) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |

- NO TRADE note: views without a suitable contract: MANOMAY: not in the current NSE F&O contract list; MANBA: not in the current NSE F&O contract list; TECHM: spread 960/1000 mispriced at settlement (debit 91.86); CRISIL: not in the current NSE F&O contract list; SOUTHBANK: not in the current NSE F&O contract list; LENSKART: not in the current NSE F&O contract list; SHREEJISPG: not in the current NSE F&O contract list; SHYAMMETL: not in the current NSE F&O contract list; SBC: not in the current NSE F&O contract list; LIQUIDPLUS: not in the current NSE F&O contract list; CASHIETF: not in the current NSE F&O contract list
- NO TRADE note: bearish expressions: no validated bearish setup feeds this engine yet

## Intraday short

**NO TRADE**

- NO TRADE note: engine disabled in config (needs a live intraday feed)

## Recent material filings for candidate names

| symbol | published | category | subject | day-0 abnormal | CAR 0-4 | turnover x | expectation gap |
|---|---|---|---|---|---|---|---|
| ANANDRATHI | 2026-11-25T14:35:06 | regulatory | Shareholders meeting | 0.0113 | 0.0315 | 1.01 | not assessed |
| DRREDDY | 2026-11-28T17:12:18 | order_win | Action(s) initiated or orders passed | -0.0124 | -0.0124 | 1.94 | not assessed |
| GLAXO | 2026-11-26T15:35:29 | order_win | Action(s) taken or orders passed | -0.0063 | 0.013 | 1.06 | not assessed |
| IRCTC | 2026-11-30T11:52:16 | regulatory | General Updates | -0.0063 | -0.0063 | 0.61 | not assessed |
| KOTAKBANK | 2026-11-24T14:37:46 | capital_raise | ESOP/ESOS/ESPS | 0.0139 | 0.0115 | 0.77 | not assessed |
| MANOMAY | 2026-11-26T18:03:53 | regulatory | Press Release | -0.0047 | 0.0035 | 2.58 | not assessed |
| MANOMAY | 2026-11-24T18:50:37 | regulatory | Updates | 0.0337 | 0.0388 | 1.73 | not assessed |
| SBC | 2026-11-25T17:22:44 | order_win | Bagging/Receiving of orders/contracts | 0.0 | 0.0217 | 0.8 | not assessed |
| SHYAMMETL | 2026-11-27T11:12:37 | m_and_a | General Updates | 0.0048 | 0.0103 | 0.47 | not assessed |
| SOUTHBANK | 2026-11-30T19:16:00 | regulatory | Analysts/Institutional Investor Meet/Con. Call Updates | nan | nan | nan | not assessed |
| SOUTHBANK | 2026-11-25T19:08:05 | regulatory | Change in Management | -0.0232 | -0.0278 | 0.48 | not assessed |
| SOUTHBANK | 2026-11-25T19:02:57 | management | Appointment | -0.0232 | -0.0278 | 0.48 | not assessed |
| SOUTHBANK | 2026-11-25T18:59:18 | management | Cessation | -0.0232 | -0.0278 | 0.48 | not assessed |
| SOUTHBANK | 2026-11-24T12:26:15 | capital_raise | Allotment of Securities | 0.0014 | -0.0264 | 1.09 | not assessed |
| SUZLON | 2026-12-01T13:11:15 | capital_raise | ESOP/ESOS/ESPS | nan | nan | nan | not assessed |
| TECHM | 2026-11-30T21:56:28 | m_and_a | Amalgamation/Merger | nan | nan | nan | not assessed |

---
Stops are planned controls, not guaranteed execution prices. Gaps, halts, thin order books and rejected or partial orders can make the realised loss exceed the planned amount.