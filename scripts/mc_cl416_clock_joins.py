r"""CL-416's gate: the sizer's and the seam repair's date joins through the clock reader.

F14, fault CL-416 (RULED by Hussain, "yes", ledger addendum 967). Pre-registration
`artifacts/mc_cl416_clock_joins/preregistration.md`, written before this gate and
before the build; its SHA-1 (LF bytes) is the first token of `prereg_sha1.txt`, and
the gate refuses on a mismatch.

Every world is a synthetic cache in a temporary folder that the SHIPPED readers
read (`testing/capital_framework.instrument_risk`, `series/seam_repair.repair`,
both through `series/series_clock`). The oracle is re-implemented here, on the
PLANTED design (which stamp means which trading day, which quarter is checked),
never by calling the code under test.

    py -3.14 scripts/mc_cl416_clock_joins.py [--seeds 1] [--worlds 20] [--out DIR] [--no-live]
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
import types
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.series import seam_repair as SR             # noqa: E402
from adaptive_apex.series import series_clock as SC            # noqa: E402
from adaptive_apex.testing import capital_framework as CF      # noqa: E402

FOLDER = REPO / "artifacts" / "mc_cl416_clock_joins"
PREREG = FOLDER / "preregistration.md"
SEEDS = (20261028, 416, 4160)
WORLDS = 20
START = dt.date(2016, 1, 4)                                    # a Monday
YEARS = 10
COVER_YEARS = 3
SIGMA_H = 0.004
AS_OF_PAD = 0
E_MEMBERS = ("EONE.US", "ETWO.US")
UNMEASURED = "UONE.US"
X1, LEG_A, LEG_B = "AAABBB.FOREX", "AAAUSD.FOREX", "BBBUSD.FOREX"
X2 = "CCCDDD.FOREX"
PLANTS = ("stamp_unchecked", "allmember", "closes", "seam_stamps")
R24 = {
    "red": ["P-stamp_unchecked: a held date read on its stamp breaks I2",
            "P-allmember: the all-member intersection breaks I1/I3",
            "P-closes: aligned closes break the chain, I1",
            "P-seam_stamps: the triangulation on stamps breaks I6"],
    "twin": "PLANT None: GREEN on every registered seed",
}


# ------------------------------------------------------------------ the world

def _cal():
    from adaptive_apex.data_vendors.bar_completeness import EQUITY_SUFFIX_VENUE
    from adaptive_apex.runtime.session_calendar import build_default_session_calendar
    return build_default_session_calendar().for_venue(EQUITY_SUFFIX_VENUE[".US"])


def _weekdays(lo: dt.date, hi: dt.date):
    d = lo
    while d <= hi:
        if d.weekday() < 5:
            yield d
        d += dt.timedelta(days=1)


def _quarter_start(d: dt.date) -> dt.date:
    return dt.date(d.year, 3 * ((d.month - 1) // 3) + 1, 1)


def _add_quarters(d: dt.date, n: int) -> dt.date:
    m = d.month - 1 + 3 * n
    return dt.date(d.year + m // 12, m % 12 + 1, 1)


class World:
    """One planted world: latent hourly log prices, the files, and the design."""

    def __init__(self, seed: int, w: int, folder: Path):
        rng = np.random.default_rng([seed, w])
        self.folder = folder
        # the last day of a quarter (amendment 2: a 2-day last quarter is
        # UNMEASURED by the reader's floor, which the design had called checked)
        self.end = _quarter_start(START + dt.timedelta(days=int(365.25 * YEARS))) - dt.timedelta(days=1)
        self.cover = _quarter_start(self.end - dt.timedelta(days=int(365.25 * COVER_YEARS)))
        q_lo = _add_quarters(self.cover, 4)
        q = _add_quarters(q_lo, int(rng.integers(0, 4)))
        self.break_day = q + dt.timedelta(days=int(rng.integers(30, 61)))
        self.as_of = self.end.isoformat()
        h0 = dt.datetime.combine(START, dt.time(0), dt.timezone.utc)
        self.h0 = h0
        n_h = int((dt.datetime.combine(self.end + dt.timedelta(days=2), dt.time(0),
                                       dt.timezone.utc) - h0).total_seconds() // 3600)
        hours = [h0 + dt.timedelta(hours=i) for i in range(n_h)]
        live = np.array([h.weekday() < 5 for h in hours], dtype=float)
        f = rng.standard_normal(n_h) * SIGMA_H * live
        names = list(E_MEMBERS) + [UNMEASURED, LEG_A, LEG_B, X2]
        self.beta = {}
        lat = {}
        for s in names:
            b = float(rng.uniform(0.3, 0.9))
            if s == LEG_B:                    # amendment 2: X1 ~ leg A's loading
                b = float(rng.uniform(0.0, 0.2))
            elif s.endswith(".FOREX") and rng.random() < 0.5:
                b = -b
            self.beta[s] = b
            e = rng.standard_normal(n_h) * SIGMA_H * live
            lat[s] = np.concatenate([[0.0], np.cumsum(b * f + math.sqrt(1 - b * b) * e)])
        lat[X1] = lat[LEG_A] - lat[LEG_B]
        self.lat = lat
        self.cal = _cal()
        self.days = {}            # symbol -> [trading days]
        self.closes = {}          # symbol -> {trading day: close}
        self.stamp = {}           # symbol -> {stamp: trading day}
        self.seam_plants = {}

    def at(self, s: str, t: dt.datetime) -> float:
        i = int((t - self.h0).total_seconds() // 3600)
        return float(math.exp(self.lat[s][i]) * 100.0)

    def close_time(self, s: str, d: dt.date):
        if s.endswith(".FOREX"):
            from adaptive_apex.series import fx_day
            return fx_day.day_end_utc(d)
        return self.cal.bar_close_utc(d)

    def build(self) -> None:
        cache = self.folder
        cache.mkdir(parents=True, exist_ok=True)
        for s in list(self.lat):
            days, closes = [], {}
            for d in _weekdays(START, self.end):
                t = self.close_time(s, d)
                if t is None:
                    continue
                days.append(d.isoformat())
                closes[d.isoformat()] = self.at(s, t)
            self.days[s], self.closes[s] = days, closes
            st = {}
            for d in days:
                dd_ = dt.date.fromisoformat(d)
                late = s == X1 and dd_ < self.break_day
                st[(dd_ + dt.timedelta(days=1)).isoformat() if late else d] = d
            self.stamp[s] = st
            self._write_daily(s, {k: closes[v] for k, v in st.items()})
            if s != UNMEASURED:
                self._write_1h(s)

    def _stem(self, s: str) -> str:
        return s.replace(".", "_")

    def _write_daily(self, s: str, rows: dict) -> None:
        p = self.folder / f"{self._stem(s)}_daily.csv"
        p.write_text("date,value\n" + "".join(f"{k},{rows[k]:.10f}\n" for k in sorted(rows)),
                     encoding="utf-8")

    def _write_1h(self, s: str) -> None:
        lines = []
        for d in _weekdays(self.cover, self.end):
            if s.endswith(".FOREX"):
                hs = [dt.datetime.combine(d, dt.time(h), dt.timezone.utc) for h in range(24)]
            else:
                t = self.close_time(s, d)
                if t is None:
                    continue
                hs = [t - dt.timedelta(hours=k) for k in range(7, 0, -1)]
            for h in hs:
                lines.append(f"{h:%Y-%m-%d %H:%M},{self.at(s, h + dt.timedelta(hours=1)):.10f}\n")
        (self.folder / f"{self._stem(s)}_1h.csv").write_text("date,value\n" + "".join(lines),
                                                             encoding="utf-8")

    # ------------------------------------------------------------ the design
    def checked_quarter(self, s: str, q: str) -> bool:
        """The planted design's answer: is quarter `q` of `s`'s STAMPS checked?"""
        if s == UNMEASURED:
            return False
        qs = SC.quarter_of(self.cover.isoformat())
        if q < qs:
            return False
        if s == X1 and q == SC.quarter_of(self.break_day.isoformat()):
            return False
        return True


# ---------------------------------------------------------------- the oracle

def oracle_member(w: World, s: str, rows: dict) -> dict:
    """The member's returns on TRUE trading days from the rows the sizer read
    (stamp -> trading day by the PLANTED map), usable where the stamp's quarter
    is checked by design; held stamps are the rest."""
    st = w.stamp[s]
    ks = sorted(rows)
    ret, held = {}, []
    for k0, k1 in zip(ks, ks[1:]):
        r = rows[k1] / rows[k0] - 1.0
        if w.checked_quarter(s, SC.quarter_of(k1)):
            ret[st[k1]] = r
        else:
            held.append(k1)
    return {"returns": ret, "held": sorted(held)}


def _between(h, p, k):
    return bisect.bisect_right(h, p) < bisect.bisect_right(h, k)


def _comp(ret):
    days = sorted(ret)
    cum, g = {}, 1.0
    for k in days:
        g *= 1.0 + ret[k]
        cum[k] = g
    return days, cum


def oracle_pair(a, b):
    common = sorted(k for k in set(a["returns"]) & set(b["returns"])
                    if dt.date.fromisoformat(k).weekday() < 5)
    _, ca = _comp(a["returns"])
    _, cb = _comp(b["returns"])
    out = []
    for p, k in zip(common, common[1:]):
        if _between(a["held"], p, k) or _between(b["held"], p, k):
            continue
        out.append((k, ca[k] / ca[p] - 1.0, cb[k] / cb[p] - 1.0))
    return out


def oracle_stress(members):
    per = {}
    for m in members.values():
        days, cum = _comp(m["returns"])
        wd = [k for k in days if dt.date.fromisoformat(k).weekday() < 5]
        for p, k in zip(wd, wd[1:]):
            if _between(m["held"], p, k):
                continue
            per.setdefault(k, []).append(cum[k] / cum[p] - 1.0)
    ew = {k: sum(v) / len(v) for k, v in per.items() if len(v) >= 2}
    thr = float(np.quantile(np.array(list(ew.values())), CF.STRESS_FRACTION)) if ew else 0
    return {k for k, v in ew.items() if v <= thr}


def oracle_corr(rows, stress):
    if len(rows) < 60:
        return None
    x = np.array([[a, b] for _, a, b in rows])
    c_all = float(np.corrcoef(x.T)[0][1])
    st = np.array([[a, b] for k, a, b in rows if k in stress])
    c_st = float(np.corrcoef(st.T)[0][1]) if len(st) >= 3 else float("nan")
    v = c_all if not math.isfinite(c_st) else max(c_all, c_st)
    return round(v, 6)


# ------------------------------------------------------------------- a world

#: amendment 4 (2026-10-29): I7's "HEAD's code" is the code BEFORE the build. Read
#: at HEAD it was that only until the build landed; at the fold's close HEAD carries
#: the build, whose default policy is "reader", and I7 read false on every seed. It
#: is pinned to the build commit's parent (94c962f5^), present in every export that
#: carries the history.
REVERT_BASE = "8b3c5e4cf46840e7448cc8ffabdb38b54c11f16d"


def _load_head(module: str):
    """The module as committed before the build (`REVERT_BASE`), for I7 (the revert
    reproduces it)."""
    rel = module.replace(".", "/") + ".py"
    from adaptive_apex.governance import git_env
    src = subprocess.run(["git", "-C", str(REPO), "show", f"{REVERT_BASE}:{rel}"],
                         capture_output=True, text=True, encoding="utf-8", check=True,
                         env=git_env.scrubbed()).stdout
    mod = types.ModuleType(module + "_head")
    mod.__file__ = str(REPO / rel)
    sys.modules[mod.__name__] = mod                          # dataclasses read it
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def run_world(seed: int, w_i: int, base: Path, heads) -> dict:
    folder = base / f"w{w_i}"
    w = World(seed, w_i, folder)
    w.build()
    SC._MEMO.clear()
    CF.CACHE = folder
    insts = list(E_MEMBERS) + [UNMEASURED, X1, X2]
    out = {"break_day": w.break_day.isoformat(), "beta": w.beta}
    CF.RISK_JOIN_POLICY = "reader"
    rd = CF.instrument_risk(insts, w.as_of)
    lo = rd["window"][0]
    ser = {s: {k: v for k, v in CF._series(s, w.as_of).items() if k >= lo} for s in insts}
    _, join, det = CF._corr_reader({s: ser[s] for s in insts if s in rd["vol_annual"]},
                                   detail=True)
    CF.RISK_JOIN_POLICY = "stamped"
    st = CF.instrument_risk(insts, w.as_of)
    CF.RISK_JOIN_POLICY = "reader"
    # the oracle
    om = {s: oracle_member(w, s, ser[s]) for s in insts}
    ostress = oracle_stress(om)
    i1_ok, i1_n, i2_bad, i5 = 0, 0, 0, []
    names = sorted(insts)
    inv = {m: {d: s_ for s_, d in w.stamp[m].items()} for m in insts}
    pair_rows = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            orow = oracle_pair(om[a], om[b])
            pair_rows[(a, b)] = orow
            ov = oracle_corr(orow, ostress)
            got = rd["corr"].get((a, b))
            i1_n += 1
            if (ov is None and got is None) or (ov is not None and got is not None
                                                and abs(ov - got) <= 1e-9):
                i1_ok += 1
            else:
                out.setdefault("i1_miss", []).append([a, b, ov, got])
            for k, _, _ in det["rows"].get((a, b), []):
                # a pair date is a TRADING day; its stamp must be in a checked
                # quarter of both members (a day late member: stamp = day + 1)
                for m in (a, b):
                    sk = inv[m].get(k)
                    if sk is None or not w.checked_quarter(m, SC.quarter_of(sk)):
                        i2_bad += 1
            if X1 in (a, b) and ov is not None:
                tv = ov
                if abs(tv) >= 0.4:
                    sv = st["corr"].get((a, b))
                    i5.append(sv is not None and abs(sv - tv) > 0.2)
    e1, e2 = E_MEMBERS
    checked_overlap = len(oracle_pair(om[e1], om[e2]))
    i3 = join["pairs"].get(f"{e1}|{e2}", {}).get("n", 0) >= checked_overlap > 0
    i4 = (all((UNMEASURED, o) not in rd["corr"] for o in insts)
          and abs(rd["vol_annual"][UNMEASURED] - st["vol_annual"][UNMEASURED]) <= 1e-12
          and abs(rd["worst_day"][UNMEASURED] - st["worst_day"][UNMEASURED]) <= 1e-12)
    # I6: the seam, planted INTO the file the reader reads
    i6 = seam_case(w, folder, checked=True) and not seam_case(w, folder, checked=False)
    # I7: the revert reproduces the code before the build (REVERT_BASE)
    i7 = True
    if heads is not None:
        cf_h, sr_h = heads
        cf_h.CACHE = folder
        CF.RISK_JOIN_POLICY = "stamped"
        i7 = CF.instrument_risk(insts, w.as_of) == cf_h.instrument_risk(insts, w.as_of)
        SR.FX_JOIN_POLICY = "stamped"
        for chk in (True, False):
            a_ = seam_case(w, folder, checked=chk, module=SR, result=True)
            b_ = seam_case(w, folder, checked=chk, module=sr_h, result=True)
            i7 &= (a_.verdict, a_.used, a_.series) == (b_.verdict, b_.used, b_.series)
        SR.FX_JOIN_POLICY = "reader"
        CF.RISK_JOIN_POLICY = "reader"
    out.update({"i1": [i1_ok, i1_n], "i2_bad": i2_bad, "i3": i3,
                "i3_n": [join["pairs"].get(f"{e1}|{e2}", {}).get("n"), checked_overlap],
                "i4": i4, "i5": i5, "i6": i6, "i7": i7,
                "x1_tally": join["members"].get(X1, {}).get("tally")})
    return out


def seam_case(w: World, folder: Path, *, checked: bool, module=None, result=False):
    """Plant a x1000 vendor unit error on an X1 bar — inside a checked day-late
    quarter (`checked`) or before the 1h window — into a COPY of the cache, and
    run step 3 on it. True when REPAIRED by fx_triangulation with the repaired
    series a constant multiple of the clean one (relative 1e-9)."""
    module = module or SR
    cp = folder.parent / (folder.name + ("_seamc" if checked else "_seamu"))
    if cp.exists():
        shutil.rmtree(cp)
    shutil.copytree(folder, cp)
    p = cp / "AAABBB_FOREX_daily.csv"
    rows = [(ln.split(",")[0], float(ln.split(",")[1]))
            for ln in p.read_text(encoding="utf-8").splitlines()[1:]]
    if checked:
        lo, hi = w.cover + dt.timedelta(days=100), w.break_day - dt.timedelta(days=150)
    else:
        lo, hi = START + dt.timedelta(days=400), w.cover - dt.timedelta(days=200)
    cand = [i for i, (k, _) in enumerate(rows)
            if lo.isoformat() <= k <= hi.isoformat() and dt.date.fromisoformat(k).weekday() in (1, 2, 3)]
    i0 = cand[len(cand) // 2]
    seamed = [(k, v * (1000.0 if i >= i0 else 1.0)) for i, (k, v) in enumerate(rows)]
    p.write_text("date,value\n" + "".join(f"{k},{v:.10f}\n" for k, v in seamed), encoding="utf-8")
    SC._MEMO.clear()
    leg = SR.cache_usd_leg(str(cp)) if module is SR else module.cache_usd_leg(str(cp))
    res = module.repair(X1, seamed, usd_leg=leg, interval="1d")
    if result:
        return res
    if res.verdict != SR.REPAIRED or "fx_triangulation" not in res.used or not res.series:
        return False
    ratio = [v / c for (_, v), (_, c) in zip(res.series, rows)]
    return max(ratio) / min(ratio) - 1.0 <= 1e-9


def run_seed(seed: int, worlds: int, heads) -> dict:
    base = Path(tempfile.mkdtemp(prefix=f"cl416_{seed}_", dir="C:/t" if Path("C:/t").exists() else None))
    try:
        rows = [run_world(seed, i, base, heads) for i in range(worlds)]
    finally:
        shutil.rmtree(base, ignore_errors=True)
    i1_ok = sum(r["i1"][0] for r in rows)
    i1_n = sum(r["i1"][1] for r in rows)
    i5 = [x for r in rows for x in r["i5"]]
    inv = {"I1": i1_ok >= 0.95 * i1_n,
           "I2": sum(r["i2_bad"] for r in rows) == 0,
           "I3": all(r["i3"] for r in rows),
           "I4": all(r["i4"] for r in rows),
           "I5": bool(i5) and sum(i5) >= 0.8 * len(i5),
           "I6": all(r["i6"] for r in rows),
           "I7": all(r["i7"] for r in rows)}
    detail = {"I1": [i1_ok, i1_n], "I2_bad": sum(r["i2_bad"] for r in rows),
              "I3_n": [r["i3_n"] for r in rows][:5],
              "I5": [sum(i5), len(i5)], "I6": sum(r["i6"] for r in rows),
              "i1_miss": [m for r in rows for m in r.get("i1_miss", [])][:8],
              "x1_tally": [r["x1_tally"] for r in rows][:3]}
    return {"invariants": inv, "detail": detail}


def with_plant(name, seed, worlds):
    CF.PLANT = SR.PLANT = None
    if name in ("stamp_unchecked", "allmember", "closes"):
        CF.PLANT = name
    else:
        SR.PLANT = name
    try:
        r = run_seed(seed, worlds, None)
    finally:
        CF.PLANT = SR.PLANT = None
    return not all(r["invariants"].values()), r["invariants"]


# ------------------------------------------------------------------ live leg

def live_leg() -> dict:
    try:
        import importlib
        cf = importlib.reload(CF)
        insts = set()
        for line in (REPO / "data" / "tester" / "registry.jsonl").read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            i = r.get("instrument") or (r.get("spec") or {}).get("instrument")
            if i and not i.endswith(".CC") and "-USD" not in i:
                insts.add(i)
        insts = sorted(insts)
        as_of = "2026-10-26"
        cf.RISK_JOIN_POLICY = "stamped"
        st = cf.instrument_risk(insts, as_of)
        cf.RISK_JOIN_POLICY = "reader"
        rd = cf.instrument_risk(insts, as_of)
        pairs = {}
        for k, p in rd["join"]["pairs"].items():
            a, b = k.split("|")
            pairs[k] = {"stamped": st["corr"].get((a, b)), "reader": rd["corr"].get((a, b)), **p}
        sr = importlib.reload(SR)
        census = {}
        from adaptive_apex.research import data_defects as dd
        cache = REPO / "data" / "cache"
        recs = sr.load_records(str(REPO))
        for pol in ("stamped", "reader"):
            sr.FX_JOIN_POLICY = pol
            leg = sr.cache_usd_leg(str(cache))
            for f in sorted(cache.glob("*_FOREX_daily.csv")):
                sym = f.name[:-len("_daily.csv")].replace("_FOREX", ".FOREX")
                rows = [(k[:10], v) for k, v in SC._read_rows(f)]
                if not dd.seam_indices([v for _, v in rows]):
                    continue
                r = sr.repair(sym, rows, records=recs.get(sym, ()), usd_leg=leg, interval="1d")
                census.setdefault(sym, {})[pol] = [r.verdict, r.used]
        sr.FX_JOIN_POLICY = "reader"
        return {"state": "RAN", "as_of": as_of, "instruments": insts,
                "members": rd["join"]["members"], "pairs": pairs,
                "unmeasured_pairs": rd["join"]["unmeasured_pairs"],
                "stamped_absent": st["absent"], "seam_census": census,
                "verdicts_unchanged": all(v.get("stamped", [None])[0] == v.get("reader", [None])[0]
                                          for v in census.values())}
    except Exception as exc:                                  # named, never silent
        return {"state": "FAILED", "why": f"{type(exc).__name__}: {exc}"[:300]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--no-live", action="store_true")
    ap.add_argument("--no-plants", action="store_true")
    a = ap.parse_args(argv)
    sha = hashlib.sha1(PREREG.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    declared = (FOLDER / "prereg_sha1.txt").read_text(encoding="utf-8").split()[0]
    if sha != declared:
        print(f"REFUSED: preregistration sha1 {sha} != declared {declared}")
        return 2
    heads = (_load_head("adaptive_apex.testing.capital_framework"),
             _load_head("adaptive_apex.series.seam_repair"))
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    results, verdicts = {}, []
    for s in seeds:
        r = run_seed(s, a.worlds, heads)
        # amendment 3: plants and the twin at the FULL world count — on five
        # worlds I5's population can be empty and a vacuous I5 read the twin RED
        plants = {} if a.no_plants else {p: with_plant(p, s, a.worlds)[0] for p in PLANTS}
        twin_inv = run_seed(s, a.worlds, None)["invariants"] if not a.no_plants else {}
        twin = all(twin_inv.values()) if twin_inv else True
        r["plants_red"], r["twin_green"] = plants, twin
        ok = all(r["invariants"].values()) and all(plants.values()) and twin
        verdicts.append(ok)
        results[s] = r
        print(f"seed {s}: invariants {r['invariants']}")
        print(f"   plants RED {plants} twin {twin}")
        print(f"   detail {json.dumps(r['detail'], default=str)[:1800]}")
    live = {"state": "SKIPPED", "reason": "--no-live"} if a.no_live else live_leg()
    verdict = "GREEN" if all(verdicts) and live["state"] in ("RAN", "SKIPPED") else "RED"
    print(f"live leg: {json.dumps(live, default=str)[:3000]}")
    print(f"VERDICT {verdict}: {len(seeds)} seed(s), {a.worlds} worlds; prereg sha1 {sha[:8]}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        for s, r in results.items():
            rec = {"prereg_sha1": sha, "result": r, "live_leg": live, "verdict": verdict,
                   "worlds": a.worlds}
            write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n",
                         Path(a.out) / f"run_seed{s}.json")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
