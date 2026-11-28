"""Point-in-time quality gate at every month-end (scratch). Rules: PREREGISTRATION.md (the live V5 thresholds).

For each rebalance date t and each top-500 member: take the latest annual column whose USABLE_FROM <= t and test
ROCE >= 12, Borrowings / (Equity Capital + Reserves) <= 1 (equity > 0), CFO > 0, market cap >= Rs 500 Cr
(today's Screener market cap x adjusted close at t / latest adjusted close). Missing values fail; a missing page fails.
Writes gate.parquet and prints coverage and a survivorship check."""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CA = HERE / "cache"
C = pd.read_parquet(CA / "CLOSE.parquet")
# membership: the corrected (ETF-free, Amendment 1) monthly top-500 universe, computed as in techno_funda.py
RC, TV = pd.read_parquet(CA / "RAW_CLOSE.parquet"), pd.read_parquet(CA / "TRADED_VALUE.parquet")
ETFS = set((HERE / "etf_symbols_final.txt").read_text().split())
liq, hist = TV.rolling(63, min_periods=40).median(), C.notna().rolling(252, min_periods=1).sum()
rebals0 = sorted(pd.to_datetime(pd.read_parquet(CA / "universe_members.parquet")["REBAL"].unique()))
recs = []
for t in rebals0:
    ok = (RC.loc[t] >= 20) & (hist.loc[t] >= 240) & C.loc[t].notna() & liq.loc[t].notna() & ~C.columns.isin(list(ETFS))
    recs += [(t, s) for s in liq.loc[t][ok].nlargest(500).index]
mem = pd.DataFrame(recs, columns=["REBAL", "SYMBOL"])
fa = pd.read_parquet(HERE / "fundamentals_annual.parquet").sort_values(["SYMBOL", "PERIOD_END"])
pages = pd.read_parquet(HERE / "fundamentals_pages.parquet")
has_page = set(pages.loc[pages["ANNUAL_COLUMNS"] > 0, "SYMBOL"])
last_close = C.ffill().iloc[-1]
by_sym = {s: g for s, g in fa.groupby("SYMBOL")}

rows = []
for t, grp in mem.groupby("REBAL"):
    for s in grp["SYMBOL"]:
        r = {"REBAL": t, "SYMBOL": s, "HAS_PAGE": s in has_page}
        g = by_sym.get(s)
        use = g[g["USABLE_FROM"] <= t] if g is not None else None
        if use is None or not len(use):
            r.update({"HAS_DATA": False, "PASS": False, "FAIL": "no usable annual data" if r["HAS_PAGE"] else "no page"})
            rows.append(r)
            continue
        x = use.iloc[-1]
        eq = (x.get("EQUITY_CAPITAL") or np.nan) + (x.get("RESERVES") or np.nan)
        de = x["BORROWINGS"] / eq if pd.notna(x.get("BORROWINGS")) and pd.notna(eq) and eq > 0 else np.nan
        px_t, px_last = C.at[t, s] if s in C.columns else np.nan, last_close.get(s, np.nan)
        mcap = x["MCAP_NOW_CR"] * px_t / px_last if pd.notna(x.get("MCAP_NOW_CR")) and px_last > 0 else np.nan
        checks = {"ROCE>=12": pd.notna(x.get("ROCE")) and x["ROCE"] >= 12,
                  "D/E<=1": pd.notna(de) and de <= 1,
                  "CFO>0": pd.notna(x.get("CFO")) and x["CFO"] > 0,
                  "MCAP>=500Cr": pd.notna(mcap) and mcap >= 500}
        r.update({"HAS_DATA": True, "FY": x["PERIOD_END"].date(), "ROCE": x.get("ROCE"), "DE": de, "CFO": x.get("CFO"),
                  "MCAP_CR": mcap, "PASS": all(checks.values()),
                  "FAIL": "; ".join(k for k, v in checks.items() if not v)})
        rows.append(r)
gate = pd.DataFrame(rows)
gate["FY"] = gate["FY"].astype(str)
gate.to_parquet(HERE / "gate.parquet")

print(f"member-months {len(gate)}, with page {gate['HAS_PAGE'].mean():.1%}, with usable data {gate['HAS_DATA'].mean():.1%}, "
      f"pass {gate['PASS'].mean():.1%}")
yr = gate.assign(Y=gate["REBAL"].dt.year).groupby("Y").agg(pass_rate=("PASS", "mean"), data=("HAS_DATA", "mean"))
print(yr.round(3).to_string())
fails = gate.loc[gate["HAS_DATA"] & ~gate["PASS"], "FAIL"].str.split("; ").explode().value_counts()
print("failing rule counts (member-months with data):", fails.to_dict())
# survivorship: next-month return of members with no usable data vs the rest
nxt = {}
rebals = sorted(gate["REBAL"].unique())
for a, b in zip(rebals[:-1], rebals[1:]):
    nxt[a] = C.loc[b] / C.loc[a] - 1
gate["NEXT_RET"] = [nxt[t].get(s, np.nan) if t in nxt else np.nan for t, s in zip(gate["REBAL"], gate["SYMBOL"])]
print("mean next-month return: no data %.2f%%, with data %.2f%%, pass %.2f%%, fail(with data) %.2f%%" % (
    gate.loc[~gate["HAS_DATA"], "NEXT_RET"].mean() * 100, gate.loc[gate["HAS_DATA"], "NEXT_RET"].mean() * 100,
    gate.loc[gate["PASS"], "NEXT_RET"].mean() * 100, gate.loc[gate["HAS_DATA"] & ~gate["PASS"], "NEXT_RET"].mean() * 100))
nod = gate[~gate["HAS_DATA"]]
print("symbols with no usable data:", nod["SYMBOL"].nunique(), "e.g.", sorted(nod["SYMBOL"].unique())[:25])
