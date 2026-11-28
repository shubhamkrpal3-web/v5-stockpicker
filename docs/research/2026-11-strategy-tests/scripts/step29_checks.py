"""Checks on the bake-off's momentum results (scratch). Same engine and rules as bakeoff.py, plus:
1. every position-period return of MOM12 / RAMOM / V5M is logged, and the most extreme ones are listed with their raw
   (as-traded) prices so data errors can be spotted;
2. robustness (not selection): universe top 200 instead of 500, 30 names instead of 20, 1.0% cost per side instead of
   0.35%, and the same with the 10 biggest position-period gains removed."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(r"C:\Users\ektan\OneDrive\Documents\Claude\Projects\Automated Stock Picker Model")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "v5_modules"))
import backtest_regime as br  # noqa: E402

START = "2018-01-01"
W = br.load_wide(HERE / "data" / "master_history.csv.gz", START, history_dir=REPO / "data/market_database/history",
                 events_path=HERE / "data" / "corporate_actions.csv")
C, RC, TV = W["CLOSE"], W["RAW"]["CLOSE"].reindex_like(W["CLOSE"]), W["TRADED_VALUE"]
days = C.index
ret = C.pct_change(fill_method=None)
vol90 = ret.rolling(90, min_periods=60).std() * np.sqrt(252)
vol252 = ret.rolling(252, min_periods=200).std() * np.sqrt(252)
m3_1, m6_1, m12_1 = (C.shift(21) / C.shift(k) - 1 for k in (63, 126, 252))
liq = TV.rolling(63, min_periods=40).median()
hist = C.notna().rolling(252, min_periods=1).sum()
ix = pd.read_parquet(HERE / "data" / "indices.parquet")
n5 = ix[ix["INDEX"] == "Nifty 500"].assign(DATE=lambda d: pd.to_datetime(d["DATE"].astype(str), format="%Y%m%d"))
n5 = n5.drop_duplicates("DATE").set_index("DATE")["CLOSE"].astype(float).sort_index().reindex(days).ffill()
end = min(days[-1], n5.dropna().index[-1])
d0 = days[days >= pd.Timestamp(START)]
rebal = [t for t in pd.Series(d0, index=d0).groupby([d0.year, d0.month]).max().tolist() if t < end]
pos = {d: i for i, d in enumerate(days)}
pct = lambda s: s.rank(pct=True)  # noqa: E731
z = lambda s: (s - s.mean()) / s.std()  # noqa: E731


def score(k, t, elig):
    if k == "V5M":
        return (0.625 * (pct(m3_1.loc[t, elig]) + pct(m6_1.loc[t, elig])) / 2 + 0.375 * (1 - pct(vol90.loc[t, elig]))).dropna()
    if k == "MOM12":
        return m12_1.loc[t, elig].dropna()
    v = vol252.loc[t, elig]
    return ((z(m6_1.loc[t, elig] / v) + z(m12_1.loc[t, elig] / v)) / 2).dropna()


def run(k, top=500, n=20, cost=0.0035, drop=None):
    buf, held, w, val, curve, log = 2 * n, [], pd.Series(dtype=float), 1.0, {}, []
    for j, t in enumerate(rebal):
        i = pos[t]
        nxt = rebal[j + 1] if j + 1 < len(rebal) else end
        stop_i = min(pos[nxt] + 1, pos[end]) if nxt != end else pos[end]
        path = days[i + 1: stop_i + 1]
        ok = (RC.loc[t] >= 20) & (hist.loc[t] >= 240) & C.loc[t].notna() & liq.loc[t].notna()
        elig = liq.loc[t][ok].nlargest(top).index
        sc = score(k, t, elig)
        rank = sc.rank(ascending=False)
        keep = [s for s in held if s in rank.index and rank[s] <= buf]
        names = keep + [s for s in sc.sort_values(ascending=False).index if s not in keep][:max(n - len(keep), 0)]
        tgt = pd.Series(1 / len(names), index=names)
        idx = tgt.index.union(w.index)
        val *= 1 - cost * (tgt.reindex(idx, fill_value=0) - w.reindex(idx, fill_value=0)).abs().sum()
        held = names
        px = C.loc[path, names].ffill()
        rel = px / px.iloc[0]
        if drop:
            for s in names:
                if (str(t.date()), s) in drop:
                    rel[s] = 1.0                                  # remove that position-period's gain entirely
        for s in names:
            log.append({"strategy": k, "rebalance": str(t.date()), "symbol": s, "ret": float(rel[s].iloc[-1] - 1)})
        port = (rel * tgt.values).sum(axis=1)
        for d, v in port.items():
            curve[d] = val * v
        last = rel.iloc[-1] * tgt.values
        val *= port.iloc[-1]
        w = last / port.iloc[-1]
    s = pd.Series(curve).sort_index()
    s = s[~s.index.duplicated(keep="last")]
    return s, pd.DataFrame(log)


def cagr(s, a, b):
    x = s[a:b]
    t = (x.index[-1] - x.index[0]).days / 365.25
    return round(((x.iloc[-1] / x.iloc[0]) ** (1 / t) - 1) * 100, 1)


def mdd(s, a, b):
    x = s[a:b]
    return round(((x / x.cummax()) - 1).min() * 100, 1)


out = {"nifty500": {"design": cagr(n5, "2018-01-01", "2021-12-31"), "holdout": cagr(n5, "2022-01-01", str(end.date())),
                    "dd_holdout": mdd(n5, "2022-01-01", str(end.date()))}}
logs = []
for k in ("MOM12", "RAMOM", "V5M"):
    base, lg = run(k)
    logs.append(lg)
    top10 = lg.nlargest(10, "ret")
    drop = set(zip(top10["rebalance"], top10["symbol"]))
    rows = {"base (top500, 20 names, 0.35%)": base}
    rows["top 200 universe"] = run(k, top=200)[0]
    rows["30 names"] = run(k, n=30)[0]
    rows["1.0% cost per side"] = run(k, cost=0.010)[0]
    rows["10 biggest position gains removed"] = run(k, drop=drop)[0]
    out[k] = {name: {"design": cagr(s, "2018-01-01", "2021-12-31"), "holdout": cagr(s, "2022-01-01", str(end.date())),
                     "dd_holdout": mdd(s, "2022-01-01", str(end.date()))} for name, s in rows.items()}
L = pd.concat(logs)
ext = L.nlargest(25, "ret").copy()


def raw_path(sym, reb):
    t = pd.Timestamp(reb)
    i = pos[t]
    seg = days[i + 1: i + 26]
    r = RC.loc[seg, sym]
    a = C.loc[seg, sym]
    jump = (r.pct_change().abs()).max()
    return f"raw {r.iloc[0]:.2f}->{r.dropna().iloc[-1]:.2f} adj {a.iloc[0]:.2f}->{a.dropna().iloc[-1]:.2f} max 1d raw move {jump:.0%}"


ext["prices"] = [raw_path(s, r) for s, r in zip(ext["symbol"], ext["rebalance"])]
out["extreme_position_periods"] = ext.assign(ret=lambda d: (d["ret"] * 100).round(1)).to_dict("records")
out["share_of_periods_over_50pct"] = {k: round(float((g["ret"] > 0.5).mean() * 100), 2) for k, g in L.groupby("strategy")}
(HERE / "checks.json").write_text(json.dumps(out, indent=2, default=str))
pd.set_option("display.width", 220)
print("Nifty 500:", out["nifty500"])
for k in ("MOM12", "RAMOM", "V5M"):
    print(f"\n=== {k} (CAGR %, holdout drawdown %) ===")
    print(pd.DataFrame(out[k]).T.to_string())
print("\n=== 25 largest one-month position returns (all three strategies) ===")
print(ext[["strategy", "rebalance", "symbol", "ret", "prices"]].assign(ret=lambda d: (d["ret"] * 100).round(1)).to_string(index=False))
print("\nshare of position-months above +50%:", out["share_of_periods_over_50pct"])
