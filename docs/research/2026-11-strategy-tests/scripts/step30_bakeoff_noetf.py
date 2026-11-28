"""[step30 copy: step29 bake-off rerun with Amendment 1 - ETFs removed from the universe; nothing else changed]
Strategy bake-off for V5 (scratch research; reads the repository and main's exported data, writes only here).

PRE-REGISTERED before running (2026-11-28). Nothing below is changed after seeing results.

Universe at each month-end close t: NSE EQ, raw close >= Rs 20, at least 240 valid closes in the last 252 sessions,
top 500 by 63-session median traded value (a Nifty-500-like investable set). No quality gate: fundamentals are not
point-in-time, so any quality filter would use future information.

Execution: scores from data up to the month-end close t; trades at the NEXT session's close (one-day lag); holdings
drift with prices until the next rebalance; equal weight at each rebalance; 0.35% cost per side on traded value (the
assumption of the existing V5 backtest). Prices are split/bonus adjusted; dividends are excluded for every strategy and
for the Nifty 500 price index alike. A stock that stops trading is held at its last price until the next rebalance.

Portfolios hold N = 20 names. Buffer: a holding is kept while it ranks within the top 40; free places go to the best
ranked names not held. Candidates (standard factor definitions, not tuned):
  NIFTY500  Nifty 500 price index, bought and held                                  (passive baseline)
  EW500     every name in the universe, equal weight, monthly                       ("average stock" baseline)
  V5M       the current V5 score (62.5% skip-month momentum 3-1/6-1 + 37.5% low 90d vol), monthly, no stops
  MOM12     12-1 momentum (close 21 sessions ago / close 252 sessions ago - 1)
  RAMOM     risk-adjusted momentum: mean z-score of (6-1 return / 1y vol) and (12-1 return / 1y vol)
  LOWVOL    lowest 1-year volatility
  V5M_TF    V5M with a trend filter: 100% invested when Nifty 500 > its 200-day average at t, else 50% (rest in cash)
Reference only (different engine, recorded run): V5 swing as live (weekly, 2 ATR stop, 4 ATR trail, regime sizing).

Periods: design 2018-01..2021-12; holdout 2022-01..end; full. Metrics: CAGR, volatility, max drawdown, excess CAGR vs
Nifty 500 and EW500, t-stat of monthly excess vs Nifty 500, monthly hit rate, annual one-way turnover.
Qualifies only if it beats BOTH baselines on CAGR in BOTH periods with drawdown no worse than Nifty 500's + 10 points.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(r"C:\Users\ektan\OneDrive\Documents\Claude\Projects\Automated Stock Picker Model")
HERE = Path(__file__).resolve().parent.parent / "step29"      # read step29 data
OUT = Path(__file__).resolve().parent
ETFS = set((OUT / "etf_symbols_final.txt").read_text().split())
sys.path.insert(0, str(REPO / "v5_modules"))
import backtest_regime as br  # noqa: E402

N, BUF, COST = 20, 40, 0.0035
START = "2018-01-01"

W = br.load_wide(HERE / "data" / "master_history.csv.gz", START, history_dir=REPO / "data/market_database/history",
                 events_path=HERE / "data" / "corporate_actions.csv")
C, RC, TV = W["CLOSE"], W["RAW"]["CLOSE"].reindex_like(W["CLOSE"]), W["TRADED_VALUE"]
days = C.index
ret = C.pct_change(fill_method=None)
vol90 = ret.rolling(90, min_periods=60).std() * np.sqrt(252)
vol252 = ret.rolling(252, min_periods=200).std() * np.sqrt(252)
m3_1 = C.shift(21) / C.shift(63) - 1
m6_1 = C.shift(21) / C.shift(126) - 1
m12_1 = C.shift(21) / C.shift(252) - 1
liq = TV.rolling(63, min_periods=40).median()
hist = C.notna().rolling(252, min_periods=1).sum()

ix = pd.read_parquet(HERE / "data" / "indices.parquet")
n5 = ix[ix["INDEX"] == "Nifty 500"].assign(DATE=lambda d: pd.to_datetime(d["DATE"].astype(str), format="%Y%m%d"))
n5 = n5.drop_duplicates("DATE").set_index("DATE")["CLOSE"].astype(float).sort_index()
n5 = n5.reindex(days).ffill()
n5_200 = n5.rolling(200, min_periods=150).mean()

end = min(days[-1], n5.dropna().index[-1])
d0 = days[days >= pd.Timestamp(START)]
month_end = pd.Series(d0, index=d0).groupby([d0.year, d0.month]).max().tolist()
rebal = [t for t in month_end if t < end]


def pct(s):
    return s.rank(pct=True)


def z(s):
    return (s - s.mean()) / s.std()


def scores(t, elig):
    out = {}
    mr = (pct(m3_1.loc[t, elig]) + pct(m6_1.loc[t, elig])) / 2
    out["V5M"] = 0.625 * mr + 0.375 * (1 - pct(vol90.loc[t, elig]))
    out["MOM12"] = m12_1.loc[t, elig]
    v = vol252.loc[t, elig]
    out["RAMOM"] = (z(m6_1.loc[t, elig] / v) + z(m12_1.loc[t, elig] / v)) / 2
    out["LOWVOL"] = -v
    out["V5M_TF"] = out["V5M"]
    return {k: s.dropna() for k, s in out.items()}


def universe(t):
    ok = (RC.loc[t] >= 20) & (hist.loc[t] >= 240) & C.loc[t].notna() & liq.loc[t].notna()
    ok &= ~C.columns.isin(list(ETFS))
    cand = liq.loc[t][ok]
    return cand.nlargest(500).index


def pick(score, held):
    rank = score.rank(ascending=False)
    keep = [s for s in held if s in rank.index and rank[s] <= BUF]
    rest = [s for s in score.sort_values(ascending=False).index if s not in keep]
    return keep + rest[:max(N - len(keep), 0)]


strategies = ["EW500", "V5M", "MOM12", "RAMOM", "LOWVOL", "V5M_TF"]
held = {k: [] for k in strategies}
weights = {k: pd.Series(dtype=float) for k in strategies}     # current drifted weights (sum = invested fraction)
value = {k: 1.0 for k in strategies}
curve = {k: {} for k in strategies}
turnover = {k: 0.0 for k in strategies}
picks_log = []
pos = {d: i for i, d in enumerate(days)}

for j, t in enumerate(rebal):
    i = pos[t]
    if i + 1 >= len(days):
        break
    exe = days[i + 1]                                          # trade at next session's close
    nxt = rebal[j + 1] if j + 1 < len(rebal) else end
    stop_i = min(pos[nxt] + 1, pos[end]) if nxt != end else pos[end]
    path = days[i + 1: stop_i + 1]
    elig = universe(t)
    sc = scores(t, elig)
    for k in strategies:
        if k == "EW500":
            names = list(elig)
            expo = 1.0
        else:
            names = pick(sc[k], held[k])
            expo = 1.0 if k != "V5M_TF" or not (n5.loc[t] < n5_200.loc[t]) else 0.5
        target = pd.Series(expo / len(names), index=names) if names else pd.Series(dtype=float)
        allidx = target.index.union(weights[k].index)
        traded = (target.reindex(allidx, fill_value=0) - weights[k].reindex(allidx, fill_value=0)).abs().sum()
        value[k] *= (1 - COST * traded)
        turnover[k] += traded / 2
        held[k] = names
        px = C.loc[path, names].ffill()
        rel = px / px.iloc[0]
        port = (rel * target.values).sum(axis=1) + (1 - expo)    # cash earns nothing
        for d, v in port.items():
            curve[k][d] = value[k] * v
        last = rel.iloc[-1] * target.values
        value[k] *= port.iloc[-1]
        weights[k] = last / port.iloc[-1] if port.iloc[-1] > 0 else last
    if t >= pd.Timestamp("2026-06-01"):
        picks_log.append({"date": str(t.date()), **{k: held[k][:N] for k in ("V5M", "MOM12", "RAMOM")}})

eq = pd.DataFrame({k: pd.Series(v) for k, v in curve.items()}).sort_index()
eq = eq[~eq.index.duplicated(keep="last")]
eq["NIFTY500"] = n5.reindex(eq.index) / n5.reindex(eq.index).iloc[0]
eq = eq.dropna()

ref = pd.read_csv(REPO / "backtests/registry/equity_fixed.csv", index_col=0, parse_dates=True).iloc[:, 0]


def stats(s, b, bw):
    s, b, bw = s.dropna(), b.reindex(s.index).ffill(), bw.reindex(s.index).ffill()
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    cagr = (s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1
    cb = (b.iloc[-1] / b.iloc[0]) ** (1 / yrs) - 1
    cw = (bw.iloc[-1] / bw.iloc[0]) ** (1 / yrs) - 1
    r = s.pct_change().dropna()
    ms, mb = s.resample("ME").last().pct_change().dropna(), b.resample("ME").last().pct_change().dropna()
    ex = (ms - mb).dropna()
    return {"cagr": round(cagr * 100, 1), "vol": round(r.std() * np.sqrt(252) * 100, 1),
            "maxdd": round(((s / s.cummax()) - 1).min() * 100, 1),
            "excess_vs_nifty500": round((cagr - cb) * 100, 1), "excess_vs_ew500": round((cagr - cw) * 100, 1),
            "t_monthly_excess": round(ex.mean() / ex.std() * np.sqrt(len(ex)), 2) if ex.std() > 0 else None,
            "hit_rate": round((ex > 0).mean() * 100), "years": round(yrs, 1)}


periods = {"design 2018-2021": ("2018-01-01", "2021-12-31"), "holdout 2022-2026": ("2022-01-01", str(end.date())),
           "full": ("2018-01-01", str(end.date())), "paper period 15 Jun 2026-": ("2026-06-15", str(end.date()))}
res = {}
for p, (a, zz) in periods.items():
    sub = eq.loc[a:zz]
    res[p] = {k: stats(sub[k], sub["NIFTY500"], sub["EW500"]) for k in ["NIFTY500", "EW500"] + strategies[1:]}
    r = ref.loc[a:zz]
    if len(r) > 20:
        res[p]["V5_SWING_REF"] = stats(r, eq["NIFTY500"].reindex(r.index).ffill(), eq["EW500"].reindex(r.index).ffill())
yrs_total = (eq.index[-1] - eq.index[0]).days / 365.25
res["annual_turnover_pct"] = {k: round(turnover[k] / yrs_total * 100) for k in strategies}
dd_n = {p: res[p]["NIFTY500"]["maxdd"] for p in ("design 2018-2021", "holdout 2022-2026")}
res["qualifies"] = {k: all(res[p][k]["excess_vs_nifty500"] > 0 and res[p][k]["excess_vs_ew500"] > 0 and
                           res[p][k]["maxdd"] >= dd_n[p] - 10 for p in dd_n) for k in strategies[1:]}
yearly = eq.resample("YE").last().pct_change()
yearly.iloc[0] = eq.resample("YE").last().iloc[0] - 1
res["yearly_pct"] = {str(d.year): {k: round(v * 100, 1) for k, v in row.items()} for d, row in yearly.iterrows()}
res["end"] = str(end.date())
res["latest_picks"] = picks_log[-1] if picks_log else None
(OUT / "results_bakeoff_noetf.json").write_text(json.dumps(res, indent=2))
eq.to_csv(OUT / "equity_bakeoff_noetf.csv")
for p in periods:
    print(f"\n=== {p} ===")
    print(pd.DataFrame(res[p]).T[["cagr", "vol", "maxdd", "excess_vs_nifty500", "excess_vs_ew500", "t_monthly_excess",
                                  "hit_rate"]].to_string())
print("\nannual one-way turnover %:", res["annual_turnover_pct"])
print("qualifies:", res["qualifies"])
print("\nyearly %:")
print(pd.DataFrame(res["yearly_pct"]).T.to_string())
print("\nend", res["end"])
