"""Swing ledger capped at 5 positions (from the 14 Dec 2026 session), the Monday message's per-trade risk and costs,
and Zerodha's charges (zerodha_charges.py)."""
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "v5_modules"))

import ledger_view  # noqa: E402
import paper_trade_manager as ptm  # noqa: E402
import telegram_broadcaster as tb  # noqa: E402
import zerodha_charges as zc  # noqa: E402
from live_desk import holdings  # noqa: E402


class Charges(unittest.TestCase):
    def test_delivery_round_trip(self):
        # buy Rs 10,000: STT 10 + stamp 1.5 + exchange 0.297 + SEBI 0.01 + GST 0.055 = 11.862
        # sell Rs 10,000: STT 10 + exchange 0.297 + SEBI 0.01 + DP 13.5 + GST 2.485 = 26.292
        self.assertAlmostEqual(zc.charges(10_000, "buy", "CNC")["total"], 11.862, places=2)
        self.assertAlmostEqual(zc.charges(10_000, "sell", "CNC")["total"], 26.292, places=2)
        self.assertAlmostEqual(zc.round_trip(100, 100.0, 100.0, "CNC"), 38.15, places=1)
        self.assertEqual(zc.charges(10_000, "buy", "CNC")["brokerage"], 0.0)

    def test_intraday_brokerage_cap_and_no_dp(self):
        sell = zc.charges(100_000, "sell", "MIS")
        self.assertEqual(sell["brokerage"], 20.0)                      # 0.03% would be Rs 30
        self.assertEqual(sell["dp"], 0.0)
        self.assertAlmostEqual(sell["stt"], 25.0)                      # 0.025% on the sale only
        self.assertEqual(zc.charges(100_000, "buy", "MIS")["stt"], 0.0)

    def test_slippage_estimate(self):
        self.assertAlmostEqual(zc.slippage_inr(20_000), 10.0)          # 5 bps


class FivePositions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.sig, self.pos = d / "sig.csv", d / "positions.csv"
        pd.DataFrame({"DATE": [20261211] * 6, "SYMBOL": ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"],
                      "CLOSE": [100.0, 200.0, 50.0, 400.0, 80.0, 60.0], "STOP_PRICE": [95.0, 190.0, 47.0, 380.0, 76.0, 57.0],
                      "SIZE_INR": [10_000.0] * 6, "CONFIDENCE": [7.0, 9.0, 8.5, 6.0, 7.5, 5.0],
                      "ACTION": ["ENTER"] * 6}).to_csv(self.sig, index=False)
        pd.DataFrame({"symbol": ["CCC", "XXX", "YYY", "ZZZ"], "status": ["open", "open", "stale", "open"],
                      "kind": ["shares", "shares", "shares", "fraction"], "origin": ["", "", "", ""]}).to_csv(self.pos, index=False)

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_cap_is_five_everywhere(self):
        self.assertEqual(ptm.MAX_OPEN_POSITIONS, 5)
        self.assertEqual(holdings.SWING_SLOTS, ptm.MAX_OPEN_POSITIONS)

    def test_slots_in_use(self):
        slots, held = ledger_view.slots_in_use(pd.read_csv(self.pos))
        self.assertEqual((slots, held), (3, {"CCC", "XXX", "YYY"}))     # the fraction uses no slot

    def test_monday_message_lists_only_what_fits_with_risk_and_costs(self):
        msg = tb.build_weekly_signal(str(self.sig), positions_path=str(self.pos), now=pd.Timestamp("2026-12-14 09:00"))
        self.assertIn("*NEW ENTRIES (2)*: at most 5 positions, highest confidence first; 3 held, 2 free", msg)
        self.assertIn("1. `BBB`  Conf 9.0  Buy 50 at the open", msg)      # CCC (8.5) is held, so EEE (7.5) is next
        self.assertIn("2. `EEE`  Conf 7.5  Buy 125 at the open", msg)
        self.assertIn("if hit, lose ₹500", msg)                           # 50 x (200 - 190)
        self.assertNotIn("`AAA`  Conf", msg)
        self.assertIn("Next in line if a slot frees up: `AAA`, `DDD`, `FFF`", msg)
        self.assertIn("Zerodha delivery", msg)

    def test_no_entries_when_full(self):
        pd.DataFrame({"symbol": [f"H{i}" for i in range(6)], "status": ["open"] * 6, "kind": ["shares"] * 6,
                      "origin": [""] * 6}).to_csv(self.pos, index=False)
        msg = tb.build_weekly_signal(str(self.sig), positions_path=str(self.pos), now=pd.Timestamp("2026-12-14 09:00"))
        self.assertIn("None this week: all 5 slots are in use.", msg)


if __name__ == "__main__":
    unittest.main()
