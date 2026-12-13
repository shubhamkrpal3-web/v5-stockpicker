"""
monthly_paper.py
================
Paper account for the monthly V5 portfolio (rules in monthly_strategy.py), run each night after the data
refresh. It runs beside the V5 swing ledger (paper_trade_manager.py) and shares nothing with it except the price
data, the fundamentals cache and the accounting rules (portfolio_accounting.Book, here with no stops).

Each run processes every session after the last one it processed, in order:
  1. corporate actions, pending entitlements and missing prints (Book.apply_events / settle_pending /
     check_exits; holdings carry no stop, so nothing is stopped out)
  2. on the first session of a new month: the target is computed from the previous session's close (the
     month-end) and the account is rebalanced at this session's close - holdings that left the target are
     sold, kept holdings are trimmed or topped up to equal weight when they are more than 5% of the target
     value away from it, and new names are bought (whole shares; a name whose price is above the position size
     is skipped and the cash stays)
  3. the account is valued at the close and a row is added to the equity log

Fail-closed: a month-end whose target cannot be computed (missing prices or fundamentals, too few eligible
stocks) is not traded. The run says why, and the next sessions of that month retry with the same month-end data
(up to MAX_ATTEMPTS sessions); after that the month is skipped and the holdings are kept.

Files (out-dir, default data/live_signals/monthly):
  state.json      cash, holdings (Book holdings), the last processed session, the current target, a pending
                  retry; the only file read back
  positions.csv   current holdings by symbol (rewritten each run)
  equity_log.csv  one row per session (appended)
  trades.csv      every buy and sell with costs (appended)
  targets.csv     each month's 20 names with rank, score and whether they were kept (appended)
  events.csv      the Book's notes: corporate actions, stale holdings, partial sales (appended)
  status.json     a summary of the last run (rewritten)

Usage (the nightly workflow):
  python v5_modules/monthly_paper.py --master data/market_database/master_history.csv --telegram
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import security_master  # noqa: E402
from corporate_actions import load_events, share_count_events  # noqa: E402
from monthly_strategy import N_HOLD, TargetError, compute_target  # noqa: E402
from portfolio_accounting import OPEN, Book, Holding  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CAPITAL_INR = 200_000.0
INCEPTION = "20261130"          # flat (all cash) at this close; the first rebalance is the next session
REBALANCE_BAND = 0.05           # kept holdings are traded only when > 5% of the target value away from it
COST_RESERVE = 0.003            # share of the account left aside for buying costs when sizing positions
MAX_ATTEMPTS = 5                # sessions in which a failed month-end target is retried
RULES = "monthly-v5 (monthly_strategy.py, 2026-11-28)"


def _ymd(ts) -> str:
    return pd.Timestamp(ts).strftime("%Y%m%d")


def _iso(d: str) -> str:
    return f"{d[:4]}-{d[4:6]}-{d[6:]}"


def load_state(path: Path, capital: float, inception: str) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"rules": RULES, "capital": capital, "inception": inception, "last_session": inception, "cash": capital,
            "holdings": [], "seq": 0, "target": [], "pending": None}


def _holding(d: dict) -> Holding:
    return Holding(**d)


def _market(master: Path, since: str, ca_path: Path):
    from paper_trade_manager import _load_market       # the ledger's bar loader: EQ + supplementary series
    raw, _atr, _lows, tv, sessions = _load_market(master, since, ca_path, ())
    return raw, tv, sessions


def _wide(master: Path, history_dir: Path, ca_path: Path, last: str) -> dict:
    from backtest_regime import load_wide              # adjusted (signal) and raw matrices, as in the research
    start = (pd.Timestamp(last) - pd.Timedelta(days=420)).strftime("%Y-%m-%d")
    return load_wide(master, start, history_dir=history_dir if history_dir.exists() else None, events_path=ca_path)


def _fundamentals(path: Path) -> pd.DataFrame:
    from v5_signal_generator import load_fundamentals
    return load_fundamentals(path)


def value_at_close(book: Book, d: str, closes: dict) -> float:
    """Account value at d's close: Book's valuation with open holdings re-marked at d's close where printed."""
    comp = book.value(d)
    adj = sum(h.qty * (closes[h.symbol] - h.last_mark) for h in book.active()
              if h.kind == "shares" and h.state == OPEN and h.symbol in closes)
    return comp["equity"] + adj


def rebalance(book: Book, d: str, names: list, bar, buys: list, skipped: list) -> None:
    """Rebalance at d's close to equal weight across `names` (see the module docstring)."""
    syms = set(names) | {h.symbol for h in book.active()}
    closes = {s: b["close"] for s in syms if (b := bar(s, d)) is not None}
    lots: dict = {}
    for h in book.active():
        if h.kind == "shares" and h.state == OPEN:
            lots.setdefault(h.symbol, []).append(h)
    value = value_at_close(book, d, closes) * (1 - COST_RESERVE)
    # a target name that cannot be bought (no print, or one share costs more than a position) is skipped and its
    # share goes to the others, so the account stays fully invested as in the tested rule
    unbuyable = [s for s in names if s not in closes or (s not in lots and closes[s] > value / N_HOLD)]
    tgt = value / max(len(names) - len(unbuyable), 1)
    for s, hs in lots.items():                                   # 1. names that left the target
        if s in names:
            continue
        if s not in closes:
            skipped.append((s, f"left the target but has no valid print on {_iso(d)}; not sold yet"))
            continue
        for h in hs:
            book.reduce_position(h, d, int(h.qty), closes[s], "LEFT_TARGET")
        if any(h.state == OPEN for h in hs):
            skipped.append((s, "left the target but could not be sold"))
    for s in names:                                              # 2. trim kept names above the band
        if s in lots and s in closes:
            px, hs = closes[s], [h for h in lots[s] if h.state == OPEN]
            excess = sum(h.qty for h in hs) * px - tgt
            if excess > REBALANCE_BAND * tgt:
                q = int(excess // px)
                for h in sorted(hs, key=lambda x: x.entry_date, reverse=True):     # newest lot first
                    if q < 1:
                        break
                    n = min(q, int(h.qty))
                    book.reduce_position(h, d, n, px, "TRIM_TO_EQUAL_WEIGHT")
                    q -= n
    for s in names:                                              # 3. top up kept names, buy new names
        if s not in closes:
            skipped.append((s, f"no valid print on {_iso(d)}"))
            continue
        px = closes[s]
        if s in unbuyable:
            skipped.append((s, f"one share (Rs {px:,.2f}) costs more than a position (Rs {value / N_HOLD:,.0f})"))
            continue
        held = [h for h in lots.get(s, []) if h.state == OPEN]
        need = tgt - sum(h.qty for h in held) * px
        if held and need <= REBALANCE_BAND * tgt:
            continue
        q = int(need // px)
        if q < 1:
            continue
        h = book.open_position(s, d, q, px, None, regime="monthly", stop=0.0)
        if h is None:
            skipped.append((s, "not enough cash"))
            continue
        h.origin = "monthly:" + ("top-up" if held else "new")
        buys.append({"DATE": d, "SIDE": "BUY", "SYMBOL": s, "QTY": h.qty, "PRICE": px, "VALUE": h.qty * px,
                     "COST": h.cost_basis - h.qty * px, "REASON": "TOP_UP_TO_EQUAL_WEIGHT" if held else "NEW_IN_TARGET",
                     "PNL": None, "HID": h.hid})
    # 4. Whole shares leave cash idle: one Rs 6,290 share is only 60% of a Rs 10,500 position (PERSISTENT and HAL
    #    on 1 Dec 2026 left 8.5% of the account in cash). With what is left, round holdings to the nearest share,
    #    the largest rupee shortfall first, while the cash lasts.
    #    Only names bought in step 3: a kept holding inside the band stays untouched.
    def shortfall(s):
        return tgt - sum(h.qty for h in book.active() if h.symbol == s and h.kind == "shares" and h.state == OPEN) * closes[s]
    bought = {r["SYMBOL"] for r in buys if r["DATE"] == d}
    for s in sorted((s for s in names if s in bought), key=shortfall, reverse=True):
        px = closes[s]
        if shortfall(s) <= px / 2:
            continue
        h = book.open_position(s, d, 1, px, None, regime="monthly", stop=0.0)
        if h is None:
            continue                                             # not enough cash for this one; a cheaper one may fit
        h.origin = "monthly:round-up"
        buys.append({"DATE": d, "SIDE": "BUY", "SYMBOL": s, "QTY": h.qty, "PRICE": px, "VALUE": h.qty * px,
                     "COST": h.cost_basis - h.qty * px, "REASON": "ROUND_TO_NEAREST_SHARE", "PNL": None, "HID": h.hid})


def last_session_of_month(d: str, is_trading_day) -> bool:
    """True when no trading day follows session d (YYYYMMDD) in its month (NSE holiday calendar)."""
    day = pd.Timestamp(d).date()
    nxt = day + pd.Timedelta(days=1)
    while nxt.month == day.month:
        if is_trading_day(nxt):
            return False
        nxt += pd.Timedelta(days=1)
    return True


def _nse_trading_day():
    sys.path.insert(0, str(ROOT))
    from research_system.data.calendar import is_trading_day
    return is_trading_day


def run(args, market=None, wide=None, fundamentals=None, is_trading_day=None) -> dict:
    """One run. `market(since)`, `wide(last_session)`, `fundamentals()` and `is_trading_day(date)` may be injected
    (tests)."""
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    state = load_state(out / "state.json", args.capital, args.inception)
    ca_path = Path(args.corporate_actions)
    since = (pd.Timestamp(state["last_session"]) - pd.Timedelta(days=60)).strftime("%Y%m%d")
    raw, tv, sessions = market(since) if market is not None else _market(Path(args.master), since, ca_path)
    todo = [d for d in sessions if d > state["last_session"]]
    run_on = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    summary = {"run_on_utc": run_on, "rules": RULES, "processed": [], "rebalanced": None, "failure": None}
    if not todo:
        summary["note"] = f"no new session after {_iso(state['last_session'])}"
        _write_status(out, state, summary, None)
        return summary
    tv20 = tv.groupby(level=0).apply(lambda x: x.tail(20).mean()) if len(tv) else pd.Series(dtype=float)

    def bar(sym, d):
        try:
            o, h, l, c = raw.loc[(sym, d)]
        except KeyError:
            return None
        ok = o == o and c == c and o > 0 and c > 0
        return {"open": float(o), "high": float(h), "low": float(l), "close": float(c)} if ok else None

    def cost(n, side, sym, d):
        from realistic_cost_model import cost_of_trade
        adv = tv20.get(sym)
        return cost_of_trade(n, side, float(adv) if adv == adv and adv else None)["total_inr"]

    sec = security_master.load_events()
    ev = load_events(ca_path) if ca_path.exists() else pd.DataFrame(columns=["SYMBOL", "EX_DATE", "KIND", "FACTOR", "FACTOR_TYPE"])
    share_ev = share_count_events(ev) if len(ev) else ev
    other_ev = ev[ev["FACTOR_TYPE"] != "official_ratio"] if len(ev) else ev
    book = Book(state["cash"], bar, lambda s, d: None, cost, share_ev, other_ev, sec)   # no ATR: no stops
    book.holdings = [_holding(h) for h in state["holdings"]]
    book._seq = int(state.get("seq", 0))
    book.tag = "M"
    prev = {s: sessions[i - 1] for i, s in enumerate(sessions) if i > 0}
    pending = state.get("pending")
    trading_day = is_trading_day or _nse_trading_day()
    W, fdf = None, None

    def target_at(month_end: str):
        nonlocal W, fdf
        if W is None:
            W = wide(sessions[-1]) if wide is not None else _wide(Path(args.master), Path(args.history_dir), ca_path, sessions[-1])
            fdf = fundamentals() if fundamentals is not None else _fundamentals(Path(args.fundamentals))
        names, detail, counts = compute_target(pd.Timestamp(month_end), W, fdf, state.get("target", []))
        # the universe, so the nightly fundamentals refresh covers every stock the gate looks at
        (out / "universe_symbols.txt").write_text("\n".join(counts.pop("universe_list")) + "\n", encoding="utf-8")
        return names, detail, counts

    equity_rows, buy_rows, target_rows = [], [], []
    for d in todo:
        p = prev.get(d)
        if p is not None and d[:6] != p[:6]:
            pending = {"month_end": p, "first_session": d, "attempts": 0}
        book.apply_events(d)
        book.settle_pending(d)
        book.check_exits(d)
        if pending and d[:6] == pending["first_session"][:6]:
            try:
                frozen = state.get("frozen")
                if frozen and frozen["month_end"] == pending["month_end"]:
                    # set on the month-end night from the same closes (and shown by the live desk during the day)
                    names, detail, counts = frozen["names"], pd.DataFrame(frozen["detail"]), dict(frozen["counts"])
                else:
                    names, detail, counts = target_at(pending["month_end"])
                buys, skipped = [], []
                n_before = len(book.trades)
                rebalance(book, d, names, bar, buys, skipped)
                sells = [_trade_row(t) for t in book.trades[n_before:]]
                buy_rows += buys
                target_rows += detail.assign(MONTH_END=pending["month_end"], EXECUTED=d).to_dict("records")
                state["target"] = names
                summary["rebalanced"] = {"month_end": pending["month_end"], "executed": d, "counts": counts,
                                         "sold": sorted({r["SYMBOL"] for r in sells if r["REASON"] == "LEFT_TARGET"}),
                                         "bought": [r["SYMBOL"] for r in buys if r["REASON"] == "NEW_IN_TARGET"],
                                         "trimmed": sorted({r["SYMBOL"] for r in sells if r["REASON"] == "TRIM_TO_EQUAL_WEIGHT"}),
                                         "topped_up": [r["SYMBOL"] for r in buys if r["REASON"] == "TOP_UP_TO_EQUAL_WEIGHT"],
                                         "skipped": skipped}
                pending = None
                state["frozen"] = None
                (out / "next_target.csv").unlink(missing_ok=True)
            except TargetError as e:
                pending["attempts"] += 1
                last_try = pending["attempts"] >= MAX_ATTEMPTS
                summary["failure"] = {"session": d, "month_end": pending["month_end"], "reason": str(e),
                                      "attempt": pending["attempts"], "gave_up": last_try}
                book.log.append({"date": d, "hid": "", "symbol": "", "event": f"rebalance not done: {e}"})
                if last_try:
                    pending = None
        book.end_of_day(d)
        if last_session_of_month(d, trading_day) and not (state.get("frozen") or {}).get("month_end") == d:
            # Set next month's target tonight, from this month-end close: the live desk shows the trade list during
            # tomorrow's session and the rebalance at tomorrow's close uses exactly this list. If it cannot be
            # computed now, the rebalance session computes (and retries) it as before.
            try:
                names, detail, counts = target_at(d)
                state["frozen"] = {"month_end": d, "names": names, "detail": detail.to_dict("records"),
                                   "counts": counts, "set_on": run_on}
                detail.assign(MONTH_END=d, SET_ON=run_on).to_csv(out / "next_target.csv", index=False)
                summary["frozen"] = {"month_end": d, "names": names,
                                     "held": sorted({h.symbol for h in book.active() if h.kind == "shares"})}
            except TargetError as e:
                book.log.append({"date": d, "hid": "", "symbol": "", "event": f"month-end target not set yet: {e}"})
        comp = book.value(d)
        equity_rows.append({"DATE": d, "EQUITY": round(comp["equity"], 2), "CASH": round(comp["cash"], 2),
                            "INVESTED": round(comp["open_mtm"], 2), "N_OPEN": comp["n_open"],
                            "N_STALE": comp["n_stale"], "N_PENDING": comp["n_pending"],
                            "RETURN_PCT": round((comp["equity"] / state["capital"] - 1) * 100, 3),
                            "PROCESSED_ON": run_on})
        summary["processed"].append(d)
    # every sale the Book booked this run (rebalance sales, corporate-action cash, entitlement sales) + the buys
    trade_rows = sorted([_trade_row(t) for t in book.trades] + buy_rows, key=lambda r: (str(r["DATE"]), r["SIDE"] != "SELL"))
    state.update({"last_session": todo[-1], "cash": book.cash, "seq": book._seq, "pending": pending,
                  "holdings": [asdict(h) for h in book.holdings if h.state != "closed"]})
    for name, rows in (("equity_log.csv", equity_rows), ("trades.csv", [dict(r, PROCESSED_ON=run_on) for r in trade_rows]),
                       ("targets.csv", target_rows), ("events.csv", book.log)):
        _append(out / name, rows)
    _write_positions(out / "positions.csv", book, todo[-1])
    (out / "state.json").write_text(json.dumps(state, indent=1, default=str), encoding="utf-8")
    _write_status(out, state, summary, equity_rows[-1])
    return summary


def _trade_row(t: dict) -> dict:
    """A Book sale (or cash receipt) as a trades.csv row."""
    priced = t["exit"] == t["exit"]                       # NaN for cash dividends and cash considerations
    value = t["qty"] * t["exit"] if priced else t["proceeds"]
    return {"DATE": t["exit_date"], "SIDE": "SELL", "SYMBOL": t["symbol"], "QTY": t["qty"],
            "PRICE": t["exit"] if priced else None, "VALUE": value, "COST": value - t["proceeds"] if priced else 0.0,
            "REASON": t["reason"], "PNL": t["pnl"], "HID": t["hid"]}


def _append(path: Path, rows: list) -> None:
    if not rows:
        return
    df = pd.DataFrame(rows)
    if path.exists():
        df = pd.concat([pd.read_csv(path), df], ignore_index=True)
    df.to_csv(path, index=False)


def _write_positions(path: Path, book: Book, d: str) -> None:
    rows = {}
    for h in book.active():
        if h.kind != "shares":
            continue
        r = rows.setdefault(h.symbol, {"SYMBOL": h.symbol, "QTY": 0.0, "COST_BASIS": 0.0, "LAST_PRICE": h.last_mark,
                                       "LAST_PRICE_DATE": h.last_mark_date, "FIRST_BOUGHT": h.entry_date, "STATE": h.state})
        r["QTY"] += h.qty
        r["COST_BASIS"] += h.cost_basis
        r["FIRST_BOUGHT"] = min(r["FIRST_BOUGHT"], h.entry_date)
        if h.state != OPEN:
            r["STATE"] = h.state
    df = pd.DataFrame(list(rows.values()), columns=["SYMBOL", "QTY", "COST_BASIS", "LAST_PRICE", "LAST_PRICE_DATE",
                                                    "FIRST_BOUGHT", "STATE"])
    if len(df):
        df["VALUE"] = df["QTY"] * df["LAST_PRICE"]
        total = book.value(d)["equity"]
        df["WEIGHT_PCT"] = (df["VALUE"] / total * 100).round(2) if total else 0.0
        df["PNL"] = df["VALUE"] - df["COST_BASIS"]
        df = df.sort_values("VALUE", ascending=False)
    df.to_csv(path, index=False)


def _write_status(out: Path, state: dict, summary: dict, last_eq: dict | None) -> None:
    status = dict(summary)
    status.update({"last_session": state["last_session"], "inception": state["inception"],
                   "holdings": len({h["symbol"] for h in state["holdings"] if h.get("kind") == "shares"}),
                   "pending_retry": state.get("pending")})
    if state.get("frozen"):
        status["next_target"] = {"month_end": state["frozen"]["month_end"], "names": state["frozen"]["names"]}
    if last_eq is None and (out / "equity_log.csv").exists():
        log = pd.read_csv(out / "equity_log.csv")
        last_eq = log.iloc[-1].to_dict() if len(log) else None
    if last_eq:
        status.update({"equity": float(last_eq["EQUITY"]), "return_pct": float(last_eq["RETURN_PCT"]),
                       "equity_date": str(last_eq["DATE"])})
    (out / "status.json").write_text(json.dumps(status, indent=1, default=str), encoding="utf-8")


def _md(s: str) -> str:
    for ch in ("_", "*", "`", "["):
        s = s.replace(ch, "\\" + ch)
    return s


def message(summary: dict, out: Path) -> str | None:
    """The Telegram message for a run that rebalanced, failed to, or set next month's target; None otherwise."""
    parts = [m for m in (_rebalance_message(summary, out), _frozen_message(summary)) if m]
    return "\n\n".join(parts) if parts else None


def _frozen_message(summary: dict) -> str | None:
    f = summary.get("frozen")
    if not f:
        return None
    held, names = set(f["held"]), list(f["names"])
    return (f"*Monthly V5*: next month's 20 stocks are set from the {_iso(f['month_end'])} close. The account "
            "rebalances at the close of the next trading session; the live desk sends the share counts that afternoon.\n"
            f"In: {_md(', '.join(s for s in names if s not in held)) or 'none'}\n"
            f"Out: {_md(', '.join(sorted(held - set(names)))) or 'none'}\n"
            f"Kept: {len([s for s in names if s in held])}")


def _rebalance_message(summary: dict, out: Path) -> str | None:
    st = json.loads((out / "status.json").read_text(encoding="utf-8"))
    eq = f"Equity Rs {st['equity']:,.0f} ({st['return_pct']:+.2f}% since {_iso(st['inception'])})" if "equity" in st else ""
    if summary.get("rebalanced"):
        r = summary["rebalanced"]
        lines = [f"*Monthly V5 paper account* rebalanced at the {_iso(r['executed'])} close "
                 f"(picks from the {_iso(r['month_end'])} close).",
                 f"Bought: {_md(', '.join(r['bought'])) or 'none'}",
                 f"Sold: {_md(', '.join(r['sold'])) or 'none'}"]
        if r["skipped"]:
            lines.append("Not bought: " + _md("; ".join(f"{s} ({why})" for s, why in r["skipped"])))
        lines += [f"Holding {st['holdings']} stocks. {eq}",
                  f"Universe {r['counts']['universe']}, passed the quality gate {r['counts']['gate_pass']}."]
        return "\n".join(lines)
    if summary.get("failure"):
        f = summary["failure"]
        tail = ("Giving up for this month; holdings kept." if f["gave_up"]
                else f"Will retry next session ({f['attempt']} of {MAX_ATTEMPTS}).")
        return (f"⚠️ *Monthly V5 paper account*: no rebalance on {_iso(f['session'])} "
                f"(month-end {_iso(f['month_end'])}): {_md(f['reason'])}. {tail}")
    return None


def main():
    ap = argparse.ArgumentParser(description="Monthly V5 paper account (monthly_strategy.py rules)")
    ap.add_argument("--master", default=str(ROOT / "data/market_database/master_history.csv"))
    ap.add_argument("--history-dir", default=str(ROOT / "data/market_database/history"))
    ap.add_argument("--corporate-actions", default=str(ROOT / "data/market_database/corporate_actions.csv"))
    ap.add_argument("--fundamentals", default=str(ROOT / "data/fundamentals/screener.sqlite"))
    ap.add_argument("--out-dir", default=str(ROOT / "data/live_signals/monthly"))
    ap.add_argument("--capital", type=float, default=CAPITAL_INR)
    ap.add_argument("--inception", default=INCEPTION, help="YYYYMMDD close at which the account starts in cash")
    ap.add_argument("--telegram", action="store_true", help="send a Telegram message when it rebalances or fails to")
    args = ap.parse_args()
    summary = run(args)
    print(json.dumps(summary, indent=1, default=str))
    if args.telegram:
        text = message(summary, Path(args.out_dir))
        if text:
            from telegram_broadcaster import send
            resp = send(text)
            print("telegram:", "sent" if resp.get("ok") else resp)


if __name__ == "__main__":
    main()
