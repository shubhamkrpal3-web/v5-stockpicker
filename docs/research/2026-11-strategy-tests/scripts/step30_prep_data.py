"""Load the same price data as the step29 bake-off once and cache the wide matrices (scratch only).
Also writes the list of every symbol that was ever in the monthly top-500 liquid universe (2018-01 .. end),
which is the set whose fundamentals the techno-funda test needs."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(r"C:\Users\ektan\OneDrive\Documents\Claude\Projects\Automated Stock Picker Model")
HERE = Path(__file__).resolve().parent
S29 = HERE.parent / "step29"
sys.path.insert(0, str(REPO / "v5_modules"))
import backtest_regime as br  # noqa: E402

START = "2018-01-01"
W = br.load_wide(S29 / "data" / "master_history.csv.gz", START, history_dir=REPO / "data/market_database/history",
                 events_path=S29 / "data" / "corporate_actions.csv")
print("keys:", list(W.keys()), "RAW keys:", list(W["RAW"].keys()))
out = HERE / "cache"
out.mkdir(exist_ok=True)
C = W["CLOSE"]
for k in ("OPEN", "HIGH", "LOW", "CLOSE", "TRADED_VALUE"):
    W[k].reindex_like(C).to_parquet(out / f"{k}.parquet")
W["RAW"]["CLOSE"].reindex_like(C).to_parquet(out / "RAW_CLOSE.parquet")

days = C.index
RC = W["RAW"]["CLOSE"].reindex_like(C)
liq = W["TRADED_VALUE"].reindex_like(C).rolling(63, min_periods=40).median()
hist = C.notna().rolling(252, min_periods=1).sum()
ix = pd.read_parquet(S29 / "data" / "indices.parquet")
n5 = ix[ix["INDEX"] == "Nifty 500"].assign(DATE=lambda d: pd.to_datetime(d["DATE"].astype(str), format="%Y%m%d"))
n5 = n5.drop_duplicates("DATE").set_index("DATE")["CLOSE"].astype(float).sort_index().reindex(days).ffill()
n5.to_frame("NIFTY500").to_parquet(out / "NIFTY500.parquet")
end = min(days[-1], n5.dropna().index[-1])
d0 = days[days >= pd.Timestamp(START)]
rebal = [t for t in pd.Series(d0, index=d0).groupby([d0.year, d0.month]).max().tolist() if t < end]
members = {}
for t in rebal:
    ok = (RC.loc[t] >= 20) & (hist.loc[t] >= 240) & C.loc[t].notna() & liq.loc[t].notna()
    members[t] = list(liq.loc[t][ok].nlargest(500).index)
m = pd.DataFrame([(t, s) for t, ss in members.items() for s in ss], columns=["REBAL", "SYMBOL"])
m.to_parquet(out / "universe_members.parquet")
syms = sorted(m["SYMBOL"].unique())
(HERE / "universe_symbols.txt").write_text("\n".join(syms) + "\n")
print("days", len(days), days[0].date(), days[-1].date(), "end", end.date(), "rebalances", len(rebal),
      "distinct universe symbols", len(syms))
