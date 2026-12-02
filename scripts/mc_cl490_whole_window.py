r"""THE PRE-REGISTERED GATE for CL-490 (F16, R-CL490-1 addendum 1029): T0's
parity verdict covers every recorded signal, measured BEFORE adoption.
Research and the adoption rule, fixed before this first ran:
`research/R-CL490-whole-window-parity.md` §0.

The worlds are the F16 gate's (`scripts/mc_f16_holder_restatement.py`
`make_world` / `view` / `truth`, imported, never copied), plus one kind F16
does not carry — a settled FORWARD bar restated more than 30 bars after it was
recorded (the ruling's item v). Every world drives the SHIPPED
`t0_parity.run_parity` at every fetch on CL-482's consumption (the trusted
prefix), under each `VERDICT_SCOPE`. The oracle is F16's unrounded truth, which
never reads T0's scope.

    py -3.14 scripts/mc_cl490_whole_window.py [--run-on 2026-11-03]
        [--worlds 40] [--old 40] [--out PATH]

J1 ON THE RULED DOMAIN, 2026-12-02 (R-CL588-1 option D', built PROVISIONAL by
session A2 under F123 / CL-588; four steps READY in
research/R-CL588-1-j1-noise.md, results 57a88d9f; Hussain confirms or reverts
through amos-assistant). J1's pre-registered 0.01 point bar, every seed, is
read on the immaterial worlds INSIDE the domain R-CL490-2 (addendum 1052)
declared for this very bar: a print tick at or under
`t0_parity.VERDICT_DOMAIN_MAX_TICK_BP`, imported, never copied. A seed with
no in-domain world fails J1. The out-of-domain rate and the in-domain 95%
upper limit are recorded and decide nothing. Measured over 17 seeds: in the
domain 2 of 2,802 alarm; outside it 13 of 598; the FIXED seed 5's three
alarms (9.5 to 88 bp) kept the gate RED on every run. J2-J5, the plants, the
seeds and the 0.01 bar are unchanged.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import random
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True      # a lazy import must not write under the repo (J5)

import scripts.mc_f16_holder_restatement as g                # noqa: E402
import scripts.run_specifications as rs                      # noqa: E402
from adaptive_apex.testing import t0_parity                  # noqa: E402

R24 = {
    "red": [
        "P1 WINDOW: VERDICT_SCOPE 'window' on worlds whose flip is older than "
        "30 bars at every fetch that could see it (J2, the ruling's item v)",
        "P2 SINCE-LAST-OK: a verdict that compares only signals recorded since "
        "the newest PARITY_OK row (J2)",
        "P3 NEVER-COMPARES: a verdict that finds no flip at all (J2)",
    ],
    "green": [
        "the shipped run_parity with VERDICT_SCOPE 'every_recorded' on the "
        "same worlds: J1-J5 hold on both fixed seeds and the fresh one",
    ],
    "same_path": (
        "plant and twin drive the same worlds through the same shipped "
        "run_parity on the same consumption; a plant changes ONE t0_parity "
        "attribute for its run, and the oracle (F16's unrounded truth, or the "
        "old-flip worlds' own unrounded recomputation) never reads it"),
    "seeds": {"fixed": [5, 77], "fresh": "the run day"},
}

#: R-CL588-1: J1's domain is the shipped verdict's own (addendum 1052); read at call time, never copied
J1_DOMAIN_SOURCE = t0_parity


def j1_domain() -> float:
    return J1_DOMAIN_SOURCE.VERDICT_DOMAIN_MAX_TICK_BP


KINDS = tuple(k for k in g.KINDS if k != "W6_partial")   # CL-482 in: W6 consumes as W7
WINDOW = 30


def consumed(w: dict, j: int, rounded: bool, cl482: bool = True) -> list:
    v = g.view(w, j, rounded)
    return v[:g.trusted_count(w, v)] if cl482 else v


def drive(w: dict, scope: str, *, cl482: bool = True) -> bool:
    """The shipped verdict at every fetch; True when any run files a defect."""
    params = rs.GRIDS[w["family"]][1] if w["family"] in rs.GRIDS else {}
    root = tempfile.mkdtemp(prefix="mc_cl490_")
    try:
        p = os.path.join(root, "p.jsonl")
        f = os.path.join(root, "f.jsonl")
        alarmed = False
        with _scope(scope):
            for j in range(1, g.FETCHES + 1):
                r = t0_parity.run_parity(
                    p, f, strategy_id="S", family=w["family"], instrument="SIM",
                    params=params, spec_hash="h",
                    series=consumed(w, j, True, cl482), run_on=w["dates"][w["A"] + j])
                alarmed = alarmed or r["verdict"] != "PARITY_OK"
        return alarmed
    finally:
        shutil.rmtree(root, ignore_errors=True)


@contextlib.contextmanager
def _scope(scope: str):
    saved = getattr(t0_parity, "VERDICT_SCOPE", None)
    t0_parity.VERDICT_SCOPE = scope
    try:
        yield
    finally:
        t0_parity.VERDICT_SCOPE = saved


def make_old_flip(rnd: random.Random, tries: int = 400):
    """A settled forward bar b = A+jb, first served at fetch jb, changed for
    good from fetch je >= jb+30. Kept only when its recorded signals
    genuinely flip AND EVERY flipped date is older than the window at fetch
    je — the first fetch that can see the change — so no fetch's window can
    hold one (the J2 domain).

    The oracle recomputes on the SAME rounded prints the verdict reads (it
    calls `_rule_signals` directly and never reads `VERDICT_SCOPE` or
    `run_parity`, the two attributes the plants patch). The first draft
    recomputed on UNROUNDED prices and required only bar b itself to be old;
    running it showed both were false: a change at b also flips the recorded
    signal of every later bar whose lookback includes b, some of them inside
    the window, and an unrounded flip need not survive the prints."""
    for _ in range(tries):
        w = g.make_world(rnd, "W5_hist_correction")
        jb = rnd.randint(2, 20)
        w["i"] = w["A"] + jb
        w["je"] = rnd.randint(jb + WINDOW, g.FETCHES - 2)
        w["c"] = rnd.uniform(0.03, 0.12) * rnd.choice((-1, 1))
        params = rs.GRIDS[w["family"]][1] if w["family"] in rs.GRIDS else {}
        rec = {}
        for j in range(1, g.FETCHES + 1):
            s = consumed(w, j, True)
            sig = t0_parity._rule_signals(w["family"], params, s)
            d = s[-1][0]
            rec.setdefault(d, sig.get(d))
        fin = t0_parity._rule_signals(w["family"], params, consumed(w, g.FETCHES, True))
        flipped = [d for d, v in rec.items()
                   if v is not None and fin.get(d) is not None and fin[d] != v]
        if not flipped:
            continue
        idx = {d: k for k, d in enumerate(w["dates"])}
        oldest_in_window = w["A"] + w["je"] - WINDOW + 1
        if max(idx[d] for d in flipped) < oldest_in_window:
            return w
    return None


def tick_bp(w: dict) -> float:
    """One print tick as basis points of the admission price."""
    return (10.0 ** -w["dp"]) / w["P"][w["A"]] * 1e4


def run_seed(seed: int, per_kind: int, n_old: int,
             max_tick_bp: float = None) -> dict:
    """`max_tick_bp` (the CONFIRMATION run only, pre-registered in the note's
    §Finding before it ran): worlds whose print is coarser are counted out of
    domain and not driven. The pre-registered gate passes None."""
    rnd = random.Random(seed)
    agg = {"imm": 0, "mat": 0, "below": 0, "a2_fp": 0, "a0_fp": 0, "a2_tp": 0,
           "a0_tp": 0, "old": 0, "old_a0_miss": 0, "old_a2_miss": 0,
           "w6_imm": 0, "w6_a2_alarm": 0, "out_of_domain": 0,
           "imm_in": 0, "a2_fp_in": 0, "imm_out": 0, "a2_fp_out": 0}
    dom = j1_domain()
    for kind in KINDS + ("W6_partial",):
        for _ in range(per_kind):
            w = g.make_world(rnd, kind)
            if max_tick_bp is not None and tick_bp(w) > max_tick_bp:
                agg["out_of_domain"] += 1
                continue
            t = g.truth(w, g.run_world(w, rounded=True))
            if kind == "W6_partial":
                # J3: the sequencing premise — the status quo's consumption.
                if not t["material"] and not t["below"]:
                    agg["w6_imm"] += 1
                    agg["w6_a2_alarm"] += drive(w, "every_recorded", cl482=False)
                continue
            if t["below"]:
                agg["below"] += 1
                continue
            a2, a0 = drive(w, "every_recorded"), drive(w, "window")
            if t["material"]:
                agg["mat"] += 1
                agg["a2_tp"] += a2
                agg["a0_tp"] += a0
            else:
                agg["imm"] += 1
                agg["a2_fp"] += a2
                agg["a0_fp"] += a0
                side = "in" if tick_bp(w) <= dom else "out"       # R-CL588-1
                agg["imm_" + side] += 1
                agg["a2_fp_" + side] += a2
    for _ in range(n_old):
        w = make_old_flip(rnd)
        if w is None:
            continue
        agg["old"] += 1
        agg["old_a2_miss"] += not drive(w, "every_recorded")
        agg["old_a0_miss"] += not drive(w, "window")
    return {"seed": seed, "counts": agg, "rates": rates_of(agg)}


def _ucl95(x: int, n: int):
    if not n:
        return None
    if x >= n:
        return 1.0
    from scipy.stats import beta
    return float(beta.ppf(0.95, x + 1, n - x))


def rates_of(agg: dict) -> dict:
    r = lambda a, b: (a / b) if b else None                         # noqa: E731
    return {"a2_fpr": r(agg["a2_fp"], agg["imm"]), "a0_fpr": r(agg["a0_fp"], agg["imm"]),
             "a2_tpr": r(agg["a2_tp"], agg["mat"]), "a0_tpr": r(agg["a0_tp"], agg["mat"]),
             "old_a0_miss_rate": r(agg["old_a0_miss"], agg["old"]),
             "old_a2_miss": agg["old_a2_miss"],
             "w6_a2_alarm_rate_no_cl482": r(agg["w6_a2_alarm"], agg["w6_imm"]),
             # R-CL588-1: J1 reads the first; the other two are recorded and decide nothing
             "a2_fpr_in_domain": r(agg.get("a2_fp_in", 0), agg.get("imm_in", 0)),
             "a2_fpr_in_domain_ucl95": _ucl95(agg.get("a2_fp_in", 0), agg.get("imm_in", 0)),
             "a2_fpr_out_of_domain": r(agg.get("a2_fp_out", 0), agg.get("imm_out", 0))}


def invariants(res: dict) -> dict:
    x, c = res["rates"], res["counts"]
    return {
        # ~~"J1": x["a2_fpr"] is not None and x["a2_fpr"] <= 0.01~~ every world; R-CL588-1 (PROVISIONAL):
        # the same bar on the worlds inside R-CL490-2's ruled domain
        "J1": x["a2_fpr_in_domain"] is not None and x["a2_fpr_in_domain"] <= 0.01,
        "J2": (c["old"] > 0 and x["old_a0_miss_rate"] is not None
               and x["old_a0_miss_rate"] >= 0.95 and x["old_a2_miss"] == 0
               and x["a2_tpr"] is not None and x["a0_tpr"] is not None
               and x["a2_tpr"] >= x["a0_tpr"]),
    }


# ------------------------------------------------------------------ plants

_SHIPPED_RUN_PARITY = t0_parity.run_parity


@contextlib.contextmanager
def _forced_scope(value):
    """Pin the scope for every `drive` call: `_scope` is patched to a no-op
    and the attribute set once, so the twin's 'every_recorded' cannot
    restore it."""
    global _scope
    saved_fn, saved_val = _scope, getattr(t0_parity, "VERDICT_SCOPE", None)
    t0_parity.VERDICT_SCOPE = value

    @contextlib.contextmanager
    def _noop(_s):
        yield
    _scope = _noop
    try:
        yield
    finally:
        _scope = saved_fn
        t0_parity.VERDICT_SCOPE = saved_val


def _since_last_ok(parity_path, frozen_path, **kw):
    """P2: the verdict reads only signals recorded since the newest OK row —
    implemented by truncating what the shipped verdict can see."""
    import json as _j
    import pathlib as _pl
    p = _pl.Path(parity_path)
    rows = [_j.loads(l) for l in p.read_text(encoding="utf-8").splitlines()
            if l.strip()] if p.exists() else []
    ok = [i for i, r in enumerate(rows) if r.get("verdict") == "PARITY_OK"]
    if ok:
        tmp = p.with_suffix(".p2.jsonl")
        tmp.write_text("".join(_j.dumps(r) + "\n" for r in rows[ok[-1]:]), encoding="utf-8")
        out = _SHIPPED_RUN_PARITY(tmp, frozen_path, **kw)
        added = tmp.read_text(encoding="utf-8").splitlines()[len(rows) - ok[-1]:]
        with p.open("a", encoding="utf-8") as fh:
            for l in added:
                fh.write(l + "\n")
        tmp.unlink()
        return out
    return _SHIPPED_RUN_PARITY(parity_path, frozen_path, **kw)


def _never(parity_path, frozen_path, **kw):
    out = _SHIPPED_RUN_PARITY(parity_path, frozen_path, **kw)
    return dict(out, verdict="PARITY_OK", flips=[])


PLANTS = {
    "P1": ("scope", "window"),
    "P2": ("run_parity", _since_last_ok),
    "P3": ("run_parity", _never),
}


@contextlib.contextmanager
def patched(name: str):
    kind, val = PLANTS[name]
    if kind == "scope":
        with _forced_scope(val):
            yield
        return
    t0_parity.run_parity = val
    try:
        yield
    finally:
        t0_parity.run_parity = _SHIPPED_RUN_PARITY


# ------------------------------------------------------------------ main

def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-on", default=None)
    ap.add_argument("--worlds", type=int, default=40)
    ap.add_argument("--old", type=int, default=40)
    ap.add_argument("--plant-worlds", type=int, default=6)
    ap.add_argument("--out", default=None)
    ap.add_argument("--max-tick-bp", type=float, default=None,
                    help="CONFIRMATION only: drive only worlds whose print tick "
                         "is at most this many bp of price")
    ap.add_argument("--seeds", default=None,
                    help="CONFIRMATION only: comma-separated seeds replacing the "
                         "fixed and fresh ones")
    a = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"])
    if a.run_on:
        seeds.append(int(a.run_on.replace("-", "")))
    if a.seeds:
        seeds = [int(x) for x in a.seeds.split(",")]
    tmp_root = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
    outside: list = []

    def _hook(event, args):
        if event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
            mode = args[1] if len(args) > 1 else "r"
            flags = args[2] if len(args) > 2 else 0
            writing = (isinstance(mode, str) and any(ch in mode for ch in "wax+")) or (
                isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT))
            if writing:
                pth = os.path.normcase(os.path.realpath(os.fsdecode(args[0])))
                if not pth.startswith(tmp_root):
                    outside.append(pth)
    sys.addaudithook(_hook)
    out = {"gate": "mc_cl490_whole_window", "seeds": seeds, "runs": [], "plants": {}}
    green = True
    for s in seeds:
        res = run_seed(s, a.worlds, a.old, a.max_tick_bp)
        inv = invariants(res)
        inv["J4"] = run_seed(s, 1, 2) == run_seed(s, 1, 2)
        out["runs"].append({"seed": s, "counts": res["counts"], "rates": res["rates"],
                            "invariants": inv})
        print(f"seed {s}: {res['rates']} counts {res['counts']}")
        print(f"  invariants: {inv}")
        green = green and all(inv.values())
    for p in PLANTS:
        with patched(p):
            res = run_seed(seeds[0], a.plant_worlds, a.old // 2 or 4, a.max_tick_bp)
        red = not invariants(res)["J2"]
        out["plants"][p] = {"target": "J2", "red": red, "rates": res["rates"]}
        green = green and red
        print(f"plant {p}: target J2 {'RED' if red else 'NOT RED'}")
    out["J5_hermetic"] = not outside
    out["J5_outside"] = sorted(set(outside))[:20]
    print(f"J5 hermetic (no write outside the temp root): {out['J5_hermetic']}"
          + (f" {out['J5_outside']}" if outside else ""))
    green = green and out["J5_hermetic"]
    out["verdict"] = (("GREEN" if green else "RED")
                      + f" — {len(seeds)} seed(s), {len(out['plants'])} plant(s) run")
    print(out["verdict"])
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=2, sort_keys=True), a.out)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
