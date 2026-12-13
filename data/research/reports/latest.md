# Research run — post_close — 2026-12-11 08:40 UTC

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
| equity_eod | FRESH | 20261210 | 0 | 0 |
| indices | FRESH | 20261210 | 0 | 1 |
| macro | FRESH | 20261211 | 0 | 3 |
| fno_summary | FRESH | 20261210 | 0 | 0 |
| participant_oi | FRESH | 20261210 | 0 | - |
| fii_dii_cash | FRESH | 20261210 | 0 | - |
| corporate_actions | FRESH | 20261211 | 0 | - |
| fundamentals | FRESH | 20261211 | 0 | 30 |

Expected session: 20261210

## Market state

As of 2026-12-10: **RISK_NEU** · index NSE Nifty 500 · breadth 49% above 50-DMA · realised vol 13.3% · India VIX 14.52 · risk appetite z 0.433

Risk appetite components (z): inr_strength_20d +1.48, fii_index_futures_long_share -0.43, breadth +0.24

Institutional cash flows 2026-12-10: FII +4,986 cr, DII +3,944 cr (history: 14 sessions)

### Measured macro relationships (daily changes vs Nifty 500)

| factor | label | corr [95% CI] | 126d corr | 126d beta | sign agreement | best lead (k: corr) | n |
|---|---|---|---|---|---|---|---|
| gold_inr | weak | +0.022 [-0.02, +0.06] | 0.096 | 0.0433 | 0.52 | 1: +0.078 * | 2260 |
| gsec_10y_index | moderate | +0.097 [+0.06, +0.14] | 0.519 | 1.7772 | 0.74 | 1: -0.037 | 2418 |
| usdinr | stable | -0.104 [-0.14, -0.07] | -0.021 | -0.0317 | 0.86 | 2: -0.036 | 2408 |
| brent | moderate | +0.058 [+0.02, +0.10] | -0.266 | -0.06 | 0.66 | 3: +0.094 * | 2262 |
| us10y_bp | stable | +0.067 [+0.03, +0.11] | -0.186 | -0.0003 | 0.77 | 4: -0.077 * | 2254 |
| sp500 | stable | +0.248 [+0.21, +0.29] | 0.013 | 0.0105 | 0.97 | 1: +0.276 * | 2254 |
| india_vix_change | stable | -0.609 [-0.63, -0.58] | -0.701 | -0.0073 | 1.0 | 2: -0.090 * | 2418 |
| fii_cash_net_cr | insufficient | | | | | | 14 |
| fii_idxfut_net_change | stable | +0.348 [+0.30, +0.39] | 0.38 | 0.0 | 1.0 | 2: +0.070 * | 1322 |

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
| OFSS | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| EMMVEE | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| NATIONALUM | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| GLAXO | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |

- NO TRADE note: Financial Services excluded: bank/NBFC metrics (NIM, credit cost, GNPA, capital adequacy) are not yet collected

## Swing

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| AUROPHARMA | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| INDHOTEL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| LALPATHLAB | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ANANDRATHI | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| KOTAKBANK | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| TVSMOTOR | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PETRONET | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ICICIBANK | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| DLF | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ETERNAL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| SHYAMMETL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PHARMABEES | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| MBAPL | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| MANOMAY | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ABSL10BANK | NSE EQ (delivery) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |


## Equity derivatives

**NO TRADE**

Rejected by the risk engine:

| symbol | instrument | grade | stopped at | reason |
|---|---|---|---|---|
| AUROPHARMA | Bull call spread 25-Jan-2027 1900/2040 CE x1 lot (550) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| KOTAKBANK | Bull call spread 25-Jan-2027 510/560 CE x1 lot (2000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ETERNAL | Bull call spread 25-Jan-2027 410/450 CE x1 lot (2425) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ANANDRATHI | Bull call spread 25-Jan-2027 2480/2560 CE x1 lot (250) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| ICICIBANK | Bull call spread 25-Jan-2027 1660/1820 CE x1 lot (700) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| INDHOTEL | Bull call spread 25-Jan-2027 920/990 CE x1 lot (1000) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| PETRONET | Bull call spread 25-Jan-2027 350/365 CE x1 lot (1900) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| DLF | Bull call spread 25-Jan-2027 790/860 CE x1 lot (950) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |
| TVSMOTOR | Bull call spread 25-Jan-2027 4350/4750 CE x1 lot (175) | C | risk_budget | risk budget not configured (10 items; see the Risk budget section) |

- NO TRADE note: views without a suitable contract: MANOMAY: not in the current NSE F&O contract list; PHARMABEES: not in the current NSE F&O contract list; LALPATHLAB: not in the current NSE F&O contract list; MBAPL: not in the current NSE F&O contract list; SHYAMMETL: not in the current NSE F&O contract list; ABSL10BANK: not in the current NSE F&O contract list
- NO TRADE note: bearish expressions: no validated bearish setup feeds this engine yet

## Intraday short

**NO TRADE**

- NO TRADE note: engine disabled in config (needs a live intraday feed)

## Recent material filings for candidate names

| symbol | published | category | subject | day-0 abnormal | CAR 0-4 | turnover x | expectation gap |
|---|---|---|---|---|---|---|---|
| AUROPHARMA | 2026-12-05T23:02:36 | m_and_a | Acquisition | 0.0053 | -0.02 | 0.5 | not assessed |
| ICICIBANK | 2026-12-11T10:54:13 | capital_raise | ESOP/ESOS/ESPS | nan | nan | nan | not assessed |
| ICICIBANK | 2026-12-10T18:56:11 | regulatory | General Updates | nan | nan | nan | not assessed |
| ICICIBANK | 2026-12-08T11:01:37 | capital_raise | ESOP/ESOS/ESPS | 0.0077 | 0.0054 | 0.99 | not assessed |
| KOTAKBANK | 2026-12-11T11:59:57 | capital_raise | ESOP/ESOS/ESPS | nan | nan | nan | not assessed |
| KOTAKBANK | 2026-12-10T20:56:58 | m_and_a | General Updates | nan | nan | nan | not assessed |
| LALPATHLAB | 2026-12-09T19:46:25 | management | Updates | -0.0142 | -0.0142 | 0.61 | not assessed |
| MBAPL | 2026-12-08T13:30:08 | credit_rating | Credit Rating- Others | -0.0065 | -0.0079 | 0.42 | not assessed |
| PETRONET | 2026-12-10T13:27:24 | regulatory | General Updates | 0.0004 | 0.0004 | 0.75 | not assessed |
| PETRONET | 2026-12-08T16:21:20 | management | Change in Director(s) | 0.0203 | 0.0207 | 0.85 | not assessed |
| TVSMOTOR | 2026-12-10T19:28:30 | m_and_a | Acquisition | nan | nan | nan | not assessed |

---
Stops are planned controls, not guaranteed execution prices. Gaps, halts, thin order books and rejected or partial orders can make the realised loss exceed the planned amount.