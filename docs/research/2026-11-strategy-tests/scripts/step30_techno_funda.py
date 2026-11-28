"""Chart setups + fundamentals ("techno-funda") test (scratch). Rules: PREREGISTRATION.md, fixed before any result.

    python techno_funda.py            # everything (needs gate.parquet from build_gate.py)
    python techno_funda.py --no-gate  # chart setups without the fundamentals overlay only
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CA = HERE / "cache"
S29 = HERE.parent / "step29"
COST, SLOTS, START = 0.0035, 20, "2018-01-01"
NO_GATE = "--no-gate" in sys.argv
WITH_ETFS = "--with-etfs" in sys.argv          # reproduce the first (uncorrected) run
ETFS = set() if WITH_ETFS else set((HERE / "etf_symbols_final.txt").read_text().split())

O, H, L, C, TV, RC = (pd.read_parquet(CA / f"{k}.parquet") for k in
                      ("OPEN", "HIGH", "LOW", "CLOSE", "TRADED_VALUE", "RAW_CLOSE"))
n5 = pd.read_parquet(CA / "NIFTY500.parquet")["NIFTY500"]
days, syms = C.index, C.columns
col = {s: k for k, s in enumerate(syms)}
pos = {d: i for i, d in enumerate(days)}
end = min(days[-1], n5.dropna().index[-1])
d0 = days[days >= pd.Timestamp(START)]
rebal = [t for t in pd.Series(d0, index=d0).groupby([d0.year, d0.month]).max().tolist() if t < end]
liq = TV.rolling(63, min_periods=40).median()
hist = C.notna().rolling(252, min_periods=1).sum()


def members_at(t, top):
    ok = (RC.loc[t] >= 20) & (hist.loc[t] >= 240) & C.loc[t].notna() & liq.loc[t].notna()
    ok &= ~C.columns.isin(list(ETFS))                     # Amendment 1: ETFs are not stocks
    return liq.loc[t][ok].nlargest(top).index


MEMBERS = {top: {t: members_at(t, top) for t in rebal} for top in (200, 500)}


def daily_mask(per_rebal):
    """per_rebal: rebalance date -> symbols; each set applies to the sessions after it up to the next rebalance."""
    m = np.zeros(C.shape, dtype=bool)
    for j, t in enumerate(rebal):
        a = pos[t] + 1
        b = pos[rebal[j + 1]] + 1 if j + 1 < len(rebal) else pos[end] + 1
        idx = [col[s] for s in per_rebal[t] if s in col]
        if idx:
            m[a:b, idx] = True
    return m


MEM = {top: daily_mask(MEMBERS[top]) for top in (200, 500)}

# ---------------- indicators (adjusted prices) ----------------
sma = {n: C.rolling(n, min_periods=n).mean() for n in (5, 50, 150, 200)}
s200_21 = sma[200].shift(21)
prior_hi251 = C.shift(1).rolling(251, min_periods=240).max()
hi252 = C.rolling(252, min_periods=240).max()
lo252 = C.rolling(252, min_periods=240).min()
hi55 = C.shift(1).rolling(55, min_periods=55).max()
hi20 = C.shift(1).rolling(20, min_periods=20).max()
lo20 = C.shift(1).rolling(20, min_periods=20).min()
tv50 = TV.shift(1).rolling(50, min_periods=40).mean()
pc = C.shift(1)
tr = pd.DataFrame(np.fmax(np.fmax((H - L).values, (H - pc).abs().values), (L - pc).abs().values), index=days, columns=syms)
ATR = tr.rolling(20, min_periods=20).mean()
dlt = C.diff()
au = dlt.clip(lower=0).ewm(alpha=0.5, adjust=False, min_periods=2).mean()
ad = (-dlt).clip(lower=0).ewm(alpha=0.5, adjust=False, min_periods=2).mean()
rsi2 = 100 - 100 / (1 + au / ad)
RS = 0.4 * C / C.shift(63) + 0.2 * C / C.shift(126) + 0.2 * C / C.shift(189) + 0.2 * C / C.shift(252)


def template(top):
    rs_pct = RS.where(MEM[top]).rank(axis=1, pct=True)
    return ((C > sma[150]) & (C > sma[200]) & (sma[150] > sma[200]) & (sma[200] > s200_21) & (sma[50] > sma[150])
            & (sma[50] > sma[200]) & (C > sma[50]) & (C >= 1.3 * lo252) & (C >= 0.75 * hi252) & (rs_pct >= 0.70))


SETUPS = ["S1_BREAKOUT_52W", "S2_TREND_TEMPLATE", "S3_DONCHIAN_55_20", "S4_PULLBACK_RSI2", "S5_GOLDEN_CROSS"]
SIG = {}
for top in (200, 500):
    SIG[("S1_BREAKOUT_52W", top)] = ((C > prior_hi251) & (TV >= 1.5 * tv50)).values
    SIG[("S2_TREND_TEMPLATE", top)] = (template(top) & (C > hi20)).values
    SIG[("S3_DONCHIAN_55_20", top)] = (C > hi55).values
    SIG[("S4_PULLBACK_RSI2", top)] = ((C > sma[200]) & (rsi2 < 10)).values
    SIG[("S5_GOLDEN_CROSS", top)] = ((sma[50] > sma[200]) & (sma[50].shift(1) <= sma[200].shift(1))).values
EXIT = {"S1_BREAKOUT_52W": (C < sma[50]).values, "S2_TREND_TEMPLATE": (C < sma[50]).values,
        "S3_DONCHIAN_55_20": (C < lo20).values, "S4_PULLBACK_RSI2": (C > sma[5]).values,
        "S5_GOLDEN_CROSS": (sma[50] < sma[200]).values}
STOPK = {"S1_BREAKOUT_52W": "pct8", "S2_TREND_TEMPLATE": "pct8", "S3_DONCHIAN_55_20": "atr2",
         "S4_PULLBACK_RSI2": None, "S5_GOLDEN_CROSS": None}
Ov, Lv, Cv, ATRv, RSv = O.values, L.values, C.values, ATR.values, RS.values

# ---------------- fundamentals gate (point-in-time, from build_gate.py) ----------------
GATE, GATE_D = None, None
if not NO_GATE:
    g = pd.read_parquet(HERE / "gate.parquet")
    g["REBAL"] = pd.to_datetime(g["REBAL"])
    GATE = {t: set(g.loc[(g["REBAL"] == t) & g["PASS"], "SYMBOL"]) for t in rebal}
    GATE_D = daily_mask({t: list(GATE[t]) for t in rebal})


def simulate(setup, gated=False, top=500, slots=SLOTS, cost=COST, drop=frozenset()):
    sig = SIG[(setup, top)] & MEM[top]
    if gated:
        sig = sig & GATE_D
    ex, kind = EXIT[setup], STOPK[setup]
    i_start, i_end = pos[rebal[0]] + 1, pos[end]
    cash, last_eq, posn, pend = 1.0, 1.0, {}, []
    eq, expo, trades, traded = {}, {}, [], 0.0

    def close(s, px, i, why):
        nonlocal cash, traded
        p = posn.pop(s)
        if (s, p["i0"]) in drop:
            px = p["px0"]
        cash += p["sh"] * px * (1 - cost)
        traded += p["sh"] * px
        trades.append({"symbol": syms[s], "entry_date": days[p["i0"]], "exit_date": days[i], "entry_px": p["px0"],
                       "exit_px": px, "ret": px * (1 - cost) / (p["px0"] * (1 + cost)) - 1,
                       "pnl": p["sh"] * (px * (1 - cost) - p["px0"] * (1 + cost)), "days": i - p["i0"],
                       "reason": why, "key": (s, p["i0"])})

    for i in range(i_start, i_end + 1):
        for s in list(posn):                                   # 1. exits at the open
            p, o = posn[s], Ov[i, s]
            if p["exit"]:
                px = o if np.isfinite(o) else Cv[i, s]
                if np.isfinite(px):
                    close(s, px, i, "rule")
            elif p["stop"] is not None and np.isfinite(o) and o <= p["stop"]:
                close(s, o, i, "stop")
        if pend:                                               # 2. entries at the open
            free = slots - len(posn)
            for s in pend:
                if free <= 0:
                    break
                if s in posn:
                    continue
                o = Ov[i, s]
                if not np.isfinite(o) or o <= 0:
                    continue
                alloc = min(last_eq / slots, cash / (1 + cost))
                if alloc < 0.01 * last_eq:
                    break
                cash -= alloc * (1 + cost)
                traded += alloc
                stop = None
                if kind == "pct8":
                    stop = o * 0.92
                elif kind == "atr2" and np.isfinite(ATRv[i - 1, s]):
                    stop = o - 2 * ATRv[i - 1, s]
                posn[s] = {"sh": alloc / o, "px0": o, "i0": i, "stop": stop, "exit": False, "last": o, "miss": 0}
                free -= 1
            pend = []
        for s in list(posn):                                   # 3. stops during the session
            p = posn[s]
            if p["stop"] is None or p["exit"]:
                continue
            lo = Lv[i, s] if np.isfinite(Lv[i, s]) else Cv[i, s]
            if np.isfinite(lo) and lo <= p["stop"]:
                close(s, p["stop"], i, "stop")
        val = 0.0                                              # 4. mark at the close
        for s in list(posn):
            p = posn[s]
            c = Cv[i, s]
            if np.isfinite(c):
                p["last"], p["miss"] = c, 0
            else:
                p["miss"] += 1
                if p["miss"] >= 10:
                    close(s, p["last"], i, "no_price")
                    continue
            val += p["sh"] * (p["px0"] if (s, p["i0"]) in drop else p["last"])
        last_eq = cash + val
        eq[days[i]], expo[days[i]] = last_eq, val / last_eq if last_eq > 0 else 0.0
        for s, p in posn.items():                              # 5. rule exits decided at the close
            if ex[i, s]:
                p["exit"] = True
        cand = [s for s in np.flatnonzero(sig[i]) if s not in posn]   # 6. tomorrow's entries
        if cand:
            r = np.nan_to_num(RSv[i, cand], nan=-np.inf)
            pend = [cand[k] for k in np.argsort(-r, kind="stable")]
    return pd.Series(eq), pd.Series(expo), pd.DataFrame(trades), traded


# ---------------- monthly engine (step29 bakeoff.py / checks.py, plus the optional gate) ----------------
ret = C.pct_change(fill_method=None)
vol90 = ret.rolling(90, min_periods=60).std() * np.sqrt(252)
vol252 = ret.rolling(252, min_periods=200).std() * np.sqrt(252)
m3_1, m6_1, m12_1 = (C.shift(21) / C.shift(k) - 1 for k in (63, 126, 252))
pct = lambda s: s.rank(pct=True)  # noqa: E731
zs = lambda s: (s - s.mean()) / s.std()  # noqa: E731


def mscore(k, t, elig):
    if k == "V5M":
        return (0.625 * (pct(m3_1.loc[t, elig]) + pct(m6_1.loc[t, elig])) / 2 + 0.375 * (1 - pct(vol90.loc[t, elig]))).dropna()
    if k == "MOM12":                                          # Amendment 2
        return m12_1.loc[t, elig].dropna()
    v = vol252.loc[t, elig]
    return ((zs(m6_1.loc[t, elig] / v) + zs(m12_1.loc[t, elig] / v)) / 2).dropna()


def monthly(k, gated=False, top=500, n=20, cost=COST, drop=frozenset()):
    buf, held, w, val, curve, log, traded = 2 * n, [], pd.Series(dtype=float), 1.0, {}, [], 0.0
    for j, t in enumerate(rebal):
        i = pos[t]
        nxt = rebal[j + 1] if j + 1 < len(rebal) else end
        stop_i = min(pos[nxt] + 1, pos[end]) if nxt != end else pos[end]
        path = days[i + 1: stop_i + 1]
        elig = MEMBERS[top][t]
        if gated:
            elig = pd.Index([s for s in elig if s in GATE[t]])
        sc = mscore(k, t, elig)
        rank = sc.rank(ascending=False)
        keep = [s for s in held if s in rank.index and rank[s] <= buf]
        names = keep + [s for s in sc.sort_values(ascending=False).index if s not in keep][:max(n - len(keep), 0)]
        tgt = pd.Series(1 / len(names), index=names)
        idx = tgt.index.union(w.index)
        tv = (tgt.reindex(idx, fill_value=0) - w.reindex(idx, fill_value=0)).abs().sum()
        val *= 1 - cost * tv
        traded += tv / 2
        held = names
        px = C.loc[path, names].ffill()
        rel = px / px.iloc[0]
        for s in names:
            if (str(t.date()), s) in drop:
                rel[s] = 1.0
        for s in names:
            log.append({"rebalance": str(t.date()), "symbol": s, "ret": float(rel[s].iloc[-1] - 1)})
        port = (rel * tgt.values).sum(axis=1)
        for d, v in port.items():
            curve[d] = val * v
        last = rel.iloc[-1] * tgt.values
        val *= port.iloc[-1]
        w = last / port.iloc[-1]
    s = pd.Series(curve).sort_index()
    return s[~s.index.duplicated(keep="last")], pd.DataFrame(log), traded


# ---------------- statistics (same definitions as step29) ----------------
def equal_weight(top=500, cost=COST):
    """EW500 as in step29: every universe member, equal weight, monthly, costs on traded weight."""
    w, val, curve = pd.Series(dtype=float), 1.0, {}
    for j, t in enumerate(rebal):
        i = pos[t]
        nxt = rebal[j + 1] if j + 1 < len(rebal) else end
        stop_i = min(pos[nxt] + 1, pos[end]) if nxt != end else pos[end]
        path = days[i + 1: stop_i + 1]
        names = list(MEMBERS[top][t])
        tgt = pd.Series(1 / len(names), index=names)
        idx = tgt.index.union(w.index)
        val *= 1 - cost * (tgt.reindex(idx, fill_value=0) - w.reindex(idx, fill_value=0)).abs().sum()
        px = C.loc[path, names].ffill()
        rel = px / px.iloc[0]
        port = (rel * tgt.values).sum(axis=1)
        for d, v in port.items():
            curve[d] = val * v
        last = rel.iloc[-1] * tgt.values
        val *= port.iloc[-1]
        w = last / port.iloc[-1]
    s = pd.Series(curve).sort_index()
    return s[~s.index.duplicated(keep="last")]


base = pd.read_csv(S29 / "equity_curves.csv", index_col=0, parse_dates=True)
NI = base["NIFTY500"]
EW = base["EW500"] if WITH_ETFS else equal_weight()
PERIODS = {"design 2018-2021": ("2018-01-01", "2021-12-31"), "holdout 2022-2026": ("2022-01-01", str(end.date())),
           "full": ("2018-01-01", str(end.date())), "paper period 15 Jun 2026-": ("2026-06-15", str(end.date()))}


def stats(s):
    s = s.dropna()
    b, bw = NI.reindex(s.index).ffill(), EW.reindex(s.index).ffill()
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    cg = (s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1
    cb = (b.iloc[-1] / b.iloc[0]) ** (1 / yrs) - 1
    cw = (bw.iloc[-1] / bw.iloc[0]) ** (1 / yrs) - 1
    r = s.pct_change().dropna()
    ms, mb = s.resample("ME").last().pct_change().dropna(), b.resample("ME").last().pct_change().dropna()
    ex = (ms - mb).dropna()
    return {"cagr": round(cg * 100, 1), "vol": round(r.std() * np.sqrt(252) * 100, 1),
            "maxdd": round(((s / s.cummax()) - 1).min() * 100, 1),
            "excess_vs_nifty500": round((cg - cb) * 100, 1), "excess_vs_ew500": round((cg - cw) * 100, 1),
            "t_monthly_excess": round(ex.mean() / ex.std() * np.sqrt(len(ex)), 2) if ex.std() > 0 else None,
            "hit_rate": round((ex > 0).mean() * 100)}


def period_stats(curve):
    out = {}
    for p, (a, z) in PERIODS.items():
        sub = curve.loc[a:z]
        out[p] = stats(sub) if len(sub) > 20 else None
    return out


def qualifies(ps):
    nd = {p: stats(NI.loc[a:z])["maxdd"] for p, (a, z) in PERIODS.items() if p.startswith(("design", "holdout"))}
    return all(ps[p] and ps[p]["excess_vs_nifty500"] > 0 and ps[p]["excess_vs_ew500"] > 0 and ps[p]["maxdd"] >= nd[p] - 10
               for p in nd)


def trade_stats(tr):
    if tr is None or not len(tr):
        return {"trades": 0}
    w, l_ = tr[tr["pnl"] > 0], tr[tr["pnl"] <= 0]
    return {"trades": int(len(tr)), "win_rate": round(len(w) / len(tr) * 100, 1),
            "avg_win_pct": round(w["ret"].mean() * 100, 1) if len(w) else None,
            "avg_loss_pct": round(l_["ret"].mean() * 100, 1) if len(l_) else None,
            "profit_factor": round(w["pnl"].sum() / -l_["pnl"].sum(), 2) if len(l_) and l_["pnl"].sum() < 0 else None,
            "avg_days": round(tr["days"].mean(), 1), "stop_exits_pct": round((tr["reason"] == "stop").mean() * 100, 1)}


def yearly(curve):
    y = curve.resample("YE").last()
    first = curve.iloc[0]
    out = y.pct_change()
    out.iloc[0] = y.iloc[0] / first - 1
    return {str(d.year): round(v * 100, 1) for d, v in out.items()}


def main():
    res, curves, yrs_total = {}, {}, (pd.Timestamp(end) - days[pos[rebal[0]] + 1]).days / 365.25
    variants = [(s, False) for s in SETUPS] + ([] if NO_GATE else [(s, True) for s in SETUPS])
    examples = {}
    for setup, gated in variants:
        name = setup + ("+QUALITY" if gated else "")
        eqc, expo, tr, traded = simulate(setup, gated)
        curves[name] = eqc
        tr.drop(columns=["key"]).to_csv(HERE / f"trades_{name}{'_withetfs' if WITH_ETFS else ''}.csv", index=False)
        ho = tr[tr["exit_date"] >= pd.Timestamp("2022-01-01")]
        res[name] = {"periods": period_stats(eqc), "qualifies": None, "trades_full": trade_stats(tr),
                     "trades_holdout": trade_stats(ho), "avg_invested_pct": round(expo.mean() * 100),
                     "turnover_pct_yr": round(traded / 2 / eqc.mean() / yrs_total * 100), "yearly": yearly(eqc)}
        res[name]["qualifies"] = qualifies(res[name]["periods"])
        rob = {}
        top10 = frozenset(tr.nlargest(10, "pnl")["key"]) if len(tr) else frozenset()
        for label, kw in (("1% cost per side", {"cost": 0.01}), ("top 200 universe", {"top": 200}),
                          ("30 slots", {"slots": 30}), ("10 largest trades removed", {"drop": top10})):
            c2 = simulate(setup, gated, **kw)[0]
            ps = period_stats(c2)
            rob[label] = {"design": ps["design 2018-2021"]["cagr"], "holdout": ps["holdout 2022-2026"]["cagr"],
                          "dd_holdout": ps["holdout 2022-2026"]["maxdd"]}
        res[name]["robustness"] = rob
        if not gated and len(ho):
            done = ho.sort_values("exit_date")
            wins, losses = done[done["pnl"] > 0], done[done["pnl"] <= 0]
            examples[setup] = {"win": wins.iloc[-1].drop("key").to_dict() if len(wins) else None,
                               "loss": losses.iloc[-1].drop("key").to_dict() if len(losses) else None}
        print(f"{name:32s} full {res[name]['periods']['full']['cagr']:6.1f}%  design "
              f"{res[name]['periods']['design 2018-2021']['cagr']:6.1f}%  holdout "
              f"{res[name]['periods']['holdout 2022-2026']['cagr']:6.1f}%  dd(h) "
              f"{res[name]['periods']['holdout 2022-2026']['maxdd']:6.1f}  trades {res[name]['trades_full']['trades']}"
              f"  win {res[name]['trades_full'].get('win_rate')}%  invested {res[name]['avg_invested_pct']}%", flush=True)
    if not NO_GATE:
        for k in ("RAMOM", "V5M", "MOM12"):
            for gated in (False, True):
                name = k + ("+QUALITY" if gated else "")
                cv, lg, traded = monthly(k, gated)
                curves[name] = cv
                res[name] = {"periods": period_stats(cv), "turnover_pct_yr": round(traded / yrs_total * 100),
                             "yearly": yearly(cv)}
                res[name]["qualifies"] = qualifies(res[name]["periods"])
                top10 = lg.nlargest(10, "ret")
                drop = frozenset(zip(top10["rebalance"], top10["symbol"]))
                rob = {}
                for label, kw in (("1% cost per side", {"cost": 0.01}), ("top 200 universe", {"top": 200}),
                                  ("30 names", {"n": 30}), ("10 largest position-months removed", {"drop": drop})):
                    ps = period_stats(monthly(k, gated, **kw)[0])
                    rob[label] = {"design": ps["design 2018-2021"]["cagr"], "holdout": ps["holdout 2022-2026"]["cagr"],
                                  "dd_holdout": ps["holdout 2022-2026"]["maxdd"]}
                res[name]["robustness"] = rob
                print(f"{name:32s} full {res[name]['periods']['full']['cagr']:6.1f}%  design "
                      f"{res[name]['periods']['design 2018-2021']['cagr']:6.1f}%  holdout "
                      f"{res[name]['periods']['holdout 2022-2026']['cagr']:6.1f}%  dd(h) "
                      f"{res[name]['periods']['holdout 2022-2026']['maxdd']:6.1f}", flush=True)
    res["_baselines"] = {"NIFTY500": period_stats(NI), "EW500": period_stats(EW),
                         "yearly": {"NIFTY500": yearly(NI.loc[days[pos[rebal[0]] + 1]:]),
                                    "EW500": yearly(EW.loc[days[pos[rebal[0]] + 1]:])}}
    res["_end"] = str(end.date())
    tag = ("_nogate" if NO_GATE else "") + ("_withetfs" if WITH_ETFS else "")
    (HERE / f"results{tag}.json").write_text(json.dumps(res, indent=2, default=str))
    (HERE / f"examples{tag}.json").write_text(json.dumps(examples, indent=2, default=str))
    pd.DataFrame(curves).sort_index().to_csv(HERE / f"equity{tag}.csv")


if __name__ == "__main__":
    main()
