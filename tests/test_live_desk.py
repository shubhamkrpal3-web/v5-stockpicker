"""Live desk (live_desk/): the read-only Kite client, alert rules, holdings and entry lists, the rebalance trade list,
the day's timetable, owner-only commands, GitHub workflow starts, and the nightly duplicate guards. No network."""
import hashlib
import inspect
import json
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "v5_modules"))

from live_desk import config, dispatch, holdings, kite, rules  # noqa: E402
from live_desk.desk import IST, Desk  # noqa: E402
from live_desk.holdings import Position  # noqa: E402
from live_desk.telegram_io import TelegramIO  # noqa: E402


class _Resp:
    def __init__(self, status, body):
        self.status_code, self._body, self.text = status, body, json.dumps(body)

    def json(self):
        return self._body


class _Http:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def request(self, method, url, **kw):
        self.calls.append((method, url, kw))
        return self.responses.pop(0)


def q(prev, last, open_=None, low=None, up=None, lo=None):
    return {"last_price": last, "open": open_ or last, "high": last, "low": low or last, "prev_close": prev,
            "upper_circuit": up, "lower_circuit": lo}


class Kite(unittest.TestCase):
    def test_login_url_and_request_token(self):
        k = kite.ReadOnlyKite("key123", "secret")
        self.assertIn("api_key=key123", k.login_url())
        self.assertEqual(kite.request_token_from("https://127.0.0.1/?action=login&request_token=AbC123xyz9876543&status=success"),
                         "AbC123xyz9876543")
        self.assertEqual(kite.request_token_from("  AbC123xyz9876543 "), "AbC123xyz9876543")
        self.assertIsNone(kite.request_token_from("hello there"))

    def test_session_uses_the_checksum_and_keeps_the_token(self):
        http = _Http([_Resp(200, {"status": "success", "data": {"access_token": "tok"}})])
        k = kite.ReadOnlyKite("key", "sec", session=http)
        self.assertEqual(k.create_session("req"), "tok")
        method, url, kw = http.calls[0]
        self.assertEqual((method, url), ("POST", "https://api.kite.trade/session/token"))
        self.assertEqual(kw["data"]["checksum"], hashlib.sha256(b"keyreqsec").hexdigest())
        self.assertNotIn("Authorization", kw["headers"])

    def test_quotes_are_parsed_and_batched(self):
        body = {"status": "success", "data": {"NSE:INFY": {"last_price": 1500.5, "ohlc": {"open": 1490, "high": 1510,
                "low": 1488, "close": 1480}, "upper_circuit_limit": 1628, "lower_circuit_limit": 1332, "volume": 10}}}
        http = _Http([_Resp(200, body), _Resp(200, {"status": "success", "data": {}})])
        k = kite.ReadOnlyKite("key", "sec", access_token="tok", session=http)
        out = k.quotes([f"S{i}" for i in range(450)] + ["INFY"])
        self.assertEqual(len(http.calls), 2)                                    # 400 per call
        self.assertEqual(out["INFY"]["prev_close"], 1480)
        self.assertEqual(out["INFY"]["upper_circuit"], 1628)
        self.assertEqual(http.calls[0][2]["headers"]["Authorization"], "token key:tok")

    def test_an_expired_session_is_reported_and_cleared(self):
        http = _Http([_Resp(403, {"status": "error", "error_type": "TokenException", "message": "expired"})])
        k = kite.ReadOnlyKite("key", "sec", access_token="old", session=http)
        with self.assertRaises(kite.TokenExpired):
            k.quotes(["INFY"])
        self.assertIsNone(k.access_token)

    def test_the_client_is_read_only(self):
        k = kite.ReadOnlyKite("key", "sec", access_token="tok", session=_Http([]))
        with self.assertRaises(kite.KiteError):
            k._request("POST", "/orders/regular", data={"tradingsymbol": "INFY"})
        names = {n for n, _ in inspect.getmembers(kite.ReadOnlyKite)}
        for word in ("order", "place", "modify", "cancel", "position", "holding", "margin", "gtt"):
            self.assertFalse([n for n in names if word in n.lower()], word)
        self.assertEqual(kite.ALLOWED_PATHS, ("/session/token", "/quote"))


class Rules(unittest.TestCase):
    def setUp(self):
        self.pos = [Position("swing", "AAA", 10, 1000, stop=95), Position("monthly", "AAA", 5, 500),
                    Position("monthly", "BBB", 20, 2000)]

    def test_gap_report_flags_large_gaps(self):
        txt = rules.gap_report(self.pos, {"AAA": q(100, 96, open_=96), "BBB": q(100, 101, open_=101)}, 3.0, "Mon")
        self.assertIn("AAA opens Rs 96.00, -4.0%", txt)
        self.assertIn("monthly, swing", txt)
        self.assertIn("Within 3%: BBB +1.0", txt)

    def test_moves_are_reported_once_per_level(self):
        fired = set()
        self.assertEqual(rules.move_alerts(self.pos, {"AAA": q(100, 96)}, (5, 8), fired), [])
        a = rules.move_alerts(self.pos, {"AAA": q(100, 91)}, (5, 8), fired)
        self.assertEqual(len(a), 1)
        self.assertIn("AAA -9.0%", a[0])
        self.assertEqual(rules.move_alerts(self.pos, {"AAA": q(100, 90)}, (5, 8), fired), [])     # already sent
        self.assertEqual(len(rules.move_alerts(self.pos, {"BBB": q(100, 106)}, (5, 8), fired)), 1)

    def test_stop_alert_once_and_gap_wording(self):
        fired = set()
        a = rules.stop_alerts(self.pos, {"AAA": q(100, 96, open_=99, low=94.5)}, fired)
        self.assertIn("touched its stop Rs 95.00", a[0])
        self.assertEqual(rules.stop_alerts(self.pos, {"AAA": q(100, 90, low=89)}, fired), [])
        g = rules.stop_alerts(self.pos, {"AAA": q(100, 93, open_=93, low=92)}, set())
        self.assertIn("opened below its stop", g[0])
        self.assertIn("at the open", g[0])

    def test_circuit_alerts(self):
        a = rules.circuit_alerts(self.pos, {"BBB": q(100, 120, up=120, lo=80)}, set())
        self.assertIn("BBB is at its upper circuit", a[0])

    def test_pnl_report(self):
        txt = rules.pnl_report({"monthly": ([Position("monthly", "BBB", 20, 1900)], 1000.0)}, {"BBB": q(100, 110)}, "P&L")
        self.assertIn("equity about Rs 3,200", txt)                       # 20 x 110 + 1000
        self.assertIn("today +Rs 200 (+6.67%)", txt)
        self.assertIn("open profit +Rs 300", txt)

    def test_rebalance_list_is_the_monthly_accounts_own_arithmetic(self):
        import monthly_paper as mp
        from portfolio_accounting import Book
        from realistic_cost_model import cost_of_trade
        names = ["NEW"] + [f"F{i:02d}" for i in range(19)]
        prices = {s: 100.0 for s in names + ["OLD"]}
        b0 = Book(200_000.0, lambda s, d: None, lambda s, d: None, lambda *a: 0.0)
        h = b0.open_position("OLD", "20261201", 50, 100.0, None, stop=0.0)
        state = {"cash": 195_000.0, "holdings": [vars(h) | {"applied": [], "notes": []}]}
        sells, buys, skipped = rules.rebalance_trades(state, names, prices, "20270101")

        bar = lambda s, d: {"open": prices[s], "high": prices[s], "low": prices[s], "close": prices[s]}  # noqa: E731
        ref = Book(195_000.0, bar, lambda s, d: None, lambda n, side, s, d: cost_of_trade(n, side, None)["total_inr"])
        ref.holdings = [mp._holding(state["holdings"][0])]
        ref_buys = []
        mp.rebalance(ref, "20270101", names, bar, ref_buys, [])
        self.assertEqual([r["SYMBOL"] for r in sells], ["OLD"])
        self.assertEqual([(r["SYMBOL"], r["QTY"]) for r in buys], [(r["SYMBOL"], r["QTY"]) for r in ref_buys])
        self.assertIn("Sell:\n  OLD 50 (leaves the list)",
                      rules.rebalance_report(state, names, {s: q(100, 100) for s in prices}, "20270101", "31 Dec 2026"))


class Holdings(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        (self.repo / "data/live_signals/monthly").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def write_signal(self, day="20261211"):
        pd.DataFrame({"DATE": [day] * 4, "SYMBOL": ["AAA", "BBB", "CCC", "DDD"], "CLOSE": [100.0, 200.0, 50.0, 10.0],
                      "STOP_PRICE": [90, 180, 45, 9], "SIZE_INR": [10_000, 10_000, 10_000, 10_000],
                      "CONFIDENCE": [7.0, 9.0, 8.0, 6.0]}).to_csv(self.repo / "data/live_signals/daily_live_portfolio.csv", index=False)

    def between(self, a, b):
        return sum(1 for i in range(1, (b - a).days + 1) if (a + timedelta(days=i)).weekday() < 5)

    def test_monday_entries_follow_the_swing_ledgers_rules(self):
        self.write_signal()
        mon = date(2026, 12, 14)
        e = holdings.monday_entries(self.repo, mon, self.between, held={"CCC"}, slots_used=3)
        self.assertEqual([(x["symbol"], x["qty"]) for x in e], [("BBB", 50), ("AAA", 100)])     # 2 of 5 free, CCC held
        self.assertEqual(holdings.monday_entries(self.repo, mon, self.between, held=set(), slots_used=5), [])
        self.assertEqual(holdings.monday_entries(self.repo, date(2026, 12, 15), self.between, set(), 0), [])  # Tuesday
        self.write_signal("20261201")                                                            # too old
        self.assertEqual(holdings.monday_entries(self.repo, mon, self.between, set(), 0), [])

    def test_next_target_only_on_the_day_after_its_month_end(self):
        pd.DataFrame({"SYMBOL": ["B", "A"], "RANK": [2, 1], "MONTH_END": [20261231, 20261231]}).to_csv(
            self.repo / "data/live_signals/monthly/next_target.csv", index=False)
        self.assertEqual(holdings.next_target(self.repo, date(2026, 12, 31)), ["A", "B"])
        self.assertIsNone(holdings.next_target(self.repo, date(2026, 12, 30)))

    def test_swing_positions_and_slots(self):
        pd.DataFrame({"symbol": ["A", "B", "C", "D"], "qty": [10, 5, 3, 1], "entry_price": [100, 200, 50, 10],
                      "current_stop": [90, 180, 45, 9], "status": ["open", "stale", "closed", "open"],
                      "kind": ["shares", "shares", "shares", "fraction"], "cost_basis": [1001, 1002, 150, 10],
                      "origin": ["", "", "", ""]}).to_csv(self.repo / "data/live_signals/positions.csv", index=False)
        pd.DataFrame({"DATE": ["2026-12-11"], "CASH": [5000.0]}).to_csv(self.repo / "data/live_signals/equity_log.csv", index=False)
        pos, slots, cash = holdings.load_swing(self.repo)
        self.assertEqual([(p.symbol, p.stop, p.cost) for p in pos], [("A", 90.0, 1001.0)])
        self.assertEqual((slots, cash), (2, 5000.0))                                       # A open + B stale


class Telegram(unittest.TestCase):
    def test_only_the_owner_is_obeyed(self):
        updates = {"ok": True, "result": [
            {"update_id": 5, "message": {"from": {"id": 111}, "text": "/pnl"}},
            {"update_id": 6, "message": {"from": {"id": 999}, "text": "/token https://127.0.0.1/?request_token=abc"}},
            {"update_id": 7, "message": {"from": {"id": 111}, "text": "https://127.0.0.1/?request_token=Zz9&status=success"}}]}
        http = SimpleNamespace(get=lambda *a, **k: _Resp(200, updates))
        tg = TelegramIO("t", "111", "111", http=http)
        self.assertEqual(tg.commands(), [("/pnl", ""), ("/token", "https://127.0.0.1/?request_token=Zz9&status=success")])
        self.assertEqual(tg.offset, 8)


class Dispatch(unittest.TestCase):
    def test_due_once_inside_the_window(self):
        entries = (("daily_refresh.yml", "mon-fri", "20:00"), ("weekly_signal.yml", "mon", "08:50"))
        mon = datetime(2026, 12, 14, 20, 5, tzinfo=IST)
        self.assertEqual(dispatch.due(entries, mon, set()), ["daily_refresh.yml"])
        self.assertEqual(dispatch.due(entries, mon, {("daily_refresh.yml", mon.date())}), [])
        self.assertEqual(dispatch.due(entries, mon.replace(hour=23, minute=30), set()), [])        # window over
        self.assertEqual(dispatch.due(entries, datetime(2026, 12, 15, 8, 55, tzinfo=IST), set()), [])   # Tuesday
        self.assertEqual(dispatch.due(entries, mon.replace(hour=8, minute=55), set()), ["weekly_signal.yml"])

    def test_start_workflow(self):
        http = SimpleNamespace(post=lambda url, **kw: SimpleNamespace(status_code=204, text="", url=url, kw=kw))
        self.assertEqual(dispatch.start_workflow("o/r", "daily_refresh.yml", "tok", http=http), (True, "started"))


class _FakeKite:
    def __init__(self):
        self.access_token, self.sessions, self.prices = None, [], {}

    def login_url(self):
        return "https://kite.zerodha.com/connect/login?v=3&api_key=K"

    def create_session(self, rt):
        self.sessions.append(rt)
        self.access_token = "tok"
        return "tok"

    def quotes(self, symbols):
        if not self.access_token:
            raise kite.TokenExpired("no session")
        return {s: self.prices.get(s, q(100, 100)) for s in symbols}


class _FakeTG:
    def __init__(self):
        self.sent, self.inbox = [], []

    def send(self, text):
        self.sent.append(text)
        return True

    def commands(self):
        out, self.inbox = self.inbox, []
        return out


class _Cal:
    def __init__(self, holidays=()):
        self.h = set(holidays)

    def is_trading_day(self, d):
        return d.weekday() < 5 and d not in self.h

    def previous_trading_day(self, d):
        d -= timedelta(days=1)
        while not self.is_trading_day(d):
            d -= timedelta(days=1)
        return d

    def trading_days_between(self, a, b):
        return sum(1 for i in range(1, (b - a).days + 1) if self.is_trading_day(a + timedelta(days=i)))


class DeskDay(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        base = self.repo / "data/live_signals"
        (base / "monthly").mkdir(parents=True)
        pd.DataFrame({"symbol": ["AAA"], "qty": [10], "entry_price": [100.0], "current_stop": [95.0], "status": ["open"],
                      "kind": ["shares"], "cost_basis": [1001.0], "origin": [""]}).to_csv(base / "positions.csv", index=False)
        pd.DataFrame({"DATE": ["2026-12-11"], "CASH": [5000.0]}).to_csv(base / "equity_log.csv", index=False)
        pd.DataFrame({"SYMBOL": ["BBB"], "QTY": [20], "COST_BASIS": [2000.0], "LAST_PRICE": [100.0],
                      "STATE": ["open"]}).to_csv(base / "monthly/positions.csv", index=False)
        (base / "monthly/state.json").write_text(json.dumps({"cash": 1000.0, "holdings": []}))
        self.cfg = config.Config(kite_api_key="K", kite_api_secret="S", bot_token="B", chat_id="1", owner_id="1",
                                 repo_dir=self.repo, state_dir=Path(self.tmp.name) / "state", gh_token="gh")
        self.now = datetime(2026, 12, 14, 8, 0, tzinfo=IST)            # a Monday
        self.kite, self.tg, self.started = _FakeKite(), _FakeTG(), []
        self.desk = Desk(self.cfg, self.kite, self.tg, _Cal(), clock=lambda: self.now, refresh=lambda r: "ok",
                         start=lambda repo, wf, tok: (self.started.append(wf), (True, "started"))[1], log=lambda m: None)

    def tearDown(self):
        self.tmp.cleanup()

    def at(self, hhmm):
        h, m = (int(x) for x in hhmm.split(":"))
        self.now = self.now.replace(hour=h, minute=m)
        self.desk.tick()

    def test_a_trading_day(self):
        self.at("08:25")
        self.assertEqual(self.tg.sent, [])
        self.at("08:30")
        self.assertIn("log in to Zerodha", self.tg.sent[-1])
        self.at("08:45")
        self.assertEqual(len(self.tg.sent), 1)                         # no second prompt within 30 minutes
        self.tg.inbox.append(("/token", "https://127.0.0.1/?request_token=Abc123Def456Ghi7&status=success"))
        self.at("08:46")
        self.assertEqual(self.kite.sessions, ["Abc123Def456Ghi7"])
        self.assertIn("Logged in", self.tg.sent[-1])
        self.assertEqual(json.loads((self.cfg.state_dir / "session.json").read_text())["access_token"], "tok")
        self.kite.prices = {"AAA": q(100, 96, open_=96), "BBB": q(100, 101)}
        self.at("09:13")
        self.assertIn("Pre-open", self.tg.sent[-1])
        n = len(self.tg.sent)
        self.at("09:14")
        self.assertEqual(len(self.tg.sent), n)                         # once
        self.kite.prices = {"AAA": q(100, 94, open_=99, low=94), "BBB": q(100, 101)}
        self.at("10:00")
        self.assertIn("AAA -6.0%", self.tg.sent[-1])
        self.assertIn("touched its stop", self.tg.sent[-1])
        self.at("10:00")
        self.at("11:30")
        self.assertIn("Profit and loss at 11:30", self.tg.sent[-1])
        self.at("15:35")
        self.assertIn("Close", self.tg.sent[-1])
        self.assertIn("2 alerts today", self.tg.sent[-1])

    def test_a_desk_started_mid_day_restores_the_saved_session(self):
        self.cfg.state_dir.mkdir(parents=True)
        (self.cfg.state_dir / "session.json").write_text(json.dumps({"date": "2026-12-14", "access_token": "saved"}))
        desk = Desk(self.cfg, self.kite, self.tg, _Cal(), clock=lambda: self.now, refresh=lambda r: "ok", log=lambda m: None)
        self.assertEqual(self.kite.access_token, "saved")
        self.now = self.now.replace(hour=12, minute=0)
        desk.tick()
        self.assertFalse(any("log in to Zerodha" in m for m in self.tg.sent))
        self.assertTrue(any("Profit and loss" in m for m in self.tg.sent))          # the 11:30 snapshot, once

    def test_a_holiday_is_quiet_but_commands_and_starts_still_work(self):
        desk = Desk(self.cfg, self.kite, self.tg, _Cal(holidays={date(2026, 12, 14)}), clock=lambda: self.now,
                    refresh=lambda r: "ok", start=lambda repo, wf, tok: (self.started.append(wf), (True, "ok"))[1],
                    log=lambda m: None)
        self.now = self.now.replace(hour=9, minute=30)
        self.tg.inbox.append(("/status", ""))
        desk.tick()
        self.assertEqual(len(self.tg.sent), 1)
        self.assertIn("Trading day: False", self.tg.sent[0])
        self.now = self.now.replace(hour=20, minute=1)
        desk.tick()
        desk.tick()
        self.assertEqual(self.started, ["weekly_signal.yml", "daily_refresh.yml"])   # each once, holiday or not

    def test_rebalance_day_sends_the_trade_list(self):
        pd.DataFrame({"SYMBOL": [f"T{i:02d}" for i in range(20)], "RANK": range(1, 21),
                      "MONTH_END": [20261211] * 20}).to_csv(self.repo / "data/live_signals/monthly/next_target.csv", index=False)
        (self.repo / "data/live_signals/monthly/state.json").write_text(json.dumps({"cash": 200_000.0, "holdings": []}))
        self.kite.access_token = "tok"
        self.at("14:45")
        msg = [m for m in self.tg.sent if "Monthly rebalance today" in m]
        self.assertEqual(len(msg), 1)
        self.assertIn("T00", msg[0])
        self.assertIn("11 Dec 2026", msg[0])


class NightlyDuplicates(unittest.TestCase):
    def test_email_once_per_ledger_session(self):
        import email_sender
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "equity_log.csv"
            log.write_text("DATE,EQUITY\n2026-12-11,1\n2026-12-14,2\n")
            argv = ["x", "--subject", "s", "--once-per-session", str(log)]
            with mock.patch.object(email_sender, "send_email") as send, mock.patch.object(sys, "argv", argv):
                email_sender.main()
                email_sender.main()
            self.assertEqual(send.call_count, 1)
            self.assertEqual((Path(d) / "last_email_session.txt").read_text().strip(), "2026-12-14")


if __name__ == "__main__":
    unittest.main()
