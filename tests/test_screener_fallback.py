"""Screener scraper: when the consolidated page leaves the headline ratios blank, the standalone page is used."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "v5_modules"))

from screener_scraper import ScreenerScraper  # noqa: E402

PAGE = """<html><body><ul id="top-ratios">
<li><span class="name">Market Cap</span><span class="nowrap value">&#8377; <span class="number">{mcap}</span> Cr.</span></li>
<li><span class="name">ROCE</span><span class="nowrap value"><span class="number">{roce}</span> %</span></li>
</ul></body></html>"""


class Fallback(unittest.TestCase):
    def scraper(self, pages):
        self.tmp = tempfile.TemporaryDirectory()
        s = ScreenerScraper(cache_dir=self.tmp.name)
        s.requested = []

        def get(url):
            s.requested.append(url)
            return pages.get(url)
        s._get = get
        self.s = s
        return s

    def tearDown(self):
        self.s.cache.db.close()                 # Windows will not delete an open SQLite file
        self.tmp.cleanup()

    def test_blank_consolidated_ratios_fall_back_to_the_standalone_page(self):
        s = self.scraper({ScreenerScraper.BASE.format("NETWEB"): PAGE.format(mcap="", roce=""),
                          ScreenerScraper.STANDALONE.format("NETWEB"): PAGE.format(mcap="24,561", roce="37.5")})
        d = s.fetch("NETWEB")
        self.assertTrue(d["_fetched_ok"])
        self.assertEqual(d["source_view"], "standalone")
        self.assertAlmostEqual(d["roce_pct"], 37.5)
        self.assertAlmostEqual(d["market_cap_inr"], 24_561e7)
        self.assertTrue(s.cache.get("NETWEB")["_fetched_ok"])          # cached, so the quality gate sees it

    def test_a_complete_consolidated_page_needs_no_second_request(self):
        s = self.scraper({ScreenerScraper.BASE.format("TITAN"): PAGE.format(mcap="4,15,067", roce="20.5")})
        d = s.fetch("TITAN")
        self.assertTrue(d["_fetched_ok"])
        self.assertNotIn("source_view", d)
        self.assertEqual(s.requested, [ScreenerScraper.BASE.format("TITAN")])

    def test_blank_on_both_pages_stays_out_of_the_cache(self):
        blank = PAGE.format(mcap="74,991", roce="")                   # e.g. a loss-making company: no ROCE
        s = self.scraper({ScreenerScraper.BASE.format("ATHERENERG"): blank,
                          ScreenerScraper.STANDALONE.format("ATHERENERG"): blank})
        self.assertFalse(s.fetch("ATHERENERG")["_fetched_ok"])
        self.assertIsNone(s.cache.get("ATHERENERG"))


class NightlyLimit(unittest.TestCase):
    def test_fresh_pages_are_kept_and_at_most_max_fetches_go_to_the_network(self):
        tmp = tempfile.TemporaryDirectory()
        s = ScreenerScraper(cache_dir=tmp.name, ttl_seconds=7 * 86400)
        s.cache.put("FRESH", {"symbol": "FRESH", "_fetched_ok": True})
        requested = []

        def get(url):
            requested.append(url)
            return PAGE.format(mcap="1,000", roce="20")
        s._get = get
        res = s.bootstrap(["FRESH", "A", "B", "C", "D"], max_fetches=2)
        self.assertEqual((res["fetched"], res["deferred"]), (2, 2))
        self.assertEqual(requested, [ScreenerScraper.BASE.format("A"), ScreenerScraper.BASE.format("B")])
        self.assertIsNone(s.cache.get("C"))                   # first in line next run
        s.cache.db.close()
        tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
