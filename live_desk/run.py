"""Run the live desk.

    python -m live_desk.run                       the service (systemd on the server; see docs/LIVE_DESK.md)
    python -m live_desk.run --check               settings (no secrets), holdings loaded, today's calendar
    python -m live_desk.run --whoami              Telegram user ids that messaged the bot (for LIVE_DESK_OWNER_ID)
    python -m live_desk.run --demo                a simulated trading day on the repository's holdings, printed
                                                  here: no Zerodha, no Telegram, no network
Settings: environment variables, or --env-file (default ~/.v5_live_desk.env); see deploy/live_desk.env.example.
"""
from __future__ import annotations

import argparse
import os
import random
import sys
import time
import traceback
from datetime import date, datetime, timedelta
from pathlib import Path

from . import config
from .desk import IST, Desk
from .kite import ReadOnlyKite
from .telegram_io import TelegramIO


def nse_calendar():
    sys.path.insert(0, str(config.ROOT))
    from research_system.data import calendar
    return calendar


def main():
    ap = argparse.ArgumentParser(description="V5 live desk")
    ap.add_argument("--env-file", default=str(Path.home() / ".v5_live_desk.env"))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--whoami", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--tick-seconds", type=float, default=10.0)
    args = ap.parse_args()
    if args.demo:
        return demo()
    if args.whoami:
        token = os.environ.get("TELEGRAM_BOT_TOKEN") or config.read_env_file(args.env_file).get("TELEGRAM_BOT_TOKEN")
        if not token:
            raise SystemExit("set TELEGRAM_BOT_TOKEN (environment or --env-file) first")
        rows = TelegramIO(token, "", "").senders()
        print("\n".join(f"user id {u}  {n}  ({t})" for u, n, t in rows) or
              "No messages yet: send any message to the bot in Telegram, then run this again.")
        return
    cfg = config.load(env_file=args.env_file)
    cal = nse_calendar()
    kite = ReadOnlyKite(cfg.kite_api_key, cfg.kite_api_secret)
    tg = TelegramIO(cfg.bot_token, cfg.chat_id, cfg.owner_id)
    desk = Desk(cfg, kite, tg, cal)
    if args.check:
        now = datetime.now(IST)
        desk.refresh_repo = None
        desk._refresh(now)
        print(cfg.describe())
        print(f"today {now:%a %d %b %Y}: trading day {cal.is_trading_day(now.date())}; calendar fetched "
              f"{cal.load().get('fetched_at')}")
        print(f"holdings: swing {sorted(p.symbol for p in desk.swing)}\n          monthly {sorted(p.symbol for p in desk.monthly)}")
        print(f"Monday entries today: {[e['symbol'] for e in desk.entries]}; rebalance target today: {desk.target}")
        print(f"Zerodha session saved for today: {bool(kite.access_token)}")
        return
    tg.skip_backlog()
    desk.log("started")
    last_crash_note = None
    while True:
        try:
            desk.tick()
        except Exception:                                        # keep running; report at most hourly
            desk.log("tick failed:\n" + traceback.format_exc())
            now = datetime.now(IST)
            if last_crash_note is None or now - last_crash_note > timedelta(hours=1):
                last_crash_note = now
                tg.send("⚠️ Live desk error (it keeps running); details in the server log.")
        time.sleep(args.tick_seconds)


# ---------------------------------------------------------------------------------------------- demo
class _DemoKite:
    access_token = "demo"

    def __init__(self, prev: dict, seed: int = 7):
        self.prev, self.rng, self.drift = prev, random.Random(seed), {s: 0.0 for s in prev}

    def login_url(self):
        return "https://kite.zerodha.com/connect/login?v=3&api_key=DEMO"

    def quotes(self, symbols):
        out = {}
        for s in symbols:
            prev = self.prev.get(s) or 100.0
            self.drift[s] = self.drift.get(s, self.rng.uniform(-0.02, 0.02)) + self.rng.gauss(0, 0.004)
            px = round(prev * (1 + self.drift[s]), 2)
            out[s] = {"last_price": px, "open": round(prev * (1 + self.rng.uniform(-0.03, 0.03)), 2), "high": px * 1.005,
                      "low": px * 0.995, "prev_close": prev, "upper_circuit": prev * 1.2, "lower_circuit": prev * 0.8}
        return out


class _PrintTG:
    def send(self, text):
        print("\n--- Telegram ---\n" + text, flush=True)
        return True

    def commands(self):
        return []


class _WeekdayCalendar:
    is_trading_day = staticmethod(lambda d: d.weekday() < 5)
    previous_trading_day = staticmethod(lambda d: d - timedelta(days=3 if d.weekday() == 0 else 1))
    trading_days_between = staticmethod(lambda a, b: sum(1 for i in range(1, (b - a).days + 1)
                                                         if (a + timedelta(days=i)).weekday() < 5))


def demo():
    import pandas as pd
    from .holdings import load_monthly, load_swing
    repo = config.ROOT
    swing, _, _ = load_swing(repo)
    monthly, _, _ = load_monthly(repo)
    prev = {}
    mp = repo / "data/live_signals/monthly/positions.csv"
    if mp.exists():
        prev.update(pd.read_csv(mp).set_index("SYMBOL")["LAST_PRICE"].to_dict())
    sp = repo / "data/live_signals/positions.csv"
    if sp.exists():
        s = pd.read_csv(sp, low_memory=False)
        prev.update(s[s["status"] == "open"].set_index("symbol")["last_mark"].dropna().to_dict())
    day = date.today()
    while day.weekday() >= 5:
        day += timedelta(days=1)
    clock = {"t": datetime(day.year, day.month, day.day, 8, 15, tzinfo=IST)}
    cfg = config.Config(kite_api_key="DEMO", kite_api_secret="DEMO", bot_token="DEMO", chat_id="0", owner_id="0",
                        state_dir=Path(os.environ.get("TEMP", "/tmp")) / "v5_live_desk_demo", poll_seconds=300)
    desk = Desk(cfg, _DemoKite(prev), _PrintTG(), _WeekdayCalendar(), clock=lambda: clock["t"], refresh=None,
                log=lambda m: print(f"[demo {clock['t']:%H:%M}] {m}"))
    print(f"Simulated trading day {day:%a %d %b %Y}: random prices around the last recorded closes; nothing is sent.")
    while clock["t"].strftime("%H:%M") <= "15:40":
        desk.tick()
        clock["t"] += timedelta(minutes=1)


if __name__ == "__main__":
    main()
