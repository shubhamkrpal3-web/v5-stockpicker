"""Rehearsal of the monthly V5 paper account on real data (scratch; nothing in the repo is written).

1. Parity: for the 2026-10-30 month-end, the live selection (monthly_strategy.compute_target) with the research
   point-in-time gate set must pick exactly what the research engine (step30 techno_funda.py) picks.
2. End to end: run monthly_paper.run on main's data with inception 2026-10-30, so the account rebalances at the
   2 Nov close with the live fundamentals cache and is valued through 27 Nov.
3. The real configuration (inception 2026-11-30): no session to process yet."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

REPO = Path(r"C:\Users\ektan\OneDrive\Documents\Claude\Projects\Automated Stock Picker Model")
HERE = Path(__file__).resolve().parent
S29, S30 = HERE.parent / "step29", HERE.parent / "step30"
sys.path.insert(0, str(REPO / "v5_modules"))
import backtest_regime as br  # noqa: E402
import monthly_paper as mp  # noqa: E402
import monthly_strategy as ms  # noqa: E402
from v5_signal_generator import load_fundamentals  # noqa: E402

MASTER = S29 / "data" / "master_history.csv.gz"
CA = S29 / "data" / "corporate_actions.csv"
FUND = HERE / "data" / "screener.sqlite"

# ---------------- 1. parity with the research engine ----------------
t = pd.Timestamp("2026-10-30")
W = br.load_wide(MASTER, "2025-06-01", history_dir=REPO / "data/market_database/history", events_path=CA)
gate = pd.read_parquet(S30 / "gate.parquet")
gate["REBAL"] = pd.to_datetime(gate["REBAL"])
gset = set(gate.loc[(gate["REBAL"] == t) & gate["PASS"], "SYMBOL"])
syms = list(W["CLOSE"].columns)
fake = pd.DataFrame({"SYMBOL": syms, "roce_pct": [20.0 if s in gset else 1.0 for s in syms], "debt_to_equity": 0.1,
                     "cfo_last_year": 1.0, "promoter_drop_qoq_pp": 0.0, "market_cap_inr": 1e12, "_fetched_ok": True})
known = set(pd.read_csv(REPO / "data/reference/etf_symbols.csv", comment="#")["SYMBOL"])
live, detail, counts = ms.compute_target(t, W, fake, held=[], fetched_ok=set(syms) - known, known=known)

C, RC, TV = W["CLOSE"], W["RAW"]["CLOSE"].reindex_like(W["CLOSE"]), W["TRADED_VALUE"].reindex_like(W["CLOSE"])
ret = C.pct_change(fill_method=None)
vol90 = ret.rolling(90, min_periods=60).std() * (252 ** 0.5)
m3_1, m6_1 = C.shift(21) / C.shift(63) - 1, C.shift(21) / C.shift(126) - 1
liq, hist = TV.rolling(63, min_periods=40).median(), C.notna().rolling(252, min_periods=1).sum()
ok = (RC.loc[t] >= 20) & (hist.loc[t] >= 240) & C.loc[t].notna() & liq.loc[t].notna() & ~C.columns.isin(list(known))
members = liq.loc[t][ok].nlargest(500).index
elig = pd.Index([s for s in members if s in gset])
pct = lambda s: s.rank(pct=True)  # noqa: E731
sc = (0.625 * (pct(m3_1.loc[t, elig]) + pct(m6_1.loc[t, elig])) / 2 + 0.375 * (1 - pct(vol90.loc[t, elig]))).dropna()
research = list(sc.sort_values(ascending=False).index[:20])
print("PARITY 2026-10-30:", "identical" if live == research else "DIFFERENT", "| live counts:", counts)
if live != research:
    print("  live    :", live)
    print("  research:", research)

# ---------------- live fundamentals coverage of that universe ----------------
fdf = load_fundamentals(FUND)
ok_syms = set(fdf.loc[fdf["_fetched_ok"].fillna(False).astype(bool), "SYMBOL"])
uni = ms.universe(t, C, RC, ms.indicators(C, TV), ms.etf_symbols(C.columns, ok_syms, known))
print(f"live Screener cache covers {len(set(uni) & ok_syms)} of the {len(uni)} universe stocks at {t.date()}")

# ---------------- 2. end to end from the October month-end ----------------
out = HERE / "rehearsal_oct"
for f in out.glob("*"):
    f.unlink()
args = SimpleNamespace(out_dir=str(out), capital=200_000.0, inception="20261030", master=str(MASTER),
                       history_dir=str(REPO / "data/market_database/history"), corporate_actions=str(CA),
                       fundamentals=str(FUND))
s = mp.run(args)
print(json.dumps({k: v for k, v in s.items() if k != "processed"}, indent=1, default=str))
print("processed sessions:", len(s["processed"]), s["processed"][0], "->", s["processed"][-1])
print(pd.read_csv(out / "positions.csv").to_string(index=False))
eq = pd.read_csv(out / "equity_log.csv")
print(eq.tail(3).to_string(index=False))
tr = pd.read_csv(out / "trades.csv")
print("trades:", len(tr), "buy value", round(tr.loc[tr.SIDE == "BUY", "VALUE"].sum()), "costs", round(tr["COST"].sum(), 2))
print("--- telegram text ---")
print(mp.message(s, out))
again = mp.run(args)
print("rerun processed:", again["processed"], again.get("note"))

# ---------------- 3. the real configuration ----------------
out2 = HERE / "rehearsal_live_config"
for f in out2.glob("*"):
    f.unlink()
args2 = SimpleNamespace(**{**vars(args), "out_dir": str(out2), "inception": "20261130"})
s2 = mp.run(args2)
print("live config:", s2.get("note"), "| files:", sorted(p.name for p in out2.glob("*")))
