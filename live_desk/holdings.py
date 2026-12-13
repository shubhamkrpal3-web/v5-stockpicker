"""What the live desk watches, read from last night's ledgers in the repository (nothing here is written)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd

SWING_SLOTS = 5                           # paper_trade_manager.MAX_OPEN_POSITIONS (5 from 14 Dec 2026; a test checks)
SIGNAL_MAX_AGE = 3                        # paper_trade_manager.MAX_SIGNAL_AGE_SESSIONS


@dataclass
class Position:
    account: str                          # "swing" or "monthly"
    symbol: str
    qty: float
    cost: float                           # rupees paid, costs included
    stop: float | None = None             # swing only: the stop in force today


def _num(x, default=None):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return default
    return v if v == v else default


def load_swing(repo: Path) -> tuple[list[Position], int, float | None]:
    """Open swing positions, the slots in use (stale and pending included), and the ledger's cash."""
    p = Path(repo) / "data/live_signals/positions.csv"
    out, slots = [], 0
    if p.exists():
        df = pd.read_csv(p, low_memory=False)
        kind = (df["kind"] if "kind" in df else pd.Series("", index=df.index)).fillna("").astype(str).replace("", "shares")
        origin = (df["origin"] if "origin" in df else pd.Series("", index=df.index)).fillna("").astype(str)
        active = df["status"].isin(["open", "stale", "pending"])
        # Book.slots_used: shares (open, stale, pending) and owed cash use a slot; fractions and dividends do not
        slots = int((active & ((kind == "shares") | ((kind == "cash") & ~origin.str.startswith("dividend:")))).sum())
        for r in df[(df["status"] == "open") & (kind == "shares")].itertuples(index=False):
            qty = _num(r.qty, 0.0)
            cost = _num(getattr(r, "cost_basis", None)) or qty * _num(r.entry_price, 0.0) + _num(getattr(r, "entry_cost_inr", None), 0.0)
            out.append(Position("swing", str(r.symbol), qty, cost, _num(r.current_stop)))
    eq = Path(repo) / "data/live_signals/equity_log.csv"
    cash = _num(pd.read_csv(eq)["CASH"].iloc[-1]) if eq.exists() else None
    return out, slots, cash


def load_monthly(repo: Path) -> tuple[list[Position], float | None, dict | None]:
    """Open monthly positions, the account's cash, and its saved state (for the rebalance list)."""
    base = Path(repo) / "data/live_signals/monthly"
    out, cash, state = [], None, None
    if (base / "positions.csv").exists():
        df = pd.read_csv(base / "positions.csv")
        for r in df[df["STATE"] == "open"].itertuples(index=False):
            out.append(Position("monthly", str(r.SYMBOL), _num(r.QTY, 0.0), _num(r.COST_BASIS, 0.0)))
    if (base / "state.json").exists():
        state = json.loads((base / "state.json").read_text(encoding="utf-8"))
        cash = _num(state.get("cash"))
    return out, cash, state


def next_target(repo: Path, previous_session: date) -> list[str] | None:
    """The monthly target set on the month-end night, if that month-end is the previous session (rebalance day)."""
    p = Path(repo) / "data/live_signals/monthly/next_target.csv"
    if not p.exists():
        return None
    df = pd.read_csv(p)
    if df.empty or set(df["MONTH_END"].astype(str)) != {previous_session.strftime("%Y%m%d")}:
        return None
    return df.sort_values("RANK")["SYMBOL"].astype(str).tolist() if "RANK" in df else df["SYMBOL"].astype(str).tolist()


def monday_entries(repo: Path, today: date, sessions_since_signal, held: set, slots_used: int) -> list[dict]:
    """The swing ledger's entries at today's open, by its own rules: Mondays only, a fresh single-date signal, highest
    confidence first, held names skipped, up to the free slots, qty = SIZE_INR / signal close (whole shares)."""
    p = Path(repo) / "data/live_signals/daily_live_portfolio.csv"
    if today.weekday() != 0 or not p.exists():
        return []
    sig = pd.read_csv(p)
    sig.columns = [c.strip().upper() for c in sig.columns]
    if sig.empty or "DATE" not in sig:
        return []
    dates = {str(x)[:8] for x in sig["DATE"].dropna()}
    if len(dates) != 1:
        return []
    signal_day = pd.Timestamp(dates.pop()).date()
    if not signal_day < today or sessions_since_signal(signal_day, today) > SIGNAL_MAX_AGE:
        return []
    if "CONFIDENCE" in sig:
        sig = sig.sort_values("CONFIDENCE", ascending=False)
    out, free = [], SWING_SLOTS - slots_used
    for r in sig.itertuples(index=False):
        if free <= 0:
            break
        sym = str(r.SYMBOL).upper()
        close, size = _num(getattr(r, "CLOSE", None)), _num(getattr(r, "SIZE_INR", None))
        if sym in held or not close or not size:
            continue
        out.append({"symbol": sym, "qty": int(size / close), "signal_close": close,
                    "stop": _num(getattr(r, "STOP_PRICE", None)), "signal_date": signal_day.isoformat()})
        free -= 1
    return out
