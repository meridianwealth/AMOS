r"""CL-50 (F17, R-CL50-1, RULED in ledger addendum 1075): the family convention's wire
and its yearly check, which raises a proposal and applies nothing.

    py -3.14 scripts/mc_cl50_convention_circuit.py [--record]

THREE LEGS.

REAL: the shipped `revalidate_scores` replayed over the real pooled member-year scores
measured 2026-11-04 (`research/f17_measurements/`, kept as the record beside this gate),
every family, every scoring year.

PLANTED SCORES: the same scores with a shift added to one non-book member from 2014 on,
each of the 78 non-book members in turn.

SHIPPED PATH: the real `step` in a scratch estate with a real KC4 pool. A planted family
of two members on ten seeded series, where member "edge" is long only before an up bar
on a share of the window's bars (a planted edge, so the check has something to find),
then the alert rule over the record it wrote, then the convention read back.

INVARIANTS, fixed before this gate's first run:

  I1  every family in GRIDS reads version 1, equal to the book, candidate and grid; the
      creation loop reads no bare `GRIDS[...][1]`
  I2  on the real scores the shipped rule reproduces the measurement: 4 moves in 278
      family-years, at most 1 a decade, next-year effect not below the book by 2 SE
  I3  on planted scores it finds at least 70% at 0.02 per bar and 90% at 0.04
  I4  THE RULING'S PROOF. The planted family reads MARKED, writes one phase re-ruling
      trial, raises one P1 line, and the convention read back is STILL version 1 with
      the same candidate and grid; the row says applied false
  I5  the twin, no planted edge, reads QUIET: no trial, no line
  I6  a version with no ruling is REFUSED by the loader; one naming a ruling is read,
      and the next spawn then carries it
  I7  the cadence: a family is read once a year; one family a sweep; a whole-family fade
      goes first and once a year; a raised read is retried; a fade reading None (the
      present state, at most two scored members) triggers nothing
  I8  a second read of a standing proposal adds no second trial

THE GATE'S OWN DEFECT ON ITS FIRST RUN, KEPT: I8 read RED because the planted series
ended in 2026, so the second year's read had no complete window and read SHORT. The series
was lengthened; the invariant did not change.

THE PLANT'S CHANNEL, CHANGED 2026-11-20 (CL-906, session A1); NO INVARIANT MOVED. The
planted member was a rule that read `series[i + 1]`. Since F199 / CL-851 the shipped
`family_convention` steps every member through the stepping view, which hides bar i+1, so
the planted branch never ran and the gate read RED I4,I8 on a healthy tree. The same
edge is now planted IN THE DATA: each planted bar carries a third field, the signal "the
next bar closes higher", written when the series is built, and the member reads it at
its own bar. The closes, the seeds, the member's positions and every invariant are what
they were; only the way the member learns the planted answer changed.

Determinism: seeded series; nothing reads a clock.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys
import tempfile
from typing import List

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402

RECORD = REPO / "artifacts" / "mc_cl50_convention_circuit" / "run_2026-11-04.json"
SCORES = REPO / "research" / "f17_measurements" / "pooled_member_years.json"
SEED = 20261150
RUN_ON = "2026-06-01"
YEARS = list(range(2009, 2026))

R24 = {
    "red": [
        "PLANT_UNRULED_VERSION: a convention version with no ruling, refused by the loader",
        "PLANT_FLAT_FAMILY: the proposal path must stay silent on a family with no edge",
    ],
    "green": ["PLANT_EDGE: a family with a planted member edge reads MARKED, one trial, one "
              "line, and nothing applied, on the real step, pool and alert rule"],
    "same_path": "the shipped family_convention.step, trial_registry and alerts.rules run "
                 "unmodified in a scratch estate",
    "seeds": {"fixed": [SEED], "fresh": "none"},
}


def _t(d):
    m = sum(d) / len(d)
    sd = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1))
    return (m / (sd / math.sqrt(len(d))) if sd > 0 else None), m, len(d)


def replay(pooled, book, diffs=None):
    """The rule run year by year, as a live family would: a move becomes the current
    convention, dated, so the next window starts after it."""
    from adaptive_apex.research import family_convention as fc
    members = {k: {int(y): v for y, v in pooled[k].items()} for k in pooled if k != "STN"}
    cur, eff, moved = book, None, []
    for y in YEARS:
        if y not in members[book]:
            continue
        r = fc.revalidate_scores(members, cur, y, eff)
        if r["state"] == fc.MARKED:
            moved.append((y, r["best"]))
            cur, eff = r["best"], f"{y - 1}-12-31"
        if diffs is not None and y in members[cur]:
            diffs.append(members[cur][y] - members[book][y])
    return moved


def real_leg() -> dict:
    fams = json.loads(SCORES.read_text(encoding="utf-8"))["families"]
    diffs, moves = [], []
    for f in fams:
        moves += [(f["family"],) + m for m in replay(f["pooled"], f["book"], diffs)]
    t, mean, n = _t(diffs)
    se = abs(mean / t) if t else 0.0
    planted = {}
    for delta in (0.01, 0.02, 0.04, 0.08):
        found = total = 0
        for f in fams:
            for k in f["pooled"]:
                if k in ("STN", f["book"]):
                    continue
                q = {a: dict(b) for a, b in f["pooled"].items()}
                for y in q[k]:
                    if int(y) >= 2014:
                        q[k][y] += delta
                total += 1
                found += any(a == k and y >= 2014 for y, a in replay(q, f["book"]))
        planted[str(delta)] = {"found": found, "planted": total, "share": found / total}
    return {"moves": len(moves), "moved": moves, "family_years": n,
            "per_decade": 10 * len(moves) / n, "effect_t": t, "effect_mean": mean, "effect_se": se,
            "planted": planted}


def book_leg() -> dict:
    import scripts.run_specifications as rs
    from adaptive_apex.research import family_convention as fc
    bad = []
    for fam, (grid, cand) in rs.GRIDS.items():
        c = fc.convention(fam, rs.GRIDS, fc.read_versions(REPO))
        if c.version != 1 or c.candidate != cand or list(c.grid) != list(grid):
            bad.append(fam)
    hub = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    return {"families": len(rs.GRIDS), "not_the_book": bad, "bare_candidate_reads": hub.count("rs.GRIDS[family][1]")
            + hub.count("rs.GRIDS[fam][1]")}


def _series(seed, n=2650):
    rng = random.Random(seed)
    px, out = 100.0, []
    y, d = 2017, 0
    rets = [0.0003 + 0.012 * rng.gauss(0, 1) for _ in range(n)]
    for i in range(n):
        d += 1
        if d > 252:
            y, d = y + 1, 1
        px *= math.exp(rets[i])
        month, day = (d - 1) // 21 + 1, (d - 1) % 21 + 1
        out.append((f"{y}-{month:02d}-{day:02d}", px))
    return out


def _with_signal(series):
    """The planted series: each bar gains the signal "the next bar closes higher" (None on
    the last bar, which has no next). It is DATA, on the bar it is known at: a member reads
    it at its own bar, under the stepping view, with no future read (CL-906)."""
    n = len(series)
    return [(d, px, (series[i + 1][1] > px) if i + 1 < n else None)
            for i, (d, px) in enumerate(series)]


def _edge_rule(series, i, params, pos):
    """Member "edge" is long before an up bar on a planted share of bars, else flat; the
    flat member is long always. The planted answer is the bar's own signal field
    (`_with_signal`), read at bar i: before CL-906 this rule read `series[i + 1]`, which
    the stepping view hides."""
    if params["k"] == "book":
        return 1
    signal = series[i][2] if len(series[i]) > 2 else None
    if not params.get("planted") or signal is None:
        return (i // 40) % 2
    return 1 if signal or (i % 3 == 0) else 0


def shipped_leg(planted: bool) -> dict:
    from adaptive_apex.alerts import rules
    from adaptive_apex.research import family_convention as fc
    from adaptive_apex.research.trial_registry import Trial, TrialType, read, register, resolve
    scratch = pathlib.Path(tempfile.mkdtemp(prefix="cl50_"))
    (scratch / "data" / "loop_state").mkdir(parents=True)
    pool = scratch / "data" / "trials" / "kc4_pool.jsonl"
    pool.parent.mkdir(parents=True)
    fam = "plantedfam"
    book = {"k": "book"}
    edge = {"k": "edge", "planted": planted}
    grids = {fam: ([book, edge], book)}
    syms = [f"P{i}.US" for i in range(10)]
    for s in syms:
        tid = f"SWEEP-{s}"
        register(pool, Trial(trial_id=tid, date="2026-01-01", trial_type=TrialType.SWEEP_VARIANT,
                             family=fam, instrument_bar_size=f"{s} 1d",
                             basis="a planted sweep member for the gate's family"))
        resolve(pool, tid, date="2026-01-01", result_summary="dev Sharpe 0.01 over 2000 bars")
    data = {s: _with_signal(_series(SEED + i)) for i, s in enumerate(syms)}
    record = scratch / "data" / "loop_state" / fc.RECORD_NAME
    kw = dict(repo=scratch, grids=grids, single={fam: _edge_rule}, warmup=60, pool_path=pool,
              record_path=record, load=lambda s: data.get(s), versions={})
    row = fc.step(run_on=RUN_ON, **kw)
    trials = [t for t in read(pool) if t.trial_type is TrialType.PHASE_RE_RULING]
    cands, _ = rules.convention_proposals(str(scratch))
    after = fc.convention(fam, grids, fc.read_versions(scratch))
    second = fc.step(run_on="2027-06-01", **kw) if planted else None
    trials2 = [t for t in read(pool) if t.trial_type is TrialType.PHASE_RE_RULING]
    return {"state": row.get("state"), "t": row.get("t"), "applied": row.get("applied"),
            "trials": len(trials), "lines": len(cands), "tiers": [c.tier for c in cands],
            "version_after": after.version, "candidate_unchanged": after.candidate == book,
            "grid_unchanged": list(after.grid) == [book, edge],
            "second_state": (second or {}).get("state"), "trials_after_second": len(trials2),
            "instruments": row.get("instruments"), "reason": row.get("reason")}


def refusal_leg() -> dict:
    from adaptive_apex.research import family_convention as fc
    grids = {"f": ([{"N": 1}, {"N": 2}], {"N": 1})}
    unruled = "versions:\n  f:\n    - {version: 2, candidate: {N: 2}, grid: [{N: 2}], effective: 2027-01-01}\n"
    ruled = "versions:\n  f:\n    - {version: 2, candidate: {N: 2}, grid: [{N: 2}], ruling: ADD-9999, effective: 2027-01-01}\n"
    try:
        fc.load_versions(unruled)
        refused = False
    except fc.FamilyConventionMisuse:
        refused = True
    c = fc.convention("f", grids, fc.load_versions(ruled))
    return {"unruled_refused": refused, "ruled_version": c.version, "ruled_candidate": c.candidate}


def cadence_leg() -> dict:
    from adaptive_apex.research.family_convention import choose_due as due
    fams = ["a", "b"]
    y = 2026
    read_a = {"family": "a", "year": y, "trigger": "yearly", "state": "QUIET"}
    fade = {"b": {"whole_family_fade": True}}
    none = {"a": {"whole_family_fade": None}, "b": {"whole_family_fade": False}}
    return {
        "first": due(fams, [], y),
        "next_family": due(fams, [read_a], y),
        "all_read": due(fams, [read_a, dict(read_a, family="b")], y),
        "new_year": due(fams, [read_a, dict(read_a, family="b")], y + 1),
        "fade_first": due(fams, [read_a], y, fade),
        "fade_once": due(fams, [read_a, {"family": "b", "year": y, "trigger": "fade", "state": "QUIET"}], y, fade),
        "raised_retried": due(fams, [dict(read_a, state="RAISED"), dict(read_a, family="b")], y),
        "fade_none_silent": due(fams, [read_a, dict(read_a, family="b")], y, none),
    }


def run() -> dict:
    real, book = real_leg(), book_leg()
    plant, twin = shipped_leg(True), shipped_leg(False)
    refuse, cad = refusal_leg(), cadence_leg()
    p = real["planted"]
    inv = {
        "I1": book["not_the_book"] == [] and book["bare_candidate_reads"] == 0,
        "I2": real["moves"] == 4 and real["family_years"] == 278 and real["per_decade"] <= 1.0
              and real["effect_mean"] >= -2 * real["effect_se"],
        "I3": p["0.02"]["share"] >= 0.70 and p["0.04"]["share"] >= 0.90,
        "I4": plant["state"] == "MARKED" and plant["applied"] is False and plant["trials"] == 1
              and plant["lines"] == 1 and plant["tiers"] == ["P1"] and plant["version_after"] == 1
              and plant["candidate_unchanged"] and plant["grid_unchanged"],
        "I5": twin["state"] == "QUIET" and twin["trials"] == 0 and twin["lines"] == 0,
        "I6": refuse["unruled_refused"] and refuse["ruled_version"] == 2 and refuse["ruled_candidate"] == {"N": 2},
        "I7": cad["first"] == ("a", "yearly") and cad["next_family"] == ("b", "yearly")
              and cad["all_read"] is None and cad["new_year"] == ("a", "yearly")
              and cad["fade_first"] == ("b", "fade") and cad["fade_once"] is None
              and cad["raised_retried"] == ("a", "yearly") and cad["fade_none_silent"] is None,
        "I8": plant["second_state"] == "MARKED" and plant["trials_after_second"] == 1,
    }
    bad = sorted(k for k, v in inv.items() if not v)
    return {"verdict": "GREEN" if not bad else "RED " + ",".join(bad), "invariants": inv,
            "real": real, "book": book, "planted_family": plant, "twin_family": twin,
            "refusal": refuse, "cadence": cad, "r24": R24}


def main(argv: List[str] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--record", action="store_true",
                    help="write the run as the dated record (refused if it exists)")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    res = run()
    text = json.dumps(res, indent=1, sort_keys=True, default=str)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
