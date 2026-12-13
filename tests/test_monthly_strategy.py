"""Monthly V5 portfolio: selection rules (monthly_strategy.py), partial sales (Book.reduce_position) and the
paper account (monthly_paper.py): month-end timing, equal-weight rebalancing, idempotence and fail-closed runs."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "v5_modules"))

import monthly_paper as mp  # noqa: E402
import monthly_strategy as ms  # noqa: E402
from portfolio_accounting import CLOSED, OPEN, Book  # noqa: E402

N_SYM = 460


def fundamentals(symbols, fail=()):
    """Quality-gate inputs that pass for every symbol except those in `fail` (ROCE too low)."""
    return pd.DataFrame({"SYMBOL": list(symbols), "roce_pct": [5.0 if s in fail else 20.0 for s in symbols],
                         "debt_to_equity": 0.2, "cfo_last_year": 100.0, "promoter_drop_qoq_pp": 0.0,
                         "market_cap_inr": 1e11, "_fetched_ok": True})


def panel(end="2027-01-08", seed=7):
    """Synthetic daily closes for N_SYM symbols on business days from Sep 2025, plus traded value."""
    days = pd.bdate_range("2025-09-01", end)
    rng = np.random.default_rng(seed)
    syms = [f"S{i:03d}" for i in range(N_SYM)]
    drift = rng.normal(0.0004, 0.0006, N_SYM)
    vol = rng.uniform(0.008, 0.02, N_SYM)
    rets = rng.normal(drift, vol, (len(days), N_SYM))
    C = pd.DataFrame(100 * np.exp(np.cumsum(rets, axis=0)), index=days, columns=syms)
    TV = pd.DataFrame(np.tile(np.linspace(5e8, 1e7, N_SYM), (len(days), 1)), index=days, columns=syms)
    return C, TV


def wide_of(C, TV):
    return {"CLOSE": C, "RAW": {"CLOSE": C}, "TRADED_VALUE": TV}


def market_of(C, TV):
    long = C.stack().rename("CLOSE").to_frame()
    long.index = long.index.set_names(["DATE", "SYMBOL"])
    long = long.reset_index()
    long["DATE"] = long["DATE"].dt.strftime("%Y%m%d")
    for c in ("OPEN", "HIGH", "LOW"):
        long[c] = long["CLOSE"]
    raw = long.set_index(["SYMBOL", "DATE"])[["OPEN", "HIGH", "LOW", "CLOSE"]].sort_index()
    tvl = TV.stack()
    tvl.index = pd.MultiIndex.from_arrays([tvl.index.get_level_values(1), tvl.index.get_level_values(0).strftime("%Y%m%d")])
    sessions = sorted(long["DATE"].unique())
    return lambda since: (raw, tvl.sort_index(), sessions)


class Selection(unittest.TestCase):
    def setUp(self):
        self.C, self.TV = panel()
        self.ind = ms.indicators(self.C, self.TV)
        self.t = pd.Timestamp("2026-11-30")

    def test_universe_takes_the_most_traded_eligible_stocks_without_etfs(self):
        RC = self.C.copy()
        RC.loc[self.t, "S000"] = 15.0                       # below Rs 20: not eligible
        u = ms.universe(self.t, self.C, RC, self.ind, etfs={"S001"}, top=10)
        self.assertEqual(list(u), [f"S{i:03d}" for i in range(2, 12)])

    def test_universe_requires_240_valid_closes_in_252_sessions(self):
        C = self.C.copy()
        C.loc[C.index[-300:-40], "S002"] = np.nan             # a long gap before t
        ind = ms.indicators(C, self.TV)
        self.assertNotIn("S002", ms.universe(self.t, C, C, ind, top=50))

    def test_score_is_the_v5_formula_within_the_eligible_set(self):
        elig = pd.Index([f"S{i:03d}" for i in range(30)])
        s = ms.v5_scores(self.t, self.ind, elig)
        m3 = self.ind["m3_1"].loc[self.t, elig].rank(pct=True)
        m6 = self.ind["m6_1"].loc[self.t, elig].rank(pct=True)
        v = self.ind["vol90"].loc[self.t, elig].rank(pct=True)
        expected = 0.625 * (m3 + m6) / 2 + 0.375 * (1 - v)
        pd.testing.assert_series_equal(s.sort_index(), expected.sort_index(), check_names=False)

    def test_select_keeps_holdings_ranked_within_the_buffer_and_fills_with_the_best(self):
        scores = pd.Series(np.linspace(1, 0, 60), index=[f"X{i:02d}" for i in range(60)])   # X00 best
        held = ["X35", "X45", "X05"]          # ranks 36 (kept), 46 (dropped), 6 (kept)
        out = ms.select(scores, held, n=20, buffer=40)
        self.assertEqual(out[:2], ["X35", "X05"])
        self.assertNotIn("X45", out)
        self.assertEqual(len(out), 20)
        self.assertEqual(out[2:], [f"X{i:02d}" for i in range(20) if f"X{i:02d}" != "X05"][:18])

    def test_ties_are_broken_by_symbol(self):
        scores = pd.Series([0.5, 0.5, 0.5, 0.9], index=["CCC", "AAA", "BBB", "ZZZ"])
        self.assertEqual(ms.select(scores, [], n=3), ["ZZZ", "AAA", "BBB"])

    def test_empty_fundamentals_fail_closed(self):
        with self.assertRaises(ms.TargetError):
            ms.gate(["S001"], pd.DataFrame())

    def test_gate_applies_the_live_v5_rules(self):
        f = fundamentals(["A", "B", "C"], fail={"B"})
        f.loc[f["SYMBOL"] == "C", "debt_to_equity"] = 1.5
        passed, _ = ms.gate(["A", "B", "C", "D"], f)          # D has no fundamentals
        self.assertEqual(passed, {"A"})

    def test_etfs_known_or_etf_shaped_without_company_data(self):
        out = ms.etf_symbols(["GOLDBEES", "GOLDIAM", "NEWSILVERETF", "TATSILV", "INFY"],
                             fetched_ok={"GOLDIAM", "INFY"}, known={"TATSILV"})
        self.assertEqual(out, {"GOLDBEES", "NEWSILVERETF", "TATSILV"})

    def test_target_has_twenty_names_and_does_not_look_ahead(self):
        f = fundamentals(self.C.columns)
        names, detail, counts = ms.compute_target(self.t, wide_of(self.C, self.TV), f, known=set())
        self.assertEqual(len(names), 20)
        self.assertEqual(counts["universe"], 460)
        later = self.C.copy()
        later.loc[later.index > self.t] *= np.random.default_rng(1).uniform(0.5, 2.0, later.loc[later.index > self.t].shape)
        names2, _, _ = ms.compute_target(self.t, wide_of(later, self.TV), f, known=set())
        self.assertEqual(names, names2)

    def test_incomplete_universe_or_too_few_passing_names_raise(self):
        f = fundamentals(self.C.columns)
        small = self.C.iloc[:, :300]
        with self.assertRaises(ms.TargetError):
            ms.compute_target(self.t, wide_of(small, self.TV.iloc[:, :300]), f, known=set())
        f_bad = fundamentals(self.C.columns, fail=set(self.C.columns[19:]))
        with self.assertRaises(ms.TargetError):
            ms.compute_target(self.t, wide_of(self.C, self.TV), f_bad, known=set())


def book_with(bars, cash):
    def bar(sym, d):
        b = bars.get((sym, d))
        return dict(zip(("open", "high", "low", "close"), b)) if b else None
    return Book(cash, bar, lambda s, d: None, lambda n, side, s, d: 0.001 * n)


class PartialSale(unittest.TestCase):
    def test_reduce_position_sells_part_and_keeps_basis_in_proportion(self):
        b = book_with({}, 10_000.0)
        h = b.open_position("AAA", "20261201", 10, 100.0, None, stop=0.0)
        basis0 = h.cost_basis
        proceeds = b.reduce_position(h, "20261202", 4, 110.0, "TRIM_TO_EQUAL_WEIGHT")
        self.assertAlmostEqual(proceeds, 440.0 - 0.44)
        self.assertEqual(h.qty, 6)
        self.assertEqual(h.state, OPEN)
        self.assertAlmostEqual(h.cost_basis, basis0 * 0.6)
        self.assertAlmostEqual(b.trades[-1]["pnl"], proceeds - basis0 * 0.4)

    def test_reducing_the_whole_quantity_closes_the_holding(self):
        b = book_with({}, 10_000.0)
        h = b.open_position("AAA", "20261201", 10, 100.0, None, stop=0.0)
        b.reduce_position(h, "20261202", 10, 90.0, "LEFT_TARGET")
        self.assertEqual(h.state, CLOSED)
        self.assertEqual(b.trades[-1]["reason"], "LEFT_TARGET")


class Rebalance(unittest.TestCase):
    def test_sells_leavers_trims_above_the_band_skips_within_it_and_buys_new_names(self):
        d = "20270101"
        names = ["KEEP_OK", "KEEP_BIG", "NEW"] + [f"F{i:02d}" for i in range(17)]
        bars = {(s, d): (100.0, 100.0, 100.0, 100.0) for s in names + ["LEAVER"]}
        b = book_with(bars, 0.0)
        b.cash = 200_000.0
        for s, q in (("KEEP_OK", 110), ("KEEP_BIG", 140), ("LEAVER", 50)):
            h = b.open_position(s, "20261201", q, 100.0, None, stop=0.0)
            b.cash += h.cost_basis                           # holdings given, not paid for, to keep the arithmetic plain
        buys, skipped = [], []
        mp.rebalance(b, d, names, b.bar, buys, skipped)
        qty = {s: sum(h.qty for h in b.active() if h.symbol == s) for s in names + ["LEAVER"]}
        tgt = (200_000 + 30_000) * (1 - mp.COST_RESERVE) / 20         # account value at the close / 20
        self.assertEqual(qty["LEAVER"], 0)
        self.assertEqual(qty["KEEP_OK"], 110)                # within 5% of the target value: not traded
        self.assertEqual(qty["KEEP_BIG"], 140 - int((140 * 100 - tgt) // 100))
        self.assertEqual(qty["NEW"], round(tgt / 100))                # nearest share once the cash allows
        self.assertGreaterEqual(b.cash, 0)
        self.assertEqual(skipped, [])

    def test_leftover_cash_rounds_an_expensive_holding_to_the_nearest_share(self):
        d = "20270101"
        names = ["PRICEY"] + [f"F{i:02d}" for i in range(19)]
        bars = {(s, d): (700.0,) * 4 for s in names}
        bars[("PRICEY", d)] = (6_000.0,) * 4                  # target ~Rs 9,970: 1 share is 60% of it, 2 shares 120%
        b = book_with(bars, 200_000.0)
        buys, skipped = [], []
        mp.rebalance(b, d, names, b.bar, buys, skipped)
        qty = {s: sum(h.qty for h in b.active() if h.symbol == s) for s in names}
        self.assertEqual(qty["PRICEY"], 2)
        self.assertTrue(all(qty[f"F{i:02d}"] == 14 for i in range(19)))     # 14 x 700 = 9,800: already the nearest
        self.assertEqual([r["REASON"] for r in buys].count("ROUND_TO_NEAREST_SHARE"), 1)
        self.assertGreaterEqual(b.cash, 0)

    def test_a_name_priced_above_the_position_size_is_skipped(self):
        d = "20270101"
        names = ["PRICEY"] + [f"F{i:02d}" for i in range(19)]
        bars = {(s, d): (100.0,) * 4 for s in names}
        bars[("PRICEY", d)] = (50_000.0,) * 4
        b = book_with(bars, 100_000.0)
        buys, skipped = [], []
        mp.rebalance(b, d, names, b.bar, buys, skipped)
        self.assertEqual([s for s, _ in skipped], ["PRICEY"])
        self.assertEqual(len(buys), 19)
        share = 100_000 * (1 - mp.COST_RESERVE) / 19                   # its share goes to the other 19
        self.assertTrue(all(b["QTY"] == int(share // 100) for b in buys))


class PaperAccount(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)
        self.C, self.TV = panel()
        self.args = SimpleNamespace(out_dir=str(self.out), capital=200_000.0, inception="20261130", master="",
                                    history_dir="", corporate_actions=str(self.out / "none.csv"), fundamentals="")

    def tearDown(self):
        self.tmp.cleanup()

    def run_until(self, last, fdf=None):
        C, TV = self.C.loc[:last], self.TV.loc[:last]
        f = fdf if fdf is not None else fundamentals(self.C.columns)
        return mp.run(self.args, market=market_of(C, TV), wide=lambda d: wide_of(C, TV), fundamentals=lambda: f,
                      is_trading_day=lambda day: day.weekday() < 5)          # the synthetic calendar: weekdays

    def test_month_end_night_sets_next_months_target_and_the_rebalance_uses_it(self):
        s = self.run_until("2026-12-31")
        self.assertEqual(s["frozen"]["month_end"], "20261231")
        nxt = pd.read_csv(self.out / "next_target.csv")
        self.assertEqual(len(nxt), 20)
        self.assertEqual(set(nxt["MONTH_END"].astype(str)), {"20261231"})
        frozen = json.loads((self.out / "state.json").read_text())["frozen"]["names"]
        self.assertEqual(list(nxt["SYMBOL"]), frozen)
        self.assertIn("next month's 20 stocks are set", mp.message(s, self.out))
        # the fundamentals change before the rebalance: the list set on the month-end night is still the one traded
        changed = fundamentals(self.C.columns, fail=set(frozen[:5]))
        s = self.run_until("2027-01-08", fdf=changed)
        self.assertEqual(s["rebalanced"]["month_end"], "20261231")
        self.assertEqual(json.loads((self.out / "state.json").read_text())["target"], frozen)
        self.assertFalse((self.out / "next_target.csv").exists())
        self.assertIsNone(json.loads((self.out / "state.json").read_text())["frozen"])

    def test_the_month_end_respects_exchange_holidays(self):
        weekdays_but_31st = lambda day: day.weekday() < 5 and str(day) != "2026-12-31"   # noqa: E731
        self.assertTrue(mp.last_session_of_month("20261230", weekdays_but_31st))
        self.assertFalse(mp.last_session_of_month("20261230", lambda day: day.weekday() < 5))
        self.assertTrue(mp.last_session_of_month("20261231", lambda day: day.weekday() < 5))

    def test_first_rebalance_is_at_the_close_after_the_month_end_with_the_month_end_target(self):
        s = self.run_until("2026-12-04")
        self.assertEqual(s["rebalanced"]["month_end"], "20261130")
        self.assertEqual(s["rebalanced"]["executed"], "20261201")
        expected, _, _ = ms.compute_target(pd.Timestamp("2026-11-30"), wide_of(self.C, self.TV),
                                           fundamentals(self.C.columns), known=set())
        state = json.loads((self.out / "state.json").read_text())
        self.assertEqual(state["target"], expected)
        held = {h["symbol"] for h in state["holdings"]}
        self.assertEqual(held, set(expected))
        trades = pd.read_csv(self.out / "trades.csv")
        self.assertTrue((trades["DATE"].astype(str) == "20261201").all())
        buys = trades[trades["SIDE"] == "BUY"]
        px = self.C.loc["2026-12-01"]
        self.assertTrue(np.allclose(buys["PRICE"], [px[s] for s in buys["SYMBOL"]]))   # filled at that close
        w = buys.groupby("SYMBOL")["VALUE"].sum() / 200_000
        self.assertTrue(((w > 0.045) & (w <= 0.051)).all())                    # equal weight to the nearest share
        eq = pd.read_csv(self.out / "equity_log.csv")
        self.assertEqual(list(eq["DATE"].astype(str)), ["20261201", "20261202", "20261203", "20261204"])
        self.assertGreater(state["cash"], 0)

    def test_rerunning_without_new_sessions_changes_nothing(self):
        self.run_until("2026-12-04")
        before = {p.name: p.read_text() for p in self.out.glob("*.csv")}
        s = self.run_until("2026-12-04")
        self.assertEqual(s["processed"], [])
        self.assertEqual(before, {p.name: p.read_text() for p in self.out.glob("*.csv")})

    def test_no_trades_before_the_month_changes(self):
        self.args.inception = "20261201"
        s = self.run_until("2026-12-31")
        self.assertIsNone(s["rebalanced"])
        self.assertFalse((self.out / "trades.csv").exists())

    def test_next_month_sells_leavers_and_keeps_the_rest(self):
        self.run_until("2026-12-31")
        first = json.loads((self.out / "state.json").read_text())["target"]
        s = self.run_until("2027-01-08")
        r = s["rebalanced"]
        self.assertEqual((r["month_end"], r["executed"]), ("20261231", "20270101"))
        second = json.loads((self.out / "state.json").read_text())["target"]
        self.assertEqual(set(r["sold"]), set(first) - set(second))
        self.assertEqual(set(r["bought"]), set(second) - set(first))

    def test_missing_fundamentals_trade_nothing_and_retry_then_give_up(self):
        s = self.run_until("2026-12-02", fdf=pd.DataFrame())
        self.assertIsNone(s["rebalanced"])
        self.assertEqual(s["failure"]["attempt"], 2)
        self.assertFalse((self.out / "trades.csv").exists())
        state = json.loads((self.out / "state.json").read_text())
        self.assertEqual(state["pending"]["month_end"], "20261130")
        s = self.run_until("2026-12-03")                      # fundamentals back: retried with the month-end data
        self.assertEqual(s["rebalanced"]["month_end"], "20261130")
        self.assertEqual(s["rebalanced"]["executed"], "20261203")

    def test_gives_up_after_max_attempts(self):
        s = self.run_until("2026-12-10", fdf=pd.DataFrame())
        self.assertTrue(s["failure"]["gave_up"])
        self.assertIsNone(json.loads((self.out / "state.json").read_text())["pending"])
        self.assertIn("no rebalance", mp.message(s, self.out))


if __name__ == "__main__":
    unittest.main()
