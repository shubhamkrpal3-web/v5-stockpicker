"""The live desk's day, driven by tick() every few seconds (live_desk.run). Times are IST.

Trading day:
  refresh_time   pull the repository; load last night's swing and monthly holdings, Monday's entry list and, on a
                 rebalance day, the monthly target set on the month-end night
  login_time     if not logged in to Zerodha today: send the login link (again every 30 minutes until done)
  preopen_time   gap report for every holding (+ Monday's swing entries with indicative open prices)
  09:15-15:30    every poll_seconds: alerts for big moves, swing stops and circuit limits
  pnl_times      profit-and-loss snapshot of both accounts
  rebalance_time on a monthly rebalance day: the trade list at live prices
  close_time     close summary
Every tick, any day: the owner's Telegram commands, and the GitHub workflow starts that are due.
"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timedelta, timezone

from . import rules
from .dispatch import due, start_workflow
from .holdings import load_monthly, load_swing, monday_entries, next_target
from .kite import KiteError, TokenExpired, request_token_from

IST = timezone(timedelta(hours=5, minutes=30))
HELP = ("/pnl profit and loss now\n/holdings what is held\n/status desk status\n/login the Zerodha login link\n"
        "/token <redirect URL> finish today's login\n/help this list")


def git_pull(repo) -> str:
    try:
        r = subprocess.run(["git", "-C", str(repo), "pull", "--ff-only", "-q"], capture_output=True, text=True, timeout=120)
        return "ok" if r.returncode == 0 else (r.stderr.strip() or f"git exit {r.returncode}")
    except (OSError, subprocess.SubprocessError) as e:
        return f"{type(e).__name__}: {e}"


class Desk:
    def __init__(self, cfg, kite, tg, calendar, clock=None, refresh=git_pull, start=start_workflow, log=None):
        """calendar: an object with is_trading_day(date), previous_trading_day(date), trading_days_between(a, b)."""
        self.cfg, self.kite, self.tg, self.cal = cfg, kite, tg, calendar
        self.clock = clock or (lambda: datetime.now(IST))
        self.refresh_repo, self.start = refresh, start
        self.log = log or (lambda m: print(f"[desk {self.clock():%H:%M:%S}] {m}", flush=True))
        self.day = None
        self.dispatched: set = set()
        self.dispatch_attempts: dict = {}
        self.session_file = cfg.state_dir / "session.json"
        self._reset_day(None)
        self._load_session()

    # ------------------------------------------------------------------ day state
    def _reset_day(self, day):
        self.day, self.done, self.fired = day, set(), set()
        self.swing, self.monthly, self.cash, self.monthly_state = [], [], {}, None
        self.entries, self.target, self.quotes = [], None, {}
        self.next_poll, self.last_login_prompt, self.alerts_today, self.last_error = None, None, 0, ""

    def _load_session(self):
        try:
            s = json.loads(self.session_file.read_text())
        except (OSError, ValueError):
            return
        if s.get("date") == self.clock().date().isoformat() and s.get("access_token"):
            self.kite.access_token = s["access_token"]

    def _save_session(self):
        self.session_file.parent.mkdir(parents=True, exist_ok=True)
        self.session_file.write_text(json.dumps({"date": self.clock().date().isoformat(),
                                                 "access_token": self.kite.access_token}))
        try:
            os.chmod(self.session_file, 0o600)
        except OSError:
            pass

    # ------------------------------------------------------------------ the loop body
    def tick(self):
        now = self.clock()
        self._commands(now)
        self._dispatches(now)
        if not self.cal.is_trading_day(now.date()):
            return
        if self.day != now.date():
            if self.day is not None and self.kite.access_token:
                self.kite.access_token = None              # yesterday's session expires overnight
            self._reset_day(now.date())
            self._load_session()
        t = now.strftime("%H:%M")
        c = self.cfg
        if t >= c.refresh_time and "refresh" not in self.done:
            self._refresh(now)
        if c.login_time <= t < c.close_time:
            self._ensure_login(now)
        if not self.kite.access_token or "refresh" not in self.done:
            return
        if c.preopen_time <= t < "09:30" and "preopen" not in self.done:
            self._preopen(now)
        if "09:15" <= t <= "15:30" and (self.next_poll is None or now >= self.next_poll):
            self._poll(now)
        due_pnl = [p for p in c.pnl_times if p <= t <= "15:30" and ("pnl", p) not in self.done]
        if due_pnl:
            self.done.update(("pnl", p) for p in due_pnl)
            self._send_pnl(f"Profit and loss at {now:%H:%M}")
        if self.target and t >= c.rebalance_time and "rebalance" not in self.done:
            self._rebalance(now)
        if t >= c.close_time and "close" not in self.done:
            self.done.add("close")
            self._send_pnl(f"Close, {now:%a %d %b}: {self.alerts_today} alerts today")

    # ------------------------------------------------------------------ steps
    def _refresh(self, now):
        self.done.add("refresh")
        res = self.refresh_repo(self.cfg.repo_dir) if self.refresh_repo else "skipped"
        if res != "ok":
            self.log(f"repository refresh: {res} (using the files already there)")
        repo, today = self.cfg.repo_dir, now.date()
        self.swing, slots, self.cash["swing"] = load_swing(repo)
        self.monthly, self.cash["monthly"], self.monthly_state = load_monthly(repo)
        held = {p.symbol for p in self.swing}
        self.entries = monday_entries(repo, today, self.cal.trading_days_between, held, slots)
        self.target = next_target(repo, self.cal.previous_trading_day(today))
        self.log(f"loaded {len(self.swing)} swing, {len(self.monthly)} monthly holdings; "
                 f"{len(self.entries)} entries today; rebalance day: {bool(self.target)}")

    def _ensure_login(self, now):
        if self.kite.access_token:
            return
        if self.last_login_prompt and now - self.last_login_prompt < timedelta(minutes=30):
            return
        self.last_login_prompt = now
        self.tg.send(f"*Live desk*: log in to Zerodha for today's prices.\n1. Open {self.kite.login_url()}\n"
                     "2. Sign in on Zerodha's page as usual.\n3. The page then fails to load; that is expected. "
                     "Copy its full address and send it here as: /token <address>")

    def _fetch(self, symbols) -> dict:
        try:
            q = self.kite.quotes(symbols)
            self.last_error = ""
            return q
        except TokenExpired:
            self.log("Zerodha session expired")
            self.last_login_prompt = None
            return {}
        except KiteError as e:
            self.last_error = str(e)
            self.log(f"quote error: {e}")
            return {}

    def _symbols(self, extra=()):
        return {p.symbol for p in self.swing + self.monthly} | set(extra)

    def _preopen(self, now):
        q = self._fetch(self._symbols(e["symbol"] for e in self.entries))
        if not q:
            return                                          # retried at the next tick inside the window
        self.done.add("preopen")
        self.tg.send(rules.gap_report(self.swing + self.monthly, q, self.cfg.gap_alert_pct, f"{now:%a %d %b}"))
        msg = rules.entries_report(self.entries, q)
        if msg:
            self.tg.send(msg)

    def _poll(self, now):
        self.next_poll = now + timedelta(seconds=self.cfg.poll_seconds)
        q = self._fetch(self._symbols())
        if not q:
            return
        self.quotes = q
        everything = self.swing + self.monthly
        lines = (rules.move_alerts(everything, q, self.cfg.move_levels_pct, self.fired)
                 + rules.stop_alerts(self.swing, q, self.fired) + rules.circuit_alerts(everything, q, self.fired))
        if lines:
            self.alerts_today += len(lines)
            self.tg.send(f"*Live desk {now:%H:%M}*\n" + "\n".join(lines))

    def _send_pnl(self, title):
        q = self._fetch(self._symbols()) or self.quotes
        self.tg.send(rules.pnl_report({"swing": (self.swing, self.cash.get("swing")),
                                       "monthly": (self.monthly, self.cash.get("monthly"))}, q, title))

    def _rebalance(self, now):
        if not self.monthly_state:
            return
        q = self._fetch(self._symbols(self.target))
        if not q:
            return
        self.done.add("rebalance")
        prev = self.cal.previous_trading_day(now.date())
        self.tg.send(rules.rebalance_report(self.monthly_state, self.target, q, now.strftime("%Y%m%d"),
                                            f"{prev:%d %b %Y}"))

    # ------------------------------------------------------------------ commands and workflow starts
    def _commands(self, now):
        for cmd, arg in self.tg.commands():
            if cmd == "/token":
                rt = request_token_from(arg)
                if not rt:
                    self.tg.send("That has no request token. Send the full address the login page went to.")
                    continue
                try:
                    self.kite.create_session(rt)
                    self._save_session()
                    self.tg.send("Logged in to Zerodha for today. Prices are live.")
                except KiteError as e:
                    self.tg.send(f"Login failed: {rules.md(e)}. Send /login for a fresh link.")
            elif cmd == "/login":
                self.last_login_prompt = None
                self._ensure_login(now)
            elif cmd == "/pnl":
                if not self.kite.access_token:
                    self.tg.send("Not logged in to Zerodha today: send /login.")
                else:
                    if "refresh" not in self.done:
                        self._refresh(now)
                    self._send_pnl(f"Profit and loss at {now:%H:%M}")
            elif cmd == "/holdings":
                if "refresh" not in self.done:
                    self._refresh(now)
                self.tg.send("*Holdings*\n" + "\n".join(
                    f"{a.capitalize()} ({len(ps)}): " + (rules.md(", ".join(sorted(p.symbol for p in ps))) or "none")
                    for a, ps in (("swing", self.swing), ("monthly", self.monthly))))
            elif cmd == "/status":
                self.tg.send(self.status(now))
            else:
                self.tg.send(HELP)

    def status(self, now) -> str:
        return (f"*Live desk* {now:%a %d %b %H:%M}\nTrading day: {self.cal.is_trading_day(now.date())}\n"
                f"Zerodha: {'logged in' if self.kite.access_token else 'not logged in'}\n"
                f"Holdings: {len(self.swing)} swing, {len(self.monthly)} monthly; rebalance day: {bool(self.target)}\n"
                f"Alerts today: {self.alerts_today}" + (f"\nLast price error: {rules.md(self.last_error)}" if self.last_error else ""))

    def _dispatches(self, now):
        if not self.cfg.gh_token:
            return
        for wf in due(self.cfg.dispatches, now, self.dispatched):
            key = (wf, now.date())
            n, last = self.dispatch_attempts.get(key, (0, None))
            if last and now - last < timedelta(minutes=10):
                continue
            ok, msg = self.start(self.cfg.gh_repo, wf, self.cfg.gh_token)
            self.dispatch_attempts[key] = (n + 1, now)
            self.log(f"start {wf}: {msg}")
            if ok or n + 1 >= 3:
                self.dispatched.add(key)
            if not ok and n + 1 >= 3:
                self.tg.send(f"⚠️ Could not start {rules.md(wf)} on GitHub ({rules.md(msg)}); its own schedule still runs it later.")
