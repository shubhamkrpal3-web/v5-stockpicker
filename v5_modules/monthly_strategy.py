"""
monthly_strategy.py
===================
Stock selection for the monthly V5 portfolio: V5's own score and quality gate, held for a month, no stops.
Pure functions shared by the paper account (monthly_paper.py) and research backtests, so both pick stocks with
identical rules.

Rules (pre-registered test of 2026-11-28; evidence in research/2026-11-strategy-tests/):
  Universe   at the month-end close t: NSE EQ stocks with raw close >= Rs 20, at least 240 valid closes in the
             last 252 sessions, the 500 largest by 63-session median traded value. ETFs are removed before the
             cut: they trade in the EQ series but are not companies.
  Gate       the live V5 quality gate (v5_signal_generator.apply_quality_gate: ROCE >= 12, D/E <= 1, operating
             cash flow > 0, promoter drop <= 2pp, market cap >= Rs 500 Cr, Screener page fetched) on the cached
             fundamentals. An empty fundamentals cache is a failure here, never a pass.
  Score      within the gated universe: 0.625 x mean percentile rank of 3-1 and 6-1 skip-month momentum
             + 0.375 x (1 - percentile rank of 90-session volatility), on split/bonus-adjusted closes.
  Selection  20 names: a holding is kept while it ranks within the top 40; free places go to the best-ranked
             names not held (ties broken by symbol).
  Trading    (monthly_paper.py) equal weight, rebalanced at the close of the first session after the month-end.

Backtest of these rules (0.35%/side, monthly, stocks only): 24.4% a year in 2018-21 and 12.9% in 2022-Nov 2026,
worst fall -33.9% (Nifty 500: 11.8% / 9.8% / -38.3%). It did not beat an equal-weight basket of the same 500
stocks in 2022-26 (14.6%), and at 1% costs per side its 2022-26 return was about 6%.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v5_signal_generator import apply_quality_gate  # noqa: E402

N_HOLD, BUFFER, TOP_UNIVERSE = 20, 40, 500
MIN_CLOSE, MIN_HISTORY, HISTORY_WINDOW = 20.0, 240, 252
LIQ_WINDOW, LIQ_MIN_PERIODS = 63, 40
W_MOMENTUM, W_LOWVOL = 0.625, 0.375
SKIP, MOM_SHORT, MOM_LONG = 21, 63, 126
VOL_WINDOW, VOL_MIN_PERIODS = 90, 60
MIN_UNIVERSE = 400           # fewer eligible stocks than this at a month-end means the price data is incomplete

ETF_FILE = Path(__file__).resolve().parent.parent / "data" / "reference" / "etf_symbols.csv"
# Symbols shaped like ETF names. A name match alone is not enough (GOLDIAM, SKYGOLD are companies): the symbol
# must also lack Screener company data. Known ETFs are listed in ETF_FILE.
ETF_NAME = re.compile(r"(BEES|ETF|IETF|CASE|ADD|BETA)$|^(GOLD|SILVER|LIQUID|NIFTY|BANKNIFTY|SETF|MON100|MAFANG|"
                      r"HNGSNG|ICICIB22|CPSE|HDFCSML|HDFCGOLD|HDFCSILVER|SBISILVER|MOM|MID150|NIF100)")


class TargetError(RuntimeError):
    """The month-end target cannot be computed; nothing may be traded on it."""


def known_etfs(path: Path = ETF_FILE) -> set:
    if not Path(path).exists():
        return set()
    df = pd.read_csv(path, comment="#")
    return set(df["SYMBOL"].astype(str).str.strip().str.upper())


def etf_symbols(symbols, fetched_ok: set, known: set | None = None) -> set:
    """ETFs among `symbols`: a known ETF, or an ETF-shaped name without Screener company data."""
    known = known_etfs() if known is None else known
    return {s for s in symbols if s in known or (ETF_NAME.search(s) and s not in fetched_ok)}


def indicators(C: pd.DataFrame, TV: pd.DataFrame) -> dict:
    """Signal inputs on split/bonus-adjusted closes C and traded value TV (sessions x symbols)."""
    ret = C.pct_change(fill_method=None)
    return {"m3_1": C.shift(SKIP) / C.shift(MOM_SHORT) - 1,
            "m6_1": C.shift(SKIP) / C.shift(MOM_LONG) - 1,
            "vol90": ret.rolling(VOL_WINDOW, min_periods=VOL_MIN_PERIODS).std() * np.sqrt(252),
            "liq": TV.rolling(LIQ_WINDOW, min_periods=LIQ_MIN_PERIODS).median(),
            "hist": C.notna().rolling(HISTORY_WINDOW, min_periods=1).sum()}


def universe(t, C: pd.DataFrame, RC: pd.DataFrame, ind: dict, etfs=(), top: int = TOP_UNIVERSE) -> pd.Index:
    """The `top` most traded eligible stocks at session t (ETFs removed before the cut)."""
    ok = (RC.loc[t] >= MIN_CLOSE) & (ind["hist"].loc[t] >= MIN_HISTORY) & C.loc[t].notna() & ind["liq"].loc[t].notna()
    ok &= ~C.columns.isin(list(etfs))
    return ind["liq"].loc[t][ok].nlargest(top).index


def v5_scores(t, ind: dict, elig) -> pd.Series:
    """V5 score at session t, percentile ranks taken within `elig`; names missing any input are dropped."""
    def pct(s):
        return s.rank(pct=True)
    s = (W_MOMENTUM * (pct(ind["m3_1"].loc[t, elig]) + pct(ind["m6_1"].loc[t, elig])) / 2
         + W_LOWVOL * (1 - pct(ind["vol90"].loc[t, elig])))
    return s.dropna()


def ranked(scores: pd.Series) -> pd.Series:
    """Scores best first, ties broken by symbol so the order is reproducible."""
    df = pd.DataFrame({"s": scores.values, "sym": scores.index})
    df = df.sort_values(["s", "sym"], ascending=[False, True], kind="mergesort")
    return pd.Series(df["s"].values, index=df["sym"].values)


def select(scores: pd.Series, held, n: int = N_HOLD, buffer: int = BUFFER) -> list:
    """Keep holdings ranked within `buffer`; fill the remaining places with the best-ranked names not held."""
    order = ranked(scores)
    rank = pd.Series(np.arange(1, len(order) + 1), index=order.index)
    keep = [s for s in held if s in rank.index and rank[s] <= buffer]
    fill = [s for s in order.index if s not in keep][:max(n - len(keep), 0)]
    return keep + fill


def gate(symbols, fdf: pd.DataFrame) -> tuple[set, dict]:
    """The live V5 quality gate. Fails closed: no fundamentals data is an error, not a pass."""
    if fdf is None or fdf.empty:
        raise TargetError("no fundamentals data: the quality gate cannot run")
    passed, stats = apply_quality_gate(pd.DataFrame({"SYMBOL": list(symbols)}), fdf)
    return set(passed["SYMBOL"]), stats


def compute_target(t, W: dict, fdf: pd.DataFrame, held=(), fetched_ok: set | None = None,
                   known: set | None = None) -> tuple[list, pd.DataFrame, dict]:
    """The target at month-end session t (a Timestamp in W's index) from load_wide output W.
    Returns (names in holding order, ranked detail table, counts). Raises TargetError if it cannot be computed."""
    C = W["CLOSE"]
    if t not in C.index:
        raise TargetError(f"no price data for the month-end session {t.date()}")
    RC = W["RAW"]["CLOSE"].reindex_like(C)
    TV = W["TRADED_VALUE"].reindex_like(C)
    if fetched_ok is None:
        fetched_ok = (set(fdf.loc[fdf["_fetched_ok"].fillna(False).astype(bool), "SYMBOL"])
                      if fdf is not None and len(fdf) and "_fetched_ok" in fdf.columns else set())
    etfs = etf_symbols(C.columns, fetched_ok, known)
    ind = indicators(C, TV)
    elig = universe(t, C, RC, ind, etfs)
    if len(elig) < MIN_UNIVERSE:
        raise TargetError(f"only {len(elig)} eligible stocks at {t.date()} (at least {MIN_UNIVERSE} expected): "
                          "price data looks incomplete")
    passed, gstats = gate(elig, fdf)
    elig_g = pd.Index([s for s in elig if s in passed])
    sc = v5_scores(t, ind, elig_g)
    if len(sc) < N_HOLD:
        raise TargetError(f"only {len(sc)} stocks passed the gate with complete inputs at {t.date()}")
    names = select(sc, list(held))
    order = ranked(sc)
    rank = pd.Series(np.arange(1, len(order) + 1), index=order.index)
    detail = pd.DataFrame({"SYMBOL": names, "RANK": [int(rank[s]) for s in names],
                           "SCORE": [round(float(sc[s]), 6) for s in names],
                           "KEPT": [s in set(held) for s in names]})
    removed = len(etfs & set(universe(t, C, RC, ind, (), TOP_UNIVERSE)))   # ETFs that would have made the top 500
    counts = {"universe": int(len(elig)), "etfs_removed": int(removed),
              "no_fundamentals": int(sum(1 for s in elig if s not in fetched_ok)),
              "gate_pass": int(len(elig_g)), "scored": int(len(sc)), "kept": int(detail["KEPT"].sum()),
              "gate_rejections": gstats.get("rejection_breakdown", {}), "universe_list": list(elig)}
    return names, detail, counts
