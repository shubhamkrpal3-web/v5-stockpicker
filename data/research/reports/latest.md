# Research run — post_close — 2026-12-16 23:33 UTC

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
| equity_eod | FRESH | 20261216 | 0 | 0 |
| indices | FRESH | 20261216 | 0 | 1 |
| macro | FRESH | 20261216 | 0 | 3 |
| fno_summary | FRESH | 20261216 | 0 | 0 |
| participant_oi | FRESH | 20261216 | 0 | - |
| fii_dii_cash | FRESH | 20261216 | 0 | - |
| corporate_actions | FRESH | 20261216 | 0 | - |
| fundamentals | FRESH | 20261216 | 0 | 30 |

Expected session: 20261216

## Market state

As of 2026-12-16: **RISK_NEU** · index NSE Nifty 500 · breadth 45% above 50-DMA · realised vol 13.0% · India VIX 14.58 · risk appetite z 0.233

Risk appetite components (z): inr_strength_20d +1.23, fii_index_futures_long_share -0.55, breadth +0.01

Institutional cash flows 2026-12-16: FII +1,984 cr, DII -426 cr (history: 17 sessions)

### Measured macro relationships (daily changes vs Nifty 500)

| factor | label | corr [95% CI] | 126d corr | 126d beta | sign agreement | best lead (k: corr) | n |
|---|---|---|---|---|---|---|---|
| gold_inr | weak | +0.022 [-0.02, +0.06] | 0.105 | 0.0471 | 0.52 | 1: +0.077 * | 2264 |
| gsec_10y_index | moderate | +0.098 [+0.06, +0.14] | 0.524 | 1.7971 | 0.74 | 1: -0.038 | 2420 |
| usdinr | stable | -0.104 [-0.14, -0.06] | -0.017 | -0.026 | 0.86 | 2: -0.036 | 2412 |
| brent | moderate | +0.057 [+0.02, +0.10] | -0.276 | -0.0642 | 0.66 | 3: +0.095 * | 2266 |
| us10y_bp | stable | +0.066 [+0.03, +0.11] | -0.206 | -0.0003 | 0.77 | 4: -0.077 * | 2258 |
| sp500 | stable | +0.248 [+0.21, +0.29] | -0.015 | -0.0113 | 0.96 | 1: +0.275 * | 2258 |
| india_vix_change | stable | -0.609 [-0.63, -0.58] | -0.691 | -0.0072 | 1.0 | 2: -0.090 * | 2422 |
| fii_cash_net_cr | insufficient | | | | | | 17 |
| fii_idxfut_net_change | stable | +0.348 [+0.30, +0.39] | 0.365 | 0.0 | 1.0 | 2: +0.070 * | 1326 |

_Relationships are measured, not assumed. Same-day values for global series overlap hours after the Indian close; lead correlations (factor on day t-k vs India on day t) are the decision-relevant ones. * = significant at ~95%._

## Investment

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| FORCEMOT | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SUZLON | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| HBLENGINE | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| POLYCAB | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| IRCTC | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| OFSS | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| EMMVEE | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| NATIONALUM | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| GODFRYPHLP | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| GLAXO | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |

- NO TRADE note: Financial Services excluded: bank/NBFC metrics (NIM, credit cost, GNPA, capital adequacy) are not yet collected

## Swing

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| INDHOTEL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ETERNAL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| DLF | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| LEMONTREE | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ANANDRATHI | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| KOTAKBANK | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PNB | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ASAHIINDIA | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| BHARTIARTL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ICICIBANK | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SHYAMMETL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| MBAPL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| MANOMAY | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PHARMABEES | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ABSL10BANK | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |


## Equity derivatives

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| DLF | Bull call spread 25-Jan-2027 800/880 CE x1 lot (950) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ETERNAL | Bull call spread 25-Jan-2027 410/450 CE x1 lot (2425) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| INDHOTEL | Bull call spread 25-Jan-2027 920/990 CE x1 lot (1000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| KOTAKBANK | Bull call spread 25-Jan-2027 520/570 CE x1 lot (2000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PNB | Bull call spread 25-Jan-2027 145/160 CE x1 lot (8000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| BHARTIARTL | Bull call spread 25-Jan-2027 2040/2200 CE x1 lot (475) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ICICIBANK | Bull call spread 25-Jan-2027 1640/1780 CE x1 lot (700) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ANANDRATHI | Bull call spread 25-Jan-2027 2420/2540 CE x1 lot (250) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |

- NO TRADE note: views without a suitable contract: MANOMAY: not in the current NSE F&O contract list; MBAPL: not in the current NSE F&O contract list; LEMONTREE: not in the current NSE F&O contract list; ABSL10BANK: not in the current NSE F&O contract list; ASAHIINDIA: not in the current NSE F&O contract list; SHYAMMETL: not in the current NSE F&O contract list; PHARMABEES: not in the current NSE F&O contract list
- NO TRADE note: bearish expressions: no validated bearish setup feeds this engine yet

## Intraday short

**NO TRADE**

- NO TRADE note: engine disabled in config (needs a live intraday feed)

## Recent material filings for candidate names

| symbol | published | category | subject | day-0 abnormal | CAR 0-4 | turnover x | expectation gap |
|---|---|---|---|---|---|---|---|
| BHARTIARTL | 2026-12-09T16:07:07 | order_win | Action(s) taken or orders passed | -0.014 | 0.0004 | 1.2 | not assessed |
| GLAXO | 2026-12-15T19:19:44 | order_win | Action(s) taken or orders passed | -0.0108 | -0.0108 | 1.14 | not assessed |
| ICICIBANK | 2026-12-15T21:35:28 | credit_rating | Credit Rating | -0.0177 | -0.0177 | 0.58 | not assessed |
| ICICIBANK | 2026-12-15T20:42:59 | credit_rating | Credit Rating | -0.0177 | -0.0177 | 0.58 | not assessed |
| ICICIBANK | 2026-12-15T10:43:29 | capital_raise | ESOP/ESOS/ESPS | -0.0063 | -0.024 | 1.01 | not assessed |
| ICICIBANK | 2026-12-11T10:54:13 | capital_raise | ESOP/ESOS/ESPS | 0.0094 | -0.0103 | 0.56 | not assessed |
| ICICIBANK | 2026-12-10T18:56:11 | regulatory | General Updates | 0.0094 | -0.0103 | 0.56 | not assessed |
| IRCTC | 2026-12-15T13:10:45 | regulatory | General Updates | 0.0076 | 0.0056 | 0.83 | not assessed |
| KOTAKBANK | 2026-12-11T11:59:57 | capital_raise | ESOP/ESOS/ESPS | 0.0218 | 0.0208 | 0.81 | not assessed |
| KOTAKBANK | 2026-12-10T20:56:58 | m_and_a | General Updates | 0.0218 | 0.0208 | 0.81 | not assessed |
| OFSS | 2026-12-16T10:59:12 | capital_raise | Updates | -0.0157 | -0.0157 | 0.82 | not assessed |
| PNB | 2026-12-16T19:37:10 | order_win | Action(s) taken or orders passed | nan | nan | nan | not assessed |
| SHYAMMETL | 2026-12-14T11:48:16 | results | Clarification - Financial Results | -0.0193 | -0.0234 | 0.83 | not assessed |

---
Stops are planned controls, not guaranteed execution prices. Gaps, halts, thin order books and rejected or partial orders can make the realised loss exceed the planned amount.