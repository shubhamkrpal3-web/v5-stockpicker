"""Research fetch (scratch): one Screener company page per universe symbol, saved gzipped for offline parsing.

Polite by design: one fixed User-Agent (no rotation), at least 2.5 s between requests plus jitter, exponential
back-off on 429/503, and a hard stop after 5 consecutive refusals (403/429) so the site is never hammered.
Resumable: symbols already saved are skipped. robots.txt allows /company/<symbol>/consolidated/ (checked 2026-11-28).
The consolidated page shows standalone figures, marked (S), where consolidated ones do not exist, so one page each.
"""
import gzip
import random
import sys
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
OUT = HERE / "screener_html"
OUT.mkdir(exist_ok=True)
LOG = HERE / "fetch.log"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
MIN_GAP = 2.5


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")


def main():
    syms = [s.strip() for s in (HERE / "universe_symbols.txt").read_text().splitlines() if s.strip()]
    todo = [s for s in syms if not (OUT / f"{s}.html.gz").exists() and not (OUT / f"{s}.missing").exists()]
    log(f"start: {len(syms)} symbols, {len(todo)} to fetch")
    sess = requests.Session()
    sess.headers.update({"User-Agent": UA, "Accept": "text/html,application/xhtml+xml", "Accept-Language": "en-US,en;q=0.9"})
    last, refusals, t0 = 0.0, 0, time.time()
    for i, s in enumerate(todo, 1):
        url = f"https://www.screener.in/company/{s}/consolidated/"
        for attempt in range(4):
            wait = last + MIN_GAP - time.time()
            if wait > 0:
                time.sleep(wait + random.uniform(0, 0.5))
            last = time.time()
            try:
                r = sess.get(url, timeout=30)
            except requests.RequestException as e:
                log(f"{s}: exception {e}; retry")
                time.sleep(5 * (attempt + 1))
                continue
            if r.status_code == 200:
                (OUT / f"{s}.html.gz").write_bytes(gzip.compress(r.content))
                refusals = 0
                break
            if r.status_code == 404:
                (OUT / f"{s}.missing").write_text(f"404 {url}\n")
                refusals = 0
                break
            if r.status_code in (403, 429, 503):
                refusals += 1
                back = 30 * (2 ** attempt)
                log(f"{s}: HTTP {r.status_code}; refusal {refusals}; backing off {back}s")
                if refusals >= 5:
                    log("5 consecutive refusals: stopping (resume later)")
                    sys.exit(2)
                time.sleep(back)
                continue
            (OUT / f"{s}.missing").write_text(f"HTTP {r.status_code} {url}\n")
            break
        if i % 25 == 0:
            el = time.time() - t0
            log(f"{i}/{len(todo)} done, {el/60:.1f} min elapsed, ETA {el/i*(len(todo)-i)/60:.1f} min")
    log("finished")


if __name__ == "__main__":
    main()
