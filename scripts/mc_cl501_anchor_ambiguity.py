r"""THE PRE-REGISTERED GATE for CL-501 (F16): a judgement day that held two
vintages is an AMBIGUOUS anchor, and the restatement reading says so instead
of guessing. Research and the adoption rule, fixed before this first ran:
`research/R-CL501-ambiguous-judgement-anchor.md` §0.

Each world is a holder judged on day J whose vintage ledger holds 1-3 DISTINCT
vintages on J (a later same-day fetch that corrects the newest bar, or one that
re-scales the history), the judge having read one of them at random, then
0-20 later fetches with or without a later restatement. The SHIPPED
`anchor_for` / `history_change` / `reading` produce B1; B0 is the same calls
with the anchor's candidates removed, which is exactly the status quo (its
record was always the day's last). Truth: today's file located against the
vintage the judge ACTUALLY read, by `fingerprint.locate` directly.

    py -3.14 scripts/mc_cl501_anchor_ambiguity.py [--run-on 2026-11-03]
        [--worlds 400] [--out PATH]
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import random
import sys
import tempfile
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True

from adaptive_apex.series import fingerprint as fp            # noqa: E402
from adaptive_apex.testing import holder_restatement as hr    # noqa: E402

R24 = {
    "red": [
        "Q1 STATUS-QUO: the day's last vintage, no candidates (K1)",
        "Q2 FIRST-OF-DAY: the day's first vintage instead, no candidates (K1)",
        "Q3 COLLAPSED: candidates computed, the disagreement collapsed to the "
        "chosen candidate's kind (K1)",
    ],
    "green": [
        "the shipped anchor_for / history_change / reading on the same worlds: "
        "K1-K6 hold on both fixed seeds and the fresh one",
    ],
    "same_path": (
        "plant and twin read the same vintage ledger and today's file through "
        "the same shipped calls; a plant replaces ONE holder_restatement "
        "attribute for its run, and the oracle (fingerprint.locate from the "
        "vintage the judge read) never reads it"),
    "seeds": {"fixed": [11, 501], "fresh": "the run day"},
}

FILE, VENDOR = "SIM_daily.csv", "SIM"
START = date(2024, 1, 1)
RESTATED = ("BACK_ADJUSTED", "CORRECTED", "RESPANNED")


def csv_text(series):
    return "date,value\n" + "\n".join(f"{d},{v:.4f}" for d, v in series)


def vintage(series, day, hour):
    return {**fp.fingerprint_text(csv_text(series)).as_record(), "file": FILE,
            "vendor": VENDOR, "fetched_on": day,
            "observed_at": f"{day}T{hour:02d}:00:00+00:00"}


def make_world(rnd: random.Random) -> dict:
    n = rnd.randint(300, 900)
    dates = [(START + timedelta(days=i)).isoformat() for i in range(n + 25)]
    px, vals = rnd.uniform(5, 300), []
    for _ in range(n + 25):
        px *= 1 + rnd.gauss(0, 0.015)
        vals.append(px)
    J = dates[n - 1]
    base = list(zip(dates[:n], vals[:n]))
    k = rnd.choice((1, 1, 2, 2, 3))
    cands = [base]
    for _ in range(k - 1):
        prev = list(cands[-1])
        if rnd.random() < 0.5:                         # the newest bar corrected
            d, v = prev[-1]
            prev[-1] = (d, v * (1 + rnd.choice((-1, 1)) * rnd.uniform(0.002, 0.02)))
        else:                                          # the history re-scaled
            cut, f = rnd.randint(50, n - 10), rnd.uniform(0.95, 0.995)
            prev = [(d, v * f) if i < cut else (d, v) for i, (d, v) in enumerate(prev)]
        cands.append(prev)
    judged = rnd.randrange(len(cands))
    vint = []
    # an earlier day, so the ledger has a history before J
    vint.append(vintage(base[:-1], dates[n - 2], 20))
    for h, c in enumerate(cands):
        vint.append(vintage(c, J, 6 + 4 * h))
    m = rnd.randint(0, 20)
    today = list(cands[-1]) + list(zip(dates[n:n + m], vals[n:n + m]))
    if rnd.random() < 0.4:                             # a later restatement
        cut, f = rnd.randint(50, n - 10), rnd.uniform(0.95, 0.995)
        today = [(d, v * f) if i < cut else (d, v) for i, (d, v) in enumerate(today)]
    run_on = (date.fromisoformat(J) + timedelta(days=m + 1)).isoformat()
    for j in range(m):
        vint.append(vintage(today[:n + j + 1], dates[n + j], 20))
    return {"J": J, "cands": cands, "judged": judged, "vint": vint,
            "today": today, "run_on": run_on, "k": len({fp.fingerprint_text(
                csv_text(c)).digest for c in cands})}


def truth_kind(w):
    old = fp.fingerprint_text(csv_text(w["cands"][w["judged"]]))
    return fp.locate(old, fp.csv_body_lines(csv_text(w["today"]))).as_record()["kind"]


FORWARD = {"compared": 3, "reproduced": 3, "differs": [], "vanished": []}


def read(w, *, strip=False):
    anchor = hr.anchor_for(None, w["vint"], vendor=VENDOR, file=FILE,
                           judged_on=w["J"], run_on=w["run_on"], admitted_on=w["J"])
    if strip and anchor:
        anchor = {k: v for k, v in anchor.items() if k != "candidates"}
        anchor["ambiguous"] = False
    change = hr.history_change(anchor, fp.csv_body_lines(csv_text(w["today"])))
    return hr.reading(holder="SIM", instrument="SIM", admitted_on=w["J"],
                      anchor=anchor, change=change, flips=[], forward=FORWARD,
                      run_on=w["run_on"])


def run_seed(seed: int, n: int) -> dict:
    rnd = random.Random(seed)
    agg = {"worlds": 0, "single": 0, "multi": 0, "multi_agree": 0,
           "b1_wrong": 0, "b0_wrong": 0, "b1_unmeasured_multi": 0,
           "k2_fail": 0, "k3_fail": 0, "k4_fail": 0}
    for _ in range(n):
        w = make_world(rnd)
        agg["worlds"] += 1
        t_restated = truth_kind(w) in RESTATED
        b1, b0 = read(w), read(w, strip=True)
        for name, r in (("b1", b1), ("b0", b0)):
            if r["verdict"] in (hr.INTACT, hr.REPRODUCED):
                if (r["verdict"] == hr.REPRODUCED) != t_restated:
                    agg[f"{name}_wrong"] += 1
        agg["k4_fail"] += b1["forward"] != b0["forward"]
        if w["k"] == 1:
            agg["single"] += 1
            a = dict(b1, anchor={k: v for k, v in (b1["anchor"] or {}).items()
                                 if k not in ("ambiguous", "candidates")})
            b = dict(b0, anchor={k: v for k, v in (b0["anchor"] or {}).items()
                                 if k not in ("ambiguous", "candidates")})
            agg["k2_fail"] += a != b
        else:
            agg["multi"] += 1
            agree = (b1.get("history") or {}).get("kind") != hr.AMBIGUOUS_ANCHOR
            if agree:
                agg["multi_agree"] += 1
                agg["k3_fail"] += b1["verdict"] != b0["verdict"]
            else:
                agg["b1_unmeasured_multi"] += b1["verdict"] == hr.UNMEASURED
    agg["unmeasured_share_of_multi"] = (agg["b1_unmeasured_multi"] / agg["multi"]
                                        if agg["multi"] else None)
    return {"seed": seed, "counts": agg}


def invariants(res: dict) -> dict:
    c = res["counts"]
    return {"K1": c["b1_wrong"] == 0 and c["b0_wrong"] >= 1,
            "K2": c["k2_fail"] == 0 and c["single"] > 0,
            "K3": c["k3_fail"] == 0,
            "K4": c["k4_fail"] == 0}


# ------------------------------------------------------------------ plants

_SHIPPED_ANCHOR = hr.anchor_for
_SHIPPED_HISTORY = hr.history_change


def _q1(*a, **kw):
    out = _SHIPPED_ANCHOR(*a, **kw)
    if out:
        out = {k: v for k, v in out.items() if k != "candidates"}
        out["ambiguous"] = False
    return out


def _q2(*a, **kw):
    out = _SHIPPED_ANCHOR(*a, **kw)
    if out and out.get("candidates"):
        first = out["candidates"][0]
        out = dict({k: v for k, v in out.items() if k != "candidates"},
                   record=first, digest=first["digest"], ambiguous=False)
    return out


def _q3(anchor, current_lines):
    if anchor and anchor.get("candidates"):
        anchor = {k: v for k, v in anchor.items() if k != "candidates"}
    return _SHIPPED_HISTORY(anchor, current_lines)


PLANTS = {"Q1": ("anchor_for", _q1), "Q2": ("anchor_for", _q2),
          "Q3": ("history_change", _q3)}


@contextlib.contextmanager
def patched(name: str):
    attr, fn = PLANTS[name]
    saved = getattr(hr, attr)
    setattr(hr, attr, fn)
    try:
        yield
    finally:
        setattr(hr, attr, saved)


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-on", default=None)
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"])
    if a.run_on:
        seeds.append(int(a.run_on.replace("-", "")))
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
    out = {"gate": "mc_cl501_anchor_ambiguity", "seeds": seeds, "runs": [], "plants": {}}
    green = True
    for s in seeds:
        res = run_seed(s, a.worlds)
        inv = invariants(res)
        inv["K5"] = run_seed(s, 20) == run_seed(s, 20)
        out["runs"].append({"seed": s, "counts": res["counts"], "invariants": inv})
        print(f"seed {s}: {res['counts']}")
        print(f"  invariants: {inv}")
        green = green and all(inv.values())
    for p in PLANTS:
        with patched(p):
            res = run_seed(seeds[0], a.worlds)
        c = res["counts"]
        red = c["b1_wrong"] > 0
        out["plants"][p] = {"target": "K1", "red": red, "counts": c}
        green = green and red
        print(f"plant {p}: target K1 {'RED' if red else 'NOT RED'} (b1_wrong {c['b1_wrong']})")
    out["K6_hermetic"] = not outside
    print(f"K6 hermetic (no write outside the temp root): {out['K6_hermetic']}"
          + (f" {sorted(set(outside))[:5]}" if outside else ""))
    green = green and out["K6_hermetic"]
    out["verdict"] = (("GREEN" if green else "RED")
                      + f" — {len(seeds)} seed(s), {len(out['plants'])} plant(s) run")
    print(out["verdict"])
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=2, sort_keys=True), a.out)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
