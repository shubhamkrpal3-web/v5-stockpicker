# Research run — post_close — 2026-12-16 08:10 UTC

> Decision support for personal use. Not investment advice. No orders are placed. The default output is NO TRADE.

**Approved candidates: 0** · rejected: 34 · risk config: `example (not configured)`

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
| equity_eod | FRESH | 20261215 | 0 | 0 |
| indices | FRESH | 20261215 | 0 | 1 |
| macro | FRESH | 20261216 | 0 | 3 |
| fno_summary | FRESH | 20261215 | 0 | 0 |
| participant_oi | FRESH | 20261215 | 0 | - |
| fii_dii_cash | FRESH | 20261215 | 0 | - |
| corporate_actions | FRESH | 20261216 | 0 | - |
| fundamentals | FRESH | 20261216 | 0 | 30 |

Expected session: 20261215

## Market state

As of 2026-12-15: **RISK_NEU** · index NSE Nifty 500 · breadth 47% above 50-DMA · realised vol 12.6% · India VIX 14.25 · risk appetite z 0.319

Risk appetite components (z): inr_strength_20d +1.28, fii_index_futures_long_share -0.45, breadth +0.13

Institutional cash flows 2026-12-15: FII +1,068 cr, DII -2,476 cr (history: 16 sessions)

### Measured macro relationships (daily changes vs Nifty 500)

| factor | label | corr [95% CI] | 126d corr | 126d beta | sign agreement | best lead (k: corr) | n |
|---|---|---|---|---|---|---|---|
| gold_inr | weak | +0.022 [-0.02, +0.06] | 0.089 | 0.04 | 0.52 | 1: +0.077 * | 2263 |
| gsec_10y_index | moderate | +0.098 [+0.06, +0.14] | 0.524 | 1.7971 | 0.74 | 1: -0.037 | 2420 |
| usdinr | stable | -0.104 [-0.14, -0.06] | -0.017 | -0.0253 | 0.86 | 2: -0.036 | 2411 |
| brent | moderate | +0.058 [+0.02, +0.10] | -0.262 | -0.0608 | 0.66 | 3: +0.094 * | 2265 |
| us10y_bp | stable | +0.067 [+0.03, +0.11] | -0.21 | -0.0003 | 0.77 | 4: -0.077 * | 2257 |
| sp500 | stable | +0.248 [+0.21, +0.29] | 0.008 | 0.0057 | 0.97 | 1: +0.275 * | 2257 |
| india_vix_change | stable | -0.609 [-0.63, -0.58] | -0.689 | -0.0072 | 1.0 | 2: -0.090 * | 2421 |
| fii_cash_net_cr | insufficient | | | | | | 16 |
| fii_idxfut_net_change | stable | +0.348 [+0.30, +0.39] | 0.364 | 0.0 | 1.0 | 2: +0.070 * | 1325 |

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
| PHOENIXLTD | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ETERNAL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| DLF | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| TVSMOTOR | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ANANDRATHI | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| KOTAKBANK | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PNB | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ICICIBANK | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| LEMONTREE | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SHYAMMETL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| MBAPL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PHARMABEES | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| MANOMAY | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SHIVAUM | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |


## Equity derivatives

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| INDHOTEL | Bull call spread 25-Jan-2027 920/1000 CE x1 lot (1000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ETERNAL | Bull call spread 25-Jan-2027 410/450 CE x1 lot (2425) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| TVSMOTOR | Bull call spread 25-Jan-2027 4500/5000 CE x1 lot (175) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| DLF | Bull call spread 25-Jan-2027 820/880 CE x1 lot (950) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| KOTAKBANK | Bull call spread 25-Jan-2027 520/560 CE x1 lot (2000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PNB | Bull call spread 25-Jan-2027 147/160 CE x1 lot (8000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PHOENIXLTD | Bull call spread 25-Jan-2027 2400/2500 CE x1 lot (350) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ICICIBANK | Bull call spread 25-Jan-2027 1670/1810 CE x1 lot (700) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ANANDRATHI | Bull call spread 25-Jan-2027 2420/2540 CE x1 lot (250) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |

- NO TRADE note: views without a suitable contract: SHIVAUM: not in the current NSE F&O contract list; MBAPL: not in the current NSE F&O contract list; MANOMAY: not in the current NSE F&O contract list; PHARMABEES: not in the current NSE F&O contract list; SHYAMMETL: not in the current NSE F&O contract list; LEMONTREE: not in the current NSE F&O contract list
- NO TRADE note: bearish expressions: no validated bearish setup feeds this engine yet

## Intraday short

**NO TRADE**

- NO TRADE note: engine disabled in config (needs a live intraday feed)

## Recent material filings for candidate names

| symbol | published | category | subject | day-0 abnormal | CAR 0-4 | turnover x | expectation gap |
|---|---|---|---|---|---|---|---|
| GLAXO | 2026-12-15T19:19:44 | order_win | Action(s) taken or orders passed | nan | nan | nan | not assessed |
| ICICIBANK | 2026-12-15T21:35:28 | credit_rating | Credit Rating | nan | nan | nan | not assessed |
| ICICIBANK | 2026-12-15T20:42:59 | credit_rating | Credit Rating | nan | nan | nan | not assessed |
| ICICIBANK | 2026-12-15T10:43:29 | capital_raise | ESOP/ESOS/ESPS | -0.0063 | -0.0063 | 1.01 | not assessed |
| ICICIBANK | 2026-12-11T10:54:13 | capital_raise | ESOP/ESOS/ESPS | 0.0094 | 0.0074 | 0.56 | not assessed |
| ICICIBANK | 2026-12-10T18:56:11 | regulatory | General Updates | 0.0094 | 0.0074 | 0.56 | not assessed |
| ICICIBANK | 2026-12-08T11:01:37 | capital_raise | ESOP/ESOS/ESPS | 0.0077 | 0.0191 | 0.99 | not assessed |
| IRCTC | 2026-12-15T13:10:45 | regulatory | General Updates | 0.0076 | 0.0076 | 0.83 | not assessed |
| KOTAKBANK | 2026-12-11T11:59:57 | capital_raise | ESOP/ESOS/ESPS | 0.0218 | 0.0159 | 0.81 | not assessed |
| KOTAKBANK | 2026-12-10T20:56:58 | m_and_a | General Updates | 0.0218 | 0.0159 | 0.81 | not assessed |
| MBAPL | 2026-12-08T13:30:08 | credit_rating | Credit Rating- Others | -0.0065 | -0.0085 | 0.42 | not assessed |
| OFSS | 2026-12-16T10:59:12 | capital_raise | Updates | nan | nan | nan | not assessed |
| SHIVAUM | 2026-12-11T11:18:49 | results | Clarification - Financial Results | -0.0035 | 0.0021 | 4.23 | not assessed |
| SHYAMMETL | 2026-12-14T11:48:16 | results | Clarification - Financial Results | -0.0193 | -0.0431 | 0.83 | not assessed |
| TVSMOTOR | 2026-12-15T13:00:30 | m_and_a | Acquisition | 0.0198 | 0.0198 | 0.84 | not assessed |
| TVSMOTOR | 2026-12-10T19:28:30 | m_and_a | Acquisition | 0.0388 | 0.0415 | 1.13 | not assessed |

---
Stops are planned controls, not guaranteed execution prices. Gaps, halts, thin order books and rejected or partial orders can make the realised loss exceed the planned amount.