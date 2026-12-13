"""
zerodha_charges.py
==================
Zerodha's published charges for NSE equity, per order, for the two products the desk uses:
CNC (delivery: the swing and monthly accounts) and MIS (intraday). Figures as published on zerodha.com/charges for
2025-26; check them there when Zerodha or the exchange revises a rate (update RATES below).

                        delivery (CNC)                  intraday (MIS)
  brokerage             0                               0.03% of the order, at most Rs 20 per executed order
  STT                   0.1% on buy and on sell         0.025% on sell
  exchange (NSE)        0.00297% of value               0.00297% of value
  SEBI fee              Rs 10 per crore                 Rs 10 per crore
  stamp duty            0.015% on buy                   0.003% on buy
  GST                   18% of brokerage + exchange + SEBI (+ DP charge)
  DP charge             Rs 13.5 + GST per scrip on a day it is sold from the demat account (delivery only)

These are charges only. Slippage (the price moving against the order, the bid-ask spread) is a separate estimate:
see slippage_inr().

Note: realistic_cost_model.py, which the paper ledgers use, charges brokerage on delivery, only 0.025% STT on a
delivery sale and no DP charge; against these figures its charges for a Rs 10,000 delivery round trip are
Rs 21.80 instead of Rs 38.15 (Rs 16, 0.16%, too low).
"""
from __future__ import annotations

RATES = {
    "CNC": {"brokerage_pct": 0.0, "brokerage_cap": 0.0, "stt_buy": 0.001, "stt_sell": 0.001, "stamp_buy": 0.00015,
            "dp_on_sell": 13.5},
    "MIS": {"brokerage_pct": 0.0003, "brokerage_cap": 20.0, "stt_buy": 0.0, "stt_sell": 0.00025, "stamp_buy": 0.00003,
            "dp_on_sell": 0.0},
}
EXCHANGE_PCT = 0.0000297
SEBI_PER_CRORE = 10.0
GST = 0.18


def charges(value: float, side: str, product: str = "CNC") -> dict:
    """Charges in rupees for one executed order of `value` rupees. side: 'buy' or 'sell'."""
    side, r = side.lower(), RATES[product.upper()]
    if side not in ("buy", "sell"):
        raise ValueError("side must be 'buy' or 'sell'")
    if value <= 0:
        return {"total": 0.0}
    brokerage = min(r["brokerage_pct"] * value, r["brokerage_cap"]) if r["brokerage_cap"] else r["brokerage_pct"] * value
    stt = (r["stt_buy"] if side == "buy" else r["stt_sell"]) * value
    exchange = EXCHANGE_PCT * value
    sebi = SEBI_PER_CRORE * value / 1e7
    stamp = r["stamp_buy"] * value if side == "buy" else 0.0
    dp = r["dp_on_sell"] if side == "sell" else 0.0
    gst = GST * (brokerage + exchange + sebi + dp)
    out = {"brokerage": brokerage, "stt": stt, "exchange": exchange, "sebi": sebi, "stamp": stamp, "dp": dp, "gst": gst}
    out["total"] = sum(out.values())
    return out


def round_trip(qty: float, entry: float, exit_: float, product: str = "CNC") -> float:
    """Charges for buying qty at entry and selling at exit_ (a long trade), in rupees."""
    return charges(qty * entry, "buy", product)["total"] + charges(qty * exit_, "sell", product)["total"]


def slippage_inr(value: float, bps: float = 5.0) -> float:
    """A slippage estimate for one order: `bps` basis points of its value (5 bps suits a liquid Nifty 200 stock and
    an order far smaller than the stock's daily turnover; use more for thin stocks or fast markets)."""
    return value * bps / 1e4
