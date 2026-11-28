"""Amendment 1: the final ETF list (scratch). ETF = never has a market cap in the 2023-2026 master history and has no
Screener annual data, or an older ETF-named symbol with no Screener annual data. Prints both lists for review."""
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
S29 = HERE.parent / "step29"
h = pd.read_csv(S29 / "data" / "master_history.csv.gz", usecols=["SYMBOL", "MARKET_CAP"], low_memory=False)
cov = h.groupby("SYMBOL")["MARKET_CAP"].agg(lambda s: s.notna().mean())
pages = pd.read_parquet(HERE / "fundamentals_pages.parquet")
has_data = set(pages.loc[pages["ANNUAL_COLUMNS"] > 0, "SYMBOL"])
uni = sorted(set((HERE / "universe_symbols.txt").read_text().split()) | set((HERE / "extra_symbols.txt").read_text().split()))
pat = re.compile(r"(BEES|ETF|IETF|CASE|ADD|BETA|AXIS)$|^(GOLD|SILVER|LIQUID|NIFTY|BANKNIFTY|SETF|MON100|MAFANG|HNGSNG|ICICIB22|CPSE|HDFCSML|HDFCGOLD|HDFCSILVER|SBISILVER|ICICINIFTY|MOM|MID150|NIF100)")
etf = sorted(s for s in uni if s not in has_data and ((s in cov.index and cov[s] == 0) or (s not in cov.index and pat.search(s))))
no_mcap_but_company = sorted(s for s in uni if s in cov.index and cov[s] == 0 and s in has_data)
no_data_not_etf = sorted(s for s in uni if s not in has_data and s not in etf)
(HERE / "etf_symbols_final.txt").write_text("\n".join(etf) + "\n")
print(f"ETFs ({len(etf)}):", etf)
print(f"\nno market cap in 2023+ but a Screener company page, kept as stocks ({len(no_mcap_but_company)}):", no_mcap_but_company)
print(f"\nno Screener data, not ETFs (delisted/renamed companies, kept; they fail the quality gate) ({len(no_data_not_etf)}):",
      no_data_not_etf)
