"""Alert rules and message text. Pure functions: holdings and quotes in, Telegram (Markdown) text out.

Quotes are live_desk.kite.ReadOnlyKite.quotes() rows: last_price, open, high, low, prev_close, upper_circuit,
lower_circuit. `fired` sets remember what was already reported today, so each alert is sent once a day.
"""
from __future__ import annotations

import sys
from pathlib import Path

from .holdings import Position

V5 = Path(__file__).resolve().parent.parent / "v5_modules"


def md(s) -> str:
    """Escape Telegram (legacy) Markdown in free text such as symbols (M&M is safe; X_Y is not)."""
    s = str(s)
    for ch in ("\\", "_", "*", "`", "["):
        s = s.replace(ch, "\\" + ch)
    return s


def rs(v, d: int = 0) -> str:
    return "–" if v is None else f"Rs {v:,.{d}f}"


def change_pct(price, ref):
    return (price / ref - 1) * 100 if price and ref else None


def _by_symbol(positions) -> dict:
    out: dict = {}
    for p in positions:
        out.setdefault(p.symbol, []).append(p)
    return out


def _where(ps) -> str:
    return ", ".join(sorted({p.account for p in ps}))


def gap_report(positions, quotes: dict, threshold: float, day_label: str) -> str:
    rows, missing = [], []
    for sym, ps in sorted(_by_symbol(positions).items()):
        q = quotes.get(sym)
        px = (q or {}).get("open") or (q or {}).get("last_price")
        g = change_pct(px, (q or {}).get("prev_close"))
        if g is None:
            missing.append(sym)
            continue
        rows.append((abs(g) >= threshold, g, sym, px, q["prev_close"], _where(ps)))
    lines = [f"*Pre-open, {day_label}*"]
    flagged = sorted([r for r in rows if r[0]], key=lambda r: r[1])
    for _, g, sym, px, prev, where in flagged:
        lines.append(f"{'🔻' if g < 0 else '🔺'} {md(sym)} opens {rs(px, 2)}, {g:+.1f}% vs {rs(prev, 2)} ({where})")
    calm = [r for r in rows if not r[0]]
    if calm:
        lines.append(f"Within {threshold:g}%: " + ", ".join(f"{md(r[2])} {r[1]:+.1f}" for r in sorted(calm, key=lambda r: r[1])))
    if missing:
        lines.append("No pre-open price: " + md(", ".join(missing)))
    if len(lines) == 1:
        lines.append("Nothing held.")
    return "\n".join(lines)


def move_alerts(positions, quotes: dict, levels, fired: set) -> list[str]:
    """A holding past a level since yesterday's close (either way): one line per stock, at the furthest new level."""
    out = []
    for sym, ps in sorted(_by_symbol(positions).items()):
        q = quotes.get(sym) or {}
        ch = change_pct(q.get("last_price"), q.get("prev_close"))
        if ch is None:
            continue
        crossed = [lv for lv in sorted(levels) if abs(ch) >= lv and (sym, lv if ch > 0 else -lv) not in fired]
        if not crossed:
            continue
        for lv in crossed:
            fired.add((sym, lv if ch > 0 else -lv))
        out.append(f"{'🔻' if ch < 0 else '🔺'} {md(sym)} {ch:+.1f}% today at {rs(q['last_price'], 2)} "
                   f"(previous close {rs(q['prev_close'], 2)}; {_where(ps)})")
    return out


def stop_alerts(positions, quotes: dict, fired: set) -> list[str]:
    out = []
    for p in positions:
        q = quotes.get(p.symbol) or {}
        low = q.get("low") or q.get("last_price")
        if p.stop is None or not low or low > p.stop or (p.symbol, "stop") in fired:
            continue
        fired.add((p.symbol, "stop"))
        gapped = q.get("open") and q["open"] <= p.stop
        out.append(f"🛑 {md(p.symbol)} {'opened below' if gapped else 'touched'} its stop {rs(p.stop, 2)} "
                   f"(low {rs(low, 2)}, now {rs(q.get('last_price'), 2)}). The swing ledger books the exit tonight "
                   f"at {'the open' if gapped else 'the stop'}.")
    return out


def circuit_alerts(positions, quotes: dict, fired: set) -> list[str]:
    out = []
    for sym, ps in sorted(_by_symbol(positions).items()):
        q = quotes.get(sym) or {}
        px, up, lo = q.get("last_price"), q.get("upper_circuit"), q.get("lower_circuit")
        if px and up and px >= up and (sym, "upper") not in fired:
            fired.add((sym, "upper"))
            out.append(f"⛔ {md(sym)} is at its upper circuit {rs(up, 2)} ({_where(ps)})")
        if px and lo and px <= lo and (sym, "lower") not in fired:
            fired.add((sym, "lower"))
            out.append(f"⛔ {md(sym)} is at its lower circuit {rs(lo, 2)}: sellers may not find buyers ({_where(ps)})")
    return out


def pnl_report(accounts: dict, quotes: dict, title: str) -> str:
    """accounts: {name: (positions, cash)}. Equity is an estimate at live prices (yesterday's close if no quote)."""
    lines = [f"*{title}*"]
    for name, (positions, cash) in accounts.items():
        if not positions and cash is None:
            continue
        value = day = cost = 0.0
        moves = []
        for p in positions:
            q = quotes.get(p.symbol) or {}
            px = q.get("last_price") or q.get("prev_close")
            if px is None:
                continue
            value += p.qty * px
            cost += p.cost
            if q.get("prev_close"):
                day += p.qty * (px - q["prev_close"])
                moves.append((change_pct(px, q["prev_close"]), p.symbol))
        eq = value + (cash or 0.0)
        base = eq - day
        line = (f"{name.capitalize()}: equity about {rs(eq)}, today {'+' if day >= 0 else '-'}{rs(abs(day))} "
                f"({(day / base * 100) if base else 0:+.2f}%), open profit {'+' if value >= cost else '-'}{rs(abs(value - cost))} "
                f"on {len(positions)} holdings")
        lines.append(line)
        if moves:
            moves.sort()
            worst = ", ".join(f"{md(s)} {c:+.1f}%" for c, s in moves[:2])
            best = ", ".join(f"{md(s)} {c:+.1f}%" for c, s in reversed(moves[-2:]))
            lines.append(f"  best {best}; worst {worst}")
    return "\n".join(lines)


def entries_report(entries: list, quotes: dict) -> str | None:
    if not entries:
        return None
    lines = [f"*Swing ledger buys at today's open* (signal from the {entries[0]['signal_date']} close)"]
    for e in entries:
        q = quotes.get(e["symbol"]) or {}
        px = q.get("open") or q.get("last_price")
        lines.append(f"{md(e['symbol'])}: {e['qty']} shares, open about {rs(px, 2)}, stop {rs(e['stop'], 2)}")
    return "\n".join(lines)


def rebalance_trades(state: dict, names: list, prices: dict, day: str):
    """The monthly account's rebalance (monthly_paper.rebalance) at the given prices. Returns (sells, buys, skipped)."""
    sys.path.insert(0, str(V5))
    import monthly_paper as mp
    from portfolio_accounting import Book
    from realistic_cost_model import cost_of_trade

    def bar(sym, d):
        px = prices.get(sym)
        return {"open": px, "high": px, "low": px, "close": px} if px else None

    book = Book(float(state["cash"]), bar, lambda s, d: None,
                lambda n, side, s, d: cost_of_trade(n, side, None)["total_inr"])
    book.holdings = [mp._holding(h) for h in state["holdings"]]
    buys, skipped = [], []
    n0 = len(book.trades)
    mp.rebalance(book, day, list(names), bar, buys, skipped)
    return [mp._trade_row(t) for t in book.trades[n0:]], buys, skipped


def rebalance_report(state: dict, names: list, quotes: dict, day: str, month_end_label: str) -> str:
    prices = {s: q.get("last_price") for s, q in quotes.items() if q.get("last_price")}
    sells, buys, skipped = rebalance_trades(state, names, prices, day)
    label = {"LEFT_TARGET": "leaves the list", "TRIM_TO_EQUAL_WEIGHT": "trim to equal weight"}
    blabel = {"NEW_IN_TARGET": "new", "TOP_UP_TO_EQUAL_WEIGHT": "top up", "ROUND_TO_NEAREST_SHARE": "1 more share"}
    lines = [f"*Monthly rebalance today* (the 20 stocks set from the {month_end_label} close). The paper account trades "
             "at today's close; these share counts use prices now, so tonight's can differ slightly."]
    if sells:
        lines.append("Sell:")
        lines += [f"  {md(r['SYMBOL'])} {int(r['QTY'])} ({label.get(r['REASON'], r['REASON'])}), about {rs(r['VALUE'])}" for r in sells]
    if buys:
        merged: dict = {}
        for r in buys:
            m = merged.setdefault(r["SYMBOL"], {"qty": 0, "value": 0.0, "why": blabel.get(r["REASON"], r["REASON"])})
            m["qty"] += int(r["QTY"])
            m["value"] += r["VALUE"]
        lines.append("Buy:")
        lines += [f"  {md(s)} {m['qty']} ({m['why']}), about {rs(m['value'])}" for s, m in merged.items()]
    if skipped:
        lines.append("Not traded: " + "; ".join(f"{md(s)} ({md(why)})" for s, why in skipped))
    if not sells and not buys:
        lines.append("No trades: the holdings already match the list.")
    return "\n".join(lines)
