"""
telegram_broadcaster.py
=======================
Telegram broadcaster for V5 signals.

Reads daily_live_portfolio.csv, positions.csv, and regime state, then sends
formatted messages to a Telegram channel. Designed to be called from
GitHub Actions on the cron schedule defined in .github/workflows/.

Four message types:
  1. WEEKLY_SIGNAL  : Mondays pre-market — new entries with conviction + stops
  2. DAILY_EXIT     : trading day evenings — only if exits fired
  3. WEEKLY_SUMMARY : Saturdays — PnL, drawdown, regime
  4. TEST           : sanity check that secrets + bot are wired up

Usage:
    python telegram_broadcaster.py --type weekly_signal
    python telegram_broadcaster.py --type daily_exit
    python telegram_broadcaster.py --type weekly_summary
    python telegram_broadcaster.py --type test

Reads credentials from env vars TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID,
or from a creds file specified by --creds /path/to/telegram_creds.txt
(format: BOT_TOKEN=xxx CHAT_ID=yyy on separate lines).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Optional

import pandas as pd
import requests


def _load_creds(creds_path: Optional[str] = None) -> tuple[str, str]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("TELEGRAM_CHAT_ID")
    if creds_path:
        with open(creds_path) as f:
            for line in f:
                if "=" in line:
                    k, v = line.strip().split("=", 1)
                    if k == "BOT_TOKEN":
                        token = v
                    elif k == "CHAT_ID":
                        chat = v
    if not token or not chat:
        raise RuntimeError(
            "Telegram credentials missing. Set TELEGRAM_BOT_TOKEN and "
            "TELEGRAM_CHAT_ID env vars or use --creds."
        )
    return token, chat


def send(text: str, creds_path: Optional[str] = None, parse_mode: str = "Markdown",
         retries: int = 3, timeout: float = 20, token: Optional[str] = None, chat_id: Optional[str] = None) -> dict:
    """Send a message to Telegram. Returns the API response.

    A transport failure (timeout, connection error) or a gateway/rate-limit status (5xx, 429) is retried with a
    short back-off. After the last attempt the failure is RETURNED as {"ok": False, ...} rather than raised, so an
    api.telegram.org outage never fails the run that produced the message: callers log the response, and the
    exit-report marker keeps the unsent report pending for the next run (2026-11-13: a Telegram read timeout
    failed the daily refresh before its data commit). Missing credentials still raise: that is a setup error.
    token and chat_id, when both are given, replace the environment's (the live desk writes to a private chat)."""
    token, chat = (token, chat_id) if token and chat_id else _load_creds(creds_path)
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat, "text": text, "parse_mode": parse_mode, "disable_web_page_preview": True}
    last: dict = {"ok": False, "error": "not attempted"}
    for attempt in range(1, retries + 1):
        try:
            r = requests.post(url, json=payload, timeout=timeout)
            try:
                resp = r.json()
            except ValueError:
                resp = {"ok": False, "error_code": r.status_code, "description": r.text[:200]}
            if (not resp.get("ok") and r.status_code == 400 and payload.get("parse_mode")
                    and "parse entities" in str(resp.get("description", ""))):
                # The formatting was rejected (e.g. an unescaped '_'). Deliver the same words unformatted rather
                # than lose the message: from 26 Nov to 4 Dec 2026 every nightly status with an exit failed so.
                print(f"[WARN] Telegram rejected the formatting ({resp.get('description')}); resending as plain text",
                      file=sys.stderr)
                payload = {k: v for k, v in payload.items() if k != "parse_mode"}
                last = resp
                continue
            if resp.get("ok") or not (r.status_code == 429 or 500 <= r.status_code < 600):
                return resp                      # delivered, or a definite client-side error (no point retrying)
            last = resp
        except requests.RequestException as e:
            last = {"ok": False, "error": f"{type(e).__name__}: {e}"}
        if attempt < retries:
            time.sleep(5 * attempt)
    print(f"[WARN] Telegram send failed after {retries} attempts: {last}", file=sys.stderr)
    return last


def _fmt_inr(v: float) -> str:
    if abs(v) >= 10_000_000:
        return f"₹{v / 10_000_000:.2f} Cr"
    if abs(v) >= 100_000:
        return f"₹{v / 100_000:.2f} L"
    return f"₹{v:,.0f}"


def _conviction_band(score: float) -> str:
    if score >= 9.0:
        return "high (1.5R)"
    if score >= 7.0:
        return "baseline (1.0R)"
    if score >= 5.0:
        return "toehold (0.5R)"
    return "skip"


STALE_SIGNAL_DAYS = 4      # Friday close -> Monday is 3 days; a Friday holiday makes it 4


def _ytd_and_dd(equity_log_path: Optional[str], year: int) -> tuple[Optional[float], Optional[float]]:
    """(return since the year's first equity-log row, drawdown from the peak) or None where not computable."""
    if not equity_log_path or not Path(equity_log_path).exists():
        return None, None
    eq = pd.read_csv(equity_log_path)
    if eq.empty or "EQUITY" not in eq.columns or "DATE" not in eq.columns:
        return None, None
    eq = eq.assign(DATE=pd.to_datetime(eq["DATE"], errors="coerce"),
                   EQUITY=pd.to_numeric(eq["EQUITY"], errors="coerce")).dropna(subset=["DATE", "EQUITY"])
    eq = eq.sort_values("DATE")
    if eq.empty:
        return None, None
    yr = eq[eq["DATE"].dt.year == year]
    ytd = float(yr["EQUITY"].iloc[-1] / yr["EQUITY"].iloc[0] - 1) if len(yr) >= 2 else None
    dd = float(eq["EQUITY"].iloc[-1] / eq["EQUITY"].cummax().iloc[-1] - 1)
    return ytd, dd


def build_weekly_signal(
    portfolio_path: str,
    positions_path: Optional[str] = None,
    regime_state: str = "RISK_NEU",
    regime_triggers: dict = None,
    regime_json_path: Optional[str] = None,
    ytd_pct: Optional[float] = None,
    dd_from_peak_pct: Optional[float] = None,
    portfolio_target: float = 1.0,
    equity_log_path: Optional[str] = None,
    now: Optional[pd.Timestamp] = None,
    max_positions: Optional[int] = None,
) -> str:
    """Build the Monday-morning new-entries/holds/exits broadcast. YTD and drawdown come from the equity log
    unless given; the signal's own close date is shown, with a warning when it is stale. New entries are the ones
    the paper ledger will open: highest confidence first, held names skipped, up to its free slots (max_positions,
    default paper_trade_manager.MAX_OPEN_POSITIONS), each with its rupee risk and Zerodha delivery costs."""
    df = pd.read_csv(portfolio_path)
    df.columns = [c.upper() for c in df.columns]
    now = now if now is not None else pd.Timestamp.now()
    today = now.strftime("%a %d %b %Y")
    if ytd_pct is None or dd_from_peak_pct is None:
        ytd, dd = _ytd_and_dd(equity_log_path, now.year)
        ytd_pct = ytd if ytd_pct is None else ytd_pct
        dd_from_peak_pct = dd if dd_from_peak_pct is None else dd_from_peak_pct
    sig_line = ""
    if "DATE" in df.columns and len(df):
        sd = pd.to_datetime(df["DATE"].astype(str).str.strip().str[:8], format="%Y%m%d", errors="coerce").dropna()
        if len(sd):
            sd = sd.max()
            age = (now.normalize() - sd.normalize()).days
            sig_line = f"_Signal from the {sd:%d %b %Y} close_"
            if age > STALE_SIGNAL_DAYS:
                sig_line += (f"  ⚠️ *{age} days old*: no newer signal was produced (nightly refresh failed?). "
                             "The paper ledger does not enter a signal more than 3 sessions old.")

    if regime_json_path and Path(regime_json_path).exists():
        with open(regime_json_path) as f:
            rj = json.load(f)
        regime_state = rj.get("state", regime_state)
        regime_triggers = rj.get("triggers", regime_triggers)
        portfolio_target = {"RISK_ON": 1.0, "RISK_NEU": 0.7, "RISK_OFF": 0.4}.get(
            regime_state, 1.0
        )

    rt = regime_triggers or {"Trend": "?", "Breadth": "?", "VIX": "?"}
    trig = "  ".join(f"{k}{v}" for k, v in rt.items())

    pct = lambda v: "n/a" if v is None else f"{v * 100:+.2f}%"
    lines = []
    lines.append(f"*V5 SIGNAL — {today}*")
    if sig_line:
        lines.append(sig_line)
    lines.append(f"_Regime:_ `{regime_state}`  ({trig})")
    lines.append(f"_Gross target:_ {portfolio_target * 100:.0f}%")
    lines.append(f"_Portfolio YTD:_ {pct(ytd_pct)}   _DD from peak:_ {pct(dd_from_peak_pct)}")
    lines.append("")

    new_entries = df[df.get("ACTION", "ENTER") == "ENTER"] if "ACTION" in df.columns else df
    if len(new_entries):
        lines += _entry_lines(new_entries, positions_path, max_positions)
        lines.append("")

    if positions_path and Path(positions_path).exists():
        pos = pd.read_csv(positions_path)
        if len(pos):
            import ledger_view                      # every active ledger state, labelled
            held = ledger_view.classify(pos)
            if len(held):
                lines.append(f"*HOLD ({len(held)} active):*")
                lines += [f"• {line}" for line in ledger_view.holdings_line(held)]
                lines.append("")

    lines.append("_Disclaimer: Educational signal. Not investment advice. Execute at your discretion._")
    return "\n".join(lines)


def _entry_lines(picks: pd.DataFrame, positions_path: Optional[str], max_positions: Optional[int]) -> list[str]:
    """The entries the swing ledger opens at the open, by its own rules, with risk and costs per trade."""
    import ledger_view
    import zerodha_charges as zc
    if max_positions is None:
        from paper_trade_manager import MAX_OPEN_POSITIONS
        max_positions = MAX_OPEN_POSITIONS
    pos = pd.read_csv(positions_path, low_memory=False) if positions_path and Path(positions_path).exists() else None
    slots, held = ledger_view.slots_in_use(pos)
    free = max(max_positions - slots, 0)
    if "CONFIDENCE" in picks.columns:
        picks = picks.sort_values("CONFIDENCE", ascending=False)
    fresh = [r for r in picks.itertuples() if str(getattr(r, "SYMBOL", "")).upper() not in held]
    buys, rest = fresh[:free], fresh[free:]
    lines = [f"*NEW ENTRIES ({len(buys)})*: at most {max_positions} positions, highest confidence first; "
             f"{slots} held, {free} free"]
    for i, r in enumerate(buys, 1):
        close = float(getattr(r, "CLOSE", 0) or 0)
        stop = float(getattr(r, "STOP_PRICE", close * 0.97) or close * 0.97)
        qty = int(float(getattr(r, "SIZE_INR", 0) or 0) / close) if close else 0
        risk = qty * (close - stop)
        costs = zc.round_trip(qty, close, stop, "CNC") + zc.slippage_inr(qty * close) + zc.slippage_inr(qty * stop)
        lines.append(f"{i}. `{r.SYMBOL}`  Conf {float(getattr(r, 'CONFIDENCE', 0) or 0):.1f}  Buy {qty} at the open "
                     f"(signal close ₹{close:,.1f}, {_fmt_inr(qty * close)})")
        lines.append(f"    Stop ₹{stop:,.1f} ({(stop / close - 1) * 100 if close else 0:.1f}%): if hit, lose ₹{risk:,.0f} "
                     f"+ ₹{costs:,.0f} charges and slippage")
    if buys:
        lines.append("_Exit: the stop trails 4×ATR below the highest close and is never lowered. Charges: Zerodha "
                     "delivery (STT 0.1% each side, stamp, exchange, GST, DP ₹15.93 on the sale)._")
    elif slots >= max_positions:
        lines.append(f"None this week: all {max_positions} slots are in use.")
    if rest:
        lines.append("_Next in line if a slot frees up: " + ", ".join(f"`{r.SYMBOL}`" for r in rest[:3]) + "_")
    return lines


def build_daily_exit(positions_path: str, realized_path: Optional[str] = None,
                     equity_log_path: Optional[str] = None, marker_file: Optional[str] = None) -> Optional[str]:
    """What the V5 Daily Exit Check sends: a 'report not sent' notice (counts only) when the latest
    ledger run has no exit report recorded, else None. Exit details are sent only by the nightly status
    (daily_status_broadcaster.py), whose workflow commits the marker; this job runs on a separate runner
    that cannot persist one, so it never sends exit details and the same exits are never sent twice.
    (The original version looked for statuses the ledger never writes, so it never fired.)"""
    import exit_report
    base = Path(positions_path).parent
    marker_file = marker_file or exit_report.marker_path(positions_path)
    if not Path(marker_file).exists():
        # the nightly status creates the marker on its first run (sent or not); until then there is
        # no record to check against, so stay quiet rather than raise a false alarm
        return None
    rep = exit_report.collect_paths(realized_path or base / "realized_trades.csv", positions_path,
                                    equity_log_path or base / "equity_log.csv", marker_file)
    return exit_report.missing_report_notice(rep)


def build_weekly_summary(
    equity_log_path: str,
    bench_log_path: Optional[str] = None,
    regime_state: str = "RISK_NEU",
    regime_json_path: Optional[str] = None,
) -> str:
    """Saturday morning summary."""
    if regime_json_path and Path(regime_json_path).exists():
        with open(regime_json_path) as f:
            rj = json.load(f)
        regime_state = rj.get("state", regime_state)

    eq = pd.read_csv(equity_log_path)
    eq["DATE"] = pd.to_datetime(eq["DATE"])
    eq = eq.sort_values("DATE")
    today = pd.Timestamp.now().strftime("%a %d %b %Y")
    week_eq = eq.tail(5)
    week_ret = (week_eq["EQUITY"].iloc[-1] / week_eq["EQUITY"].iloc[0] - 1) if len(week_eq) >= 2 else 0
    ytd_eq = eq[eq["DATE"].dt.year == pd.Timestamp.now().year]
    ytd_ret = (ytd_eq["EQUITY"].iloc[-1] / ytd_eq["EQUITY"].iloc[0] - 1) if len(ytd_eq) >= 2 else 0
    peak = eq["EQUITY"].cummax().iloc[-1]
    dd = eq["EQUITY"].iloc[-1] / peak - 1
    lines = [
        f"*V5 WEEKLY SUMMARY — {today}*",
        "",
        f"Portfolio: {week_ret * 100:+.2f}% this wk   YTD {ytd_ret * 100:+.2f}%   DD {dd * 100:+.2f}%",
        f"Regime: {regime_state}",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--type",
        required=True,
        choices=["weekly_signal", "daily_exit", "weekly_summary", "test"],
    )
    ap.add_argument("--portfolio", default="./data/live_signals/daily_live_portfolio.csv")
    ap.add_argument("--positions", default="./data/live_signals/positions.csv")
    ap.add_argument("--equity-log", default="./data/live_signals/equity_log.csv")
    ap.add_argument("--realized", default=None,
                    help="realized_trades.csv (default: next to --positions)")
    ap.add_argument("--exit-marker", default=None,
                    help="last_exit_report.txt (default: next to --positions)")
    ap.add_argument(
        "--regime-json",
        default="./data/live_signals/daily_regime.json",
        help="Path to daily_regime.json (preferred). If provided and exists, overrides --regime.",
    )
    ap.add_argument("--regime", default="RISK_NEU")
    ap.add_argument("--ytd", type=float, default=None, help="default: from --equity-log")
    ap.add_argument("--dd", type=float, default=None, help="default: from --equity-log")
    ap.add_argument(
        "--creds",
        default=None,
        help="Path to telegram_creds.txt (BOT_TOKEN=xxx CHAT_ID=yyy)",
    )
    ap.add_argument("--max-positions", type=int, default=None,
                    help="swing ledger capacity (default paper_trade_manager.MAX_OPEN_POSITIONS)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.type == "test":
        msg = (
            f"*V5 system test* — {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M UTC')}\n"
            "If you see this, the GitHub Actions → Telegram pipeline works.\n"
            "_Sent from your V5 automation._"
        )
    elif args.type == "weekly_signal":
        msg = build_weekly_signal(
            portfolio_path=args.portfolio,
            positions_path=args.positions,
            regime_state=args.regime,
            regime_json_path=args.regime_json,
            ytd_pct=args.ytd,
            dd_from_peak_pct=args.dd,
            equity_log_path=args.equity_log,
            max_positions=args.max_positions,
        )
    elif args.type == "daily_exit":
        # V5 Daily Exit Check: never sends exit details and never writes the marker (see build_daily_exit)
        msg = build_daily_exit(args.positions, args.realized, args.equity_log, args.exit_marker)
        if not msg:
            print("Nothing to send: the latest ledger run is already reported, or the nightly status has not "
                  "created its report marker yet, or there is no ledger.")
            return
    elif args.type == "weekly_summary":
        msg = build_weekly_summary(
            equity_log_path=args.equity_log,
            regime_state=args.regime,
            regime_json_path=args.regime_json,
        )
    else:
        raise ValueError(args.type)

    if args.dry_run:
        print(msg)
        return
    resp = send(msg, creds_path=args.creds)
    if resp.get("ok"):
        print("Sent OK.")
    else:
        print("FAILED:", resp)
        sys.exit(2)


if __name__ == "__main__":
    main()
