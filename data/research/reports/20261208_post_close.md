# Research run — post_close — 2026-12-08 05:48 UTC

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
| equity_eod | FRESH | 20261207 | 0 | 0 |
| indices | FRESH | 20261207 | 0 | 1 |
| macro | FRESH | 20261208 | 0 | 3 |
| fno_summary | FRESH | 20261207 | 0 | 0 |
| participant_oi | FRESH | 20261207 | 0 | - |
| fii_dii_cash | FRESH | 20261207 | 0 | - |
| corporate_actions | FRESH | 20261208 | 0 | - |
| fundamentals | FRESH | 20261208 | 0 | 30 |

Expected session: 20261207

## Market state

As of 2026-12-07: **RISK_NEU** · index NSE Nifty 500 · breadth 49% above 50-DMA · realised vol 15.3% · India VIX 14.96 · risk appetite z 0.351

Risk appetite components (z): inr_strength_20d +1.34, fii_index_futures_long_share -0.54, breadth +0.25

Institutional cash flows 2026-12-07: FII +684 cr, DII +3,345 cr (history: 11 sessions)

### Measured macro relationships (daily changes vs Nifty 500)

| factor | label | corr [95% CI] | 126d corr | 126d beta | sign agreement | best lead (k: corr) | n |
|---|---|---|---|---|---|---|---|
| gold_inr | weak | +0.021 [-0.02, +0.06] | 0.045 | 0.0211 | 0.52 | 1: +0.078 * | 2257 |
| gsec_10y_index | moderate | +0.097 [+0.06, +0.14] | 0.526 | 1.8245 | 0.74 | 1: -0.037 | 2415 |
| usdinr | stable | -0.104 [-0.14, -0.07] | -0.026 | -0.0413 | 0.86 | 2: -0.036 | 2405 |
| brent | moderate | +0.058 [+0.02, +0.10] | -0.268 | -0.0624 | 0.66 | 3: +0.094 * | 2259 |
| us10y_bp | stable | +0.067 [+0.03, +0.11] | -0.211 | -0.0004 | 0.77 | 4: -0.078 * | 2251 |
| sp500 | stable | +0.247 [+0.21, +0.29] | 0.076 | 0.0665 | 0.97 | 1: +0.276 * | 2251 |
| india_vix_change | stable | -0.609 [-0.63, -0.58] | -0.714 | -0.0074 | 1.0 | 2: -0.090 * | 2415 |
| fii_cash_net_cr | insufficient | | | | | | 11 |
| fii_idxfut_net_change | stable | +0.348 [+0.30, +0.39] | 0.381 | 0.0 | 1.0 | 2: +0.070 * | 1319 |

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
| GODFRYPHLP | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| IRCTC | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| EMMVEE | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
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
| LALPATHLAB | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ANANDRATHI | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PETRONET | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| KOTAKBANK | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| DLF | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ETERNAL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SHREEJISPG | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| BHARTIARTL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| MBAPL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SBC | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PHARMABEES | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| MANOMAY | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| MANBA | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |


## Equity derivatives

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| KOTAKBANK | Bull call spread 25-Jan-2027 530/570 CE x1 lot (2000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ANANDRATHI | Bull call spread 25-Jan-2027 2480/2560 CE x1 lot (250) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ETERNAL | Bull call spread 25-Jan-2027 380/420 CE x1 lot (2425) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| DRREDDY | Bull call spread 25-Jan-2027 1500/1560 CE x1 lot (625) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PETRONET | Bull call spread 25-Jan-2027 340/365 CE x1 lot (1900) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| INDHOTEL | Bull call spread 25-Jan-2027 920/990 CE x1 lot (1000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| DLF | Bull call spread 25-Jan-2027 800/840 CE x1 lot (950) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| BHARTIARTL | Bull call spread 25-Jan-2027 2060/2220 CE x1 lot (475) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |

- NO TRADE note: views without a suitable contract: MANOMAY: not in the current NSE F&O contract list; LALPATHLAB: not in the current NSE F&O contract list; MBAPL: not in the current NSE F&O contract list; MANBA: not in the current NSE F&O contract list; SHREEJISPG: not in the current NSE F&O contract list; PHARMABEES: not in the current NSE F&O contract list; SBC: not in the current NSE F&O contract list
- NO TRADE note: bearish expressions: no validated bearish setup feeds this engine yet

## Intraday short

**NO TRADE**

- NO TRADE note: engine disabled in config (needs a live intraday feed)

## Recent material filings for candidate names

| symbol | published | category | subject | day-0 abnormal | CAR 0-4 | turnover x | expectation gap |
|---|---|---|---|---|---|---|---|
| DLF | 2026-11-30T17:16:03 | regulatory | General Updates | -0.013 | -0.0351 | 0.51 | not assessed |
| DRREDDY | 2026-12-07T10:34:49 | results | Clarification - Financial Results | 0.0376 | 0.0376 | 3.13 | not assessed |
| GLAXO | 2026-12-01T17:15:18 | order_win | Action(s) taken or orders passed | 0.0084 | 0.0423 | 0.3 | not assessed |
| IRCTC | 2026-11-30T11:52:16 | regulatory | General Updates | -0.0063 | -0.0352 | 0.61 | not assessed |
| MANBA | 2026-12-07T10:29:50 | results | Clarification - Financial Results | -0.0108 | -0.0108 | 0.83 | not assessed |
| SUZLON | 2026-12-01T13:11:15 | capital_raise | ESOP/ESOS/ESPS | -0.0099 | -0.0562 | 0.46 | not assessed |

---
Stops are planned controls, not guaranteed execution prices. Gaps, halts, thin order books and rejected or partial orders can make the realised loss exceed the planned amount.