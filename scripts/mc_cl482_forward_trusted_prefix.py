r"""THE PRE-REGISTERED GATE for CL-482 (F43): the forward stage consumes only
the bars R-TB-4 declares complete. Research and the adoption rule, fixed
before this first ran: `research/R-CL482-forward-trusted-prefix.md` §0.

Every world drives the SHIPPED engine — `t1_paper.step_paper`,
`t0_parity.run_parity`, `forward_series.consumable` (over
`trusted_series.trusted_reading`) and `forward_series.record_consumed` — on
temp stores, with sidecars written in the fetcher's own spelling. The oracle
("truth") is the same engine run ONCE on the settled series in a fresh store;
it shares no attribute with the arm a plant patches (the F16 gate's lesson:
an oracle that moves with the arm hides the plant).

    py -3.14 scripts/mc_cl482_forward_trusted_prefix.py [--run-on 2026-11-03]
        [--worlds 40] [--plant-worlds 12] [--out PATH]
"""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
import pathlib
import random
import shutil
import sys
import tempfile
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True      # a lazy import must not write under the repo (I10)

import scripts.run_specifications as rs                     # noqa: E402
from adaptive_apex.series import provenance as pv            # noqa: E402
from adaptive_apex.series import trusted_series as tsx       # noqa: E402
from adaptive_apex.testing import forward_series as fsx      # noqa: E402
from adaptive_apex.testing import t0_parity, t1_paper        # noqa: E402

R24 = {
    "red": [
        "P1 POLICY-RECORD: the switch left at 'record', so the whole series "
        "is consumed as before (I1 must fail on provisional worlds)",
        "P2 OFF-BY-ONE: two bars held back instead of the declared one (I6)",
        "P3 RECORD-WHOLE: the F16 consumed record fed the whole series while "
        "the step consumes the kept bars (I7c: the record claims bars the "
        "step never consumed)",
        "P4 SILENT: the exclusion dropped from the record the runner writes "
        "(I7)",
        "P5 SLICE-UNREADABLE: the newest bar dropped although the record "
        "could not be read (I4)",
    ],
    "green": [
        "the shipped forward_series on the same worlds: I1-I10 hold on both "
        "fixed seeds and the fresh one",
    ],
    "same_path": (
        "plant and twin run the same worlds through the same shipped "
        "step_paper / run_parity / record_consumed calls; a plant patches "
        "ONE forward_series attribute for the duration of its run, and the "
        "oracle (step_paper once on the settled series) never reads it"),
    "seeds": {"fixed": [3, 41], "fresh": "the run day"},
}

KINDS = ("V0_settled", "V1_provisional", "V2_undetermined", "V3_unreadable",
         "V4_cutover")
FAMILIES = ("ma_cross", "breakout", "rsi_reversion", "stretch_reversion",
            "buy_and_hold")
HIST = rs.WARMUP + 40
FETCHES = 60
CUTOVER_AT = 30
NOISE = 0.004
SYM = "SIM.CC"
START = date(2021, 1, 4)
COST = 0.0008
TOL = 1e-12


# ------------------------------------------------------------------ worlds

def make_world(rnd: random.Random, kind: str) -> dict:
    n = HIST + FETCHES
    sigma = rnd.uniform(0.008, 0.03)
    lp, path = math.log(rnd.uniform(5.0, 500.0)), []
    for _ in range(n):
        lp += rnd.gauss(0.0, sigma)
        path.append(math.exp(lp))
    fam = rnd.choice(FAMILIES)
    return {"kind": kind, "P": path, "family": fam,
            "params": dict(rs.GRIDS[fam][1]) if fam in rs.GRIDS else {},
            "dates": [(START + timedelta(days=i)).isoformat() for i in range(n)],
            "A": HIST - 1,
            "noise": [math.exp(rnd.gauss(0.0, NOISE)) for _ in range(n)]}


def served(w: dict, k: int):
    """Fetch k (1..FETCHES): the series as served, and (bars, trusted)."""
    last = w["A"] + k
    vals = list(w["P"][:last + 1])
    provisional = w["kind"] in ("V1_provisional", "V3_unreadable", "V4_cutover")
    if provisional:
        vals[-1] = w["P"][last] * w["noise"][last]
    series = list(zip(w["dates"][:last + 1], vals))
    trusted = last + 1 if w["kind"] == "V0_settled" else last
    return series, trusted


def write_sidecar(cache: pathlib.Path, w: dict, bars: int, trusted: int):
    path = cache / f"{tsx.safe_stem(SYM)}_daily.csv"
    path.write_text("date,value\n", encoding="utf-8")
    if w["kind"] == "V3_unreadable":
        body = {"symbol": SYM, "bars": bars}           # no required fields
    else:
        body = {"schema_version": pv.SCHEMA_VERSION,
                "series_id": f"{SYM}@86400s", "bar_interval_seconds": 86400,
                "timestamp_unit": "seconds", "timestamp_convention": "open",
                "interval_declared_by": "VENDOR_DOCUMENTED", "symbol": SYM,
                "venue": "kraken", "source": "eodhd", "trusted_bars": trusted,
                "bars": bars,
                "completeness_basis": {"V0_settled": "SESSION_CALENDAR",
                                       "V2_undetermined": "UNDETERMINED"}.get(
                                           w["kind"], "UTC_GRID")}
    path.with_suffix(pv.SIDECAR_SUFFIX).write_text(json.dumps(body),
                                                   encoding="utf-8")


# ------------------------------------------------------------------ arms

class Store:
    def __init__(self, root: pathlib.Path, name: str):
        self.dir = root / name
        self.dir.mkdir(parents=True, exist_ok=True)
        self.state = self.dir / "state.jsonl"
        self.tel = self.dir / "tel.jsonl"
        self.parity = self.dir / "parity.jsonl"
        self.frozen = self.dir / "frozen.jsonl"
        self.lessons = self.dir / "lessons.jsonl"
        self.consumed = self.dir / "consumed.jsonl"
        self.index: dict = {}
        self.equity: dict = {}      # date -> equity at FIRST stepping
        self.trades: list = []
        self.expired = 0
        self.defects = 0
        self.last_dates: list = []
        self.records: list = []


def step(store: Store, w: dict, series, *, on: str):
    r = t1_paper.step_paper(store.state, store.tel, strategy_id="S",
                            family=w["family"], instrument=SYM,
                            params=w["params"], series=series,
                            cost_side=COST, start_after=w["dates"][w["A"]])
    for d, e in r["bar_equity"]:
        store.equity.setdefault(d, e)
    store.trades += [(t["date"], t["side"], t["fill"]) for t in r["trades"]]
    store.expired += 1 if r.get("pending_expired") else 0
    store.last_dates.append(r["last_date"])
    p = t0_parity.run_parity(store.parity, store.frozen, strategy_id="S",
                             family=w["family"], instrument=SYM,
                             params=w["params"], spec_hash="h", series=series,
                             lessons_path=store.lessons, run_on=on)
    store.defects += 1 if p["verdict"] != "PARITY_OK" else 0


def run_a0(store: Store, w: dict, k: int):
    series, _ = served(w, k)
    step(store, w, series, on=w["dates"][w["A"] + k])


def run_a1(store: Store, w: dict, k: int, cache: pathlib.Path):
    series, trusted = served(w, k)
    write_sidecar(cache, w, len(series), trusted)
    fs = fsx.consumable(series, SYM, "1d", cache_dir=cache)
    rec = fs.record()
    store.records.append({"excluded": len(series) - len(fs.kept),
                          "record_excluded": rec.get("bars_excluded"),
                          "state": rec.get("state")})
    fsx.record_consumed(store.consumed, store.index, f"{SYM}|1d", fs,
                        start_after=w["dates"][w["A"]],
                        consumed_on=w["dates"][w["A"] + k])
    step(store, w, fs.kept, on=w["dates"][w["A"] + k])


def truth_from(root: pathlib.Path, w: dict, upto: str, name: str,
               seed_state: pathlib.Path = None) -> Store:
    """The oracle: step_paper ONCE on the settled series through `upto`."""
    s = Store(root, name)
    if seed_state is not None:
        shutil.copyfile(seed_state, s.state)
    i = w["dates"].index(upto)
    settled = list(zip(w["dates"][:i + 1], w["P"][:i + 1]))
    r = t1_paper.step_paper(s.state, s.tel, strategy_id="S",
                            family=w["family"], instrument=SYM,
                            params=w["params"], series=settled,
                            cost_side=COST, start_after=w["dates"][w["A"]])
    for d, e in r["bar_equity"]:
        s.equity.setdefault(d, e)
    s.trades = [(t["date"], t["side"], t["fill"]) for t in r["trades"]]
    return s


def _bytes(p: pathlib.Path):
    """A store's bytes; an absent store (nothing was ever written) is None, so
    two arms that both wrote nothing compare equal and one that did does not."""
    return p.read_bytes() if p.exists() else None


def same(a: dict, b: dict, dates) -> bool:
    return all(d in a and d in b and abs(a[d] - b[d]) <= TOL for d in dates)


def same_trades(a, b) -> bool:
    return len(a) == len(b) and all(
        x[0] == y[0] and x[1] == y[1] and abs(x[2] - y[2]) <= TOL * max(1, x[2])
        for x, y in zip(a, b))


def run_world(w: dict) -> dict:
    root = pathlib.Path(tempfile.mkdtemp(prefix="mc_cl482_"))
    try:
        cache = root / "cache"
        cache.mkdir()
        a0, a1 = Store(root, "a0"), Store(root, "a1")
        out = {"kind": w["kind"], "family": w["family"]}
        if w["kind"] == "V4_cutover":
            switch_state = None
            for k in range(1, FETCHES + 1):
                if k <= CUTOVER_AT:
                    run_a0(a1, w, k)
                    if k == CUTOVER_AT:
                        switch_state = root / "switch_state.jsonl"
                        shutil.copyfile(a1.state, switch_state)
                        pre = set(a1.equity)
                else:
                    run_a1(a1, w, k, cache)
            post = sorted(set(a1.equity) - pre)
            tr = truth_from(root, w, a1.last_dates[-1], "truthC", switch_state)
            n_pre = len([t for t in a1.trades if t[0] in pre])
            out.update(i8=same(a1.equity, tr.equity, post)
                       and same_trades(a1.trades[n_pre:], tr.trades),
                       expired=a1.expired, post=len(post))
            return out
        for k in range(1, FETCHES + 1):
            run_a0(a0, w, k)
            run_a1(a1, w, k, cache)
        tr = truth_from(root, w, a1.last_dates[-1], "truth")
        dates = sorted(a1.equity)
        out["i1"] = (same(a1.equity, tr.equity, dates)
                     and set(dates) == set(tr.equity)
                     and same_trades(a1.trades, tr.trades))
        held = any(t[1] == "buy" for t in tr.trades)
        out["in_domain"] = held
        common = sorted(set(a0.equity) & set(tr.equity))
        out["a0_miss"] = any(abs(a0.equity[d] - tr.equity[d]) > 1e-9
                             for d in common)
        out["a0_defects"], out["a1_defects"] = a0.defects, a1.defects
        out["expired"] = a1.expired
        idx = {d: i for i, d in enumerate(w["dates"])}
        # A step that has consumed no forward bar yet reports last_date None,
        # which IS the admission bar for this question (the first draft read
        # None as "earlier than A0" and went red on a correct build: on a
        # provisional world's first fetch the only forward bar is untrusted).
        adm = w["dates"][w["A"]]
        out["i6"] = all(
            (x or adm) == (y or adm) or idx[y or adm] - idx[x or adm] == 1
            for x, y in zip(a1.last_dates, a0.last_dates))
        out["i7"] = all((r["record_excluded"] or 0) == r["excluded"]
                        and (r["excluded"] == 0 or r["state"] == "OK")
                        for r in a1.records)
        consumed = [json.loads(l) for l in a1.consumed.read_text(
            encoding="utf-8").splitlines() if l.strip()] if a1.consumed.exists() else []
        out["i7c"] = ({r["date"] for r in consumed} <= set(a1.equity)
                      and all(r["trusted"] is not False for r in consumed))
        if w["kind"] == "V3_unreadable":
            out["i4"] = (all(r["state"] == "RECORD_MALFORMED" for r in a1.records)
                         and all(_bytes(a0.dir / f) == _bytes(a1.dir / f)
                                 for f in ("state.jsonl", "tel.jsonl", "parity.jsonl")))
        return out
    finally:
        shutil.rmtree(root, ignore_errors=True)


def run_seed(seed: int, per_kind: int) -> dict:
    rnd = random.Random(seed)
    rows = [run_world(make_world(rnd, k)) for _ in range(per_kind) for k in KINDS]
    by = lambda k: [r for r in rows if r["kind"] == k]          # noqa: E731
    v1 = by("V1_provisional")
    dom = [r for r in v1 if r["in_domain"]]
    rates = {
        "worlds": len(rows),
        "i1_fail": sum(1 for k in ("V0_settled", "V1_provisional",
                                   "V2_undetermined") for r in by(k) if not r["i1"]),
        "a0_miss_rate_v1_in_domain": (sum(r["a0_miss"] for r in dom) / len(dom)
                                      if dom else None),
        "v1_out_of_domain": len(v1) - len(dom),
        "expired": sum(r["expired"] for r in rows),
        "i4_fail": sum(1 for r in by("V3_unreadable") if not r["i4"]),
        "a1_defects_v1": sum(r["a1_defects"] for r in v1),
        "a0_defect_worlds_v1": sum(1 for r in v1 if r["a0_defects"] > 0),
        "i6_fail": sum(1 for r in rows if r["kind"] != "V4_cutover" and not r["i6"]),
        "i7_fail": sum(1 for r in rows if r["kind"] != "V4_cutover" and not r["i7"]),
        "i7c_fail": sum(1 for r in rows if r["kind"] != "V4_cutover" and not r["i7c"]),
        "i8_fail": sum(1 for r in by("V4_cutover") if not r["i8"]),
    }
    return {"seed": seed, "rates": rates}


def invariants(res: dict) -> dict:
    r = res["rates"]
    return {
        "I1": r["i1_fail"] == 0,
        "I2": (r["a0_miss_rate_v1_in_domain"] or 0.0) >= 0.95,
        "I3": r["expired"] == 0,
        "I4": r["i4_fail"] == 0,
        "I5": r["a1_defects_v1"] == 0 and r["a0_defect_worlds_v1"] >= 1,
        "I6": r["i6_fail"] == 0,
        "I7": r["i7_fail"] == 0 and r["i7c_fail"] == 0,
        "I8": r["i8_fail"] == 0,
    }


# ------------------------------------------------------------------ plants

_SHIPPED_CONSUMABLE = fsx.consumable
_SHIPPED_RECORD = fsx.ForwardSeries.record
_SHIPPED_RECORD_CONSUMED = fsx.record_consumed


def _p1(series, symbol, interval="1d", *, cache_dir=None, policy=None):
    return _SHIPPED_CONSUMABLE(series, symbol, interval, cache_dir=cache_dir,
                               policy="record")


def _p2(series, symbol, interval="1d", *, cache_dir=None, policy=None):
    fs = _SHIPPED_CONSUMABLE(series, symbol, interval, cache_dir=cache_dir,
                             policy=policy)
    if fs.enforced and fs.bars_excluded:
        return fsx.ForwardSeries(kept=fs.kept[:-1], reading=fs.reading,
                                 policy=fs.policy)
    return fs


def _p3(path, index, key, fs, *, start_after, consumed_on):
    """The record fed the WHOLE served series (kept + the held-back tail)."""
    from adaptive_apex.testing import holder_restatement as hr
    return hr.record_consumed(path, index, key,
                              list(fs.kept) + _P3_TAIL.get("tail", []),
                              start_after=start_after, trusted=fs.trusted,
                              consumed_on=consumed_on)


_P3_TAIL: dict = {}


def _p3_consumable(series, symbol, interval="1d", *, cache_dir=None, policy=None):
    fs = _SHIPPED_CONSUMABLE(series, symbol, interval, cache_dir=cache_dir,
                             policy=policy)
    _P3_TAIL["tail"] = list(series)[len(fs.kept):]
    return fs


def _p4(self):
    rec = _SHIPPED_RECORD(self)
    rec["bars_excluded"] = 0
    return rec


def _p5(series, symbol, interval="1d", *, cache_dir=None, policy=None):
    fs = _SHIPPED_CONSUMABLE(series, symbol, interval, cache_dir=cache_dir,
                             policy=policy)
    if fs.reading is not None and fs.reading.state != "OK":
        return fsx.ForwardSeries(kept=list(series)[:-1], reading=fs.reading,
                                 policy=fs.policy)
    return fs


PLANTS = {
    "P1": ({"consumable": _p1}, "I1"),
    "P2": ({"consumable": _p2}, "I6"),
    "P3": ({"consumable": _p3_consumable, "record_consumed": _p3}, "I7"),
    "P4": ({"ForwardSeries.record": _p4}, "I7"),
    "P5": ({"consumable": _p5}, "I4"),
}


@contextlib.contextmanager
def patched(name: str):
    swaps = PLANTS[name][0]
    saved = {}
    try:
        for attr, fn in swaps.items():
            if attr == "ForwardSeries.record":
                saved[attr] = fsx.ForwardSeries.record
                fsx.ForwardSeries.record = fn
            else:
                saved[attr] = getattr(fsx, attr)
                setattr(fsx, attr, fn)
        yield
    finally:
        for attr, fn in saved.items():
            if attr == "ForwardSeries.record":
                fsx.ForwardSeries.record = fn
            else:
                setattr(fsx, attr, fn)


# ------------------------------------------------------------------ main

def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-on", default=None)
    ap.add_argument("--worlds", type=int, default=40)
    ap.add_argument("--plant-worlds", type=int, default=12)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"])
    if a.run_on:
        seeds.append(int(a.run_on.replace("-", "")))
    out = {"gate": "mc_cl482_forward_trusted_prefix", "seeds": seeds,
           "runs": [], "plants": {}}
    green = True
    # I10: every file this process opens for WRITING must sit under the temp
    # root. An audit hook sees the open itself, so a live loop writing the
    # same stores concurrently (which an mtime comparison would blame on the
    # gate) cannot read as a breach, and a breach cannot hide behind one.
    tmp_root = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
    outside: list = []

    def _hook(event, args):
        if event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
            mode = args[1] if len(args) > 1 else "r"
            flags = args[2] if len(args) > 2 else 0
            writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT))
            if writing:
                p = os.path.normcase(os.path.realpath(os.fsdecode(args[0])))
                if not p.startswith(tmp_root):
                    outside.append(p)
    sys.addaudithook(_hook)
    for s in seeds:
        res = run_seed(s, a.worlds)
        inv = invariants(res)
        again = run_seed(s, max(1, a.worlds // 10))
        again2 = run_seed(s, max(1, a.worlds // 10))
        inv["I9"] = again == again2
        out["runs"].append({"seed": s, "rates": res["rates"], "invariants": inv})
        print(f"seed {s}: {res['rates']}")
        print(f"  invariants: {inv}")
        green = green and all(inv.values())
    for p, (_swaps, target) in PLANTS.items():
        with patched(p):
            res = run_seed(seeds[0], a.plant_worlds)
        inv = invariants(res)
        red = not inv[target]
        out["plants"][p] = {"target": target, "red": red, "rates": res["rates"]}
        green = green and red
        print(f"plant {p}: target {target} {'RED' if red else 'NOT RED'}")
    out["I10_hermetic"] = not outside
    out["I10_outside"] = sorted(set(outside))[:20]
    print(f"I10 hermetic (no write outside the temp root): {out['I10_hermetic']}"
          + (f" {out['I10_outside']}" if outside else ""))
    green = green and out["I10_hermetic"]
    out["verdict"] = (("GREEN" if green else "RED")
                      + f" — {len(seeds)} seed(s), {len(out['plants'])} plant(s) run")
    print(out["verdict"])
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=2, sort_keys=True), a.out)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
