"""Which universe members are ETFs, and did the step29 momentum portfolios hold them? (scratch)

ETF test: a symbol that traded in 2023-2026 but never has a MARKET_CAP in the master history (NSE publishes market
cap for companies, not for ETF units), or an older symbol whose name is an ETF name. Printed for manual review."""
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
S29 = HERE.parent / "step29"
h = pd.read_csv(S29 / "data" / "master_history.csv.gz", usecols=["SYMBOL", "MARKET_CAP"], low_memory=False)
cov = h.groupby("SYMBOL")["MARKET_CAP"].agg(lambda s: s.notna().mean())
mem = pd.read_parquet(HERE / "cache" / "universe_members.parquet")
uni = sorted(mem["SYMBOL"].unique())
pat = re.compile(r"(BEES|ETF|IETF|CASE|ADD|BETA|AXIS)$|^(GOLD|SILVER|LIQUID|NIFTY|BANKNIFTY|SETF|MON100|MAFANG|HNGSNG|ICICIB22|CPSE|HDFCSML|HDFCGOLD|HDFCSILVER|SBISILVER|ICICINIFTY|MOM|MID150|NIF100)")
recent = [s for s in uni if s in cov.index]
etf_recent = [s for s in recent if cov[s] == 0]
old = [s for s in uni if s not in cov.index]
etf_old = [s for s in old if pat.search(s)]
print("traded 2023+ with no market cap ever:", len(etf_recent), etf_recent)
print("older symbols with an ETF-like name:", etf_old)
print("older symbols, other (first 60):", [s for s in old if s not in etf_old][:60])
etfs = sorted(set(etf_recent) | set(etf_old))
(HERE / "etf_symbols.txt").write_text("\n".join(etfs) + "\n")
mm = mem.assign(ETF=mem["SYMBOL"].isin(etfs))
print("ETF share of universe member-months by year:")
print(mm.assign(Y=pd.to_datetime(mm["REBAL"]).dt.year).groupby("Y")["ETF"].mean().round(3).to_string())

sys.argv = [sys.argv[0], "--no-gate"]
import techno_funda as tf  # noqa: E402

for k in ("RAMOM", "V5M"):
    _, lg, _ = tf.monthly(k)
    lg["ETF"] = lg["symbol"].isin(etfs)
    lg["Y"] = lg["rebalance"].str[:4]
    print(f"\n{k}: ETF position-months by year (count of 20):")
    print(lg.groupby("Y")["ETF"].sum().to_string())
    print("ETF names held:", lg.loc[lg["ETF"], "symbol"].value_counts().to_dict())
    print("2026 holdings:", lg.loc[lg["Y"] == "2026"].groupby("rebalance")["symbol"].apply(list).to_dict())
