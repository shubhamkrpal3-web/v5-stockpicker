"""Parse the saved Screener pages into annual, point-in-time-usable fundamentals (scratch).

Output fundamentals_annual.parquet: one row per (SYMBOL, PERIOD_END) annual column, with
ROCE, BORROWINGS, EQUITY_CAPITAL, RESERVES, CFO, SALES, NET_PROFIT, EPS, PROMOTER_PCT (yearly table), the date the
column becomes usable (period end + 6 months, month end), the page's current market cap, and whether figures are
standalone (S). Annual columns are those present in the Profit & Loss table (TTM and half-year balance-sheet columns
are dropped)."""
import gzip
import re
import sys
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
SRC = HERE / "screener_html"
MON = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
PER = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{4})\b")


def num(s):
    s = (s or "").replace(",", "").replace("%", "").replace("₹", "").strip()
    if s in ("", "-", "--"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def table(soup, section_id, div_id=None):
    sec = soup.find("section", id=section_id)
    if sec is None:
        return None, {}
    holder = sec.find("div", id=div_id) if div_id else sec
    t = holder.find("table", class_="data-table") if holder else None
    if t is None or t.find("thead") is None:
        return None, {}
    heads = []
    for th in t.find("thead").find_all("th")[1:]:
        txt = " ".join(th.get_text(" ", strip=True).split())
        m = PER.search(txt)
        heads.append(((MON[m.group(1)], int(m.group(2))), "(S)" in txt) if m else (None, False))
    rows = {}
    for tr in t.find("tbody").find_all("tr"):
        tds = tr.find_all("td")
        if not tds:
            continue
        label = " ".join(tds[0].get_text(" ", strip=True).split()).rstrip("+").strip()
        rows[label] = [num(td.get_text(" ", strip=True)) for td in tds[1:]]
    return heads, rows


def pick(rows, *names):
    for n in names:
        if n in rows:
            return rows[n]
    return None


def month_end(y, m):
    return pd.Timestamp(year=y, month=m, day=1) + pd.offsets.MonthEnd(0)


def parse(sym, html):
    soup = BeautifulSoup(html, "lxml")
    mcap = None
    for li in soup.select("#top-ratios li"):
        name = li.find("span", class_="name")
        if name and name.get_text(strip=True).startswith("Market Cap"):
            mcap = num(li.find("span", class_="number").get_text(strip=True)) if li.find("span", class_="number") else None
    pl_h, pl = table(soup, "profit-loss")
    if not pl_h:
        return [], mcap
    annual = {p: s for p, s in pl_h if p is not None}
    recs = {p: {"SYMBOL": sym, "PERIOD_END": month_end(p[1], p[0]), "STANDALONE": annual[p]} for p in annual}

    def put(heads, rows, field, *names):
        vals = pick(rows, *names) if rows else None
        if not heads or vals is None:
            return
        for (p, _), v in zip(heads, vals):
            if p in recs:
                recs[p][field] = v

    put(pl_h, pl, "SALES", "Sales", "Revenue")
    put(pl_h, pl, "NET_PROFIT", "Net Profit")
    put(pl_h, pl, "EPS", "EPS in Rs")
    bs_h, bs = table(soup, "balance-sheet")
    put(bs_h, bs, "EQUITY_CAPITAL", "Equity Capital")
    put(bs_h, bs, "RESERVES", "Reserves")
    put(bs_h, bs, "BORROWINGS", "Borrowings")          # banks show "Borrowing" and fail, as in the live parser
    cf_h, cf = table(soup, "cash-flow")
    put(cf_h, cf, "CFO", "Cash from Operating Activity")
    ra_h, ra = table(soup, "ratios")
    put(ra_h, ra, "ROCE", "ROCE %")
    sh_h, sh = table(soup, "shareholding", "yearly-shp")
    put(sh_h, sh, "PROMOTER_PCT", "Promoters")
    out = list(recs.values())
    for r in out:
        r["MCAP_NOW_CR"] = mcap
    return out, mcap


def main():
    files = sorted(SRC.glob("*.html.gz"))
    rows, pages = [], []
    for f in files:
        sym = f.name[:-len(".html.gz")]
        try:
            recs, mcap = parse(sym, gzip.decompress(f.read_bytes()).decode("utf-8", errors="ignore"))
        except Exception as e:                       # noqa: BLE001 - report and continue
            print(f"{sym}: parse error {e}", file=sys.stderr)
            recs, mcap = [], None
        rows.extend(recs)
        pages.append({"SYMBOL": sym, "ANNUAL_COLUMNS": len(recs), "MCAP_NOW_CR": mcap})
    missing = [f.name[:-len(".missing")] for f in SRC.glob("*.missing")]
    df = pd.DataFrame(rows)
    if len(df):
        # usable from the end of the 6th month after the period end
        df["USABLE_FROM"] = df["PERIOD_END"] + pd.offsets.MonthEnd(6)
    df.to_parquet(HERE / "fundamentals_annual.parquet")
    pg = pd.DataFrame(pages)
    pg = pd.concat([pg, pd.DataFrame({"SYMBOL": missing, "ANNUAL_COLUMNS": 0, "MCAP_NOW_CR": None, "MISSING": True})])
    pg.to_parquet(HERE / "fundamentals_pages.parquet")
    print(f"pages {len(files)}, missing {len(missing)}, annual rows {len(df)}, "
          f"pages with no annual table {int((pg['ANNUAL_COLUMNS'] == 0).sum())}")
    if len(df):
        cov = df.notna().mean().round(3)
        print("field coverage:", cov.to_dict())


if __name__ == "__main__":
    if len(sys.argv) > 1:                            # quick check on one saved page: parse_fundamentals.py file.html
        p = Path(sys.argv[1])
        raw = p.read_bytes()
        html = (gzip.decompress(raw) if p.suffix == ".gz" else raw).decode("utf-8", errors="ignore")
        recs, mcap = parse(p.stem, html)
        print("mcap now (Cr):", mcap)
        print(pd.DataFrame(recs).drop(columns=["SYMBOL"]).to_string())
    else:
        main()
