"""The break-test gate for `adaptive_apex/research/creation_completeness.py`.

Addendum 767 Part 2 (Hussain, raised 2026-10-16): the creation loop judges a
strategy's information completeness (the §E form) before it judges or passes
it. The research is `research/R-CREATION-COMPLETENESS.md`; its §0
pre-registration fixes the invariants below BEFORE they were run.

PLANTS, each with a twin that must NOT fire, over `--seeds` seeds:

  I1  a COMPLETE form (every field stated, R1-based, consistent, candidate in
      its sweep) is never held                         — zero false holds
  I2  a form missing one field is named, by that field, never passed
  I3  a field the spec omits and §E15a supplies is filled FROM the
      convention (source `convention`, the convention's citation), never from
      an author string; and a field the spec states wins over the convention
  I4  SPEC SILENT is named as a specification gap
  I5  a value without an R1 basis is named; a basis outside R1's forms is named
  I6  a time/target E10 beside a conditional E11 is named; the twin is not
  I7  a candidate outside its sweep is named; the twin is not
  I8  the as-built presence check (spawn's R-CL-24 blank test) run through the
      same plants MUST go RED: it is the check that cannot see I4-I7, and a
      gate that read GREEN for it would be a gate that could not tell the two
      apart

LIVE REPLAY (recorded, never a gate): every family's form as the loop builds
it today — `E_FIELDS` + `E_COMMON`, E15 from `run_specifications.GRIDS`, the
six §E15a families' conventions cited — classified per field, and the share of
the real pass ledger and judged rows each finding would hold.

    py -3.14 scripts/mc_creation_completeness.py [--seeds 20] [--n 200]

Writes `artifacts/mc_creation_completeness.json`. Exit 0 GREEN, 1 RED.
DETERMINISM: seeded `random.Random`; no clock (the run date is an argument).
"""

from __future__ import annotations

import argparse
import ast
import collections
import json
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.research import creation_completeness as cc   # noqa: E402

FIELDS = cc.FORM_FIELDS
FAMILIES_WITH_CONVENTION = ("breakout", "ma_cross", "ts_momentum",
                            "stretch_reversion", "rsi_reversion", "seasonality")
FAMILIES_WITHOUT = ("macd", "stoch_rsi", "hull_ma", "vcp", "divergence")


# --------------------------------------------------------------- generators
def _rand_cfg(rng):
    return {"N": rng.choice((10, 20, 50, 100)), "k": rng.choice((1.5, 2.0))}


def _complete(rng, family):
    grid = [_rand_cfg(rng) for _ in range(rng.randint(2, 6))]
    cand = rng.choice(grid)
    hold = rng.random() < 0.5
    form = {
        "E9_entry": cc.Field(f"signal({cand['N']}) > {cand['k']}", cc.FROM_SPEC,
                             "primary source cited", "Author (1999), p. 4"),
        "E10_exit": cc.Field(f"fixed {cand['N']}-bar hold" if hold
                             else f"signal({cand['N']}) <= 0", cc.FROM_SPEC,
                             "chosen a priori", "the effect has no natural end"),
        "E11_holding": cc.Field(f"{cand['N']} bars, the time barrier" if hold
                                else "while entry holds, re-evaluated each bar",
                                cc.FROM_SPEC, "chosen a priori", "follows E10"),
        "E12_lookback": cc.Field(f"N={cand['N']}", cc.FROM_SPEC,
                                 "derived from data", "the rule's own window"),
        "E13_sizing": cc.Field("full notional long/flat", cc.FROM_SPEC,
                               "chosen a priori", "E13: base fraction only"),
        "E14_benchmark": cc.Field("holding the instrument", cc.FROM_SPEC,
                                  "chosen a priori", "KC1 needs a denominator"),
        "E15_candidate": cc.Field(cc.canonical(cand), cc.FROM_SPEC,
                                  "primary source cited", "the cited setting"),
        "E15_sweep": cc.Field(cc.sweep_text(grid), cc.FROM_SPEC,
                              "chosen a priori", "the grid KC4 deflates over"),
    }
    return form


def _assess(form, family, assessor):
    return assessor(family, form,
                    convention_exists=family in FAMILIES_WITH_CONVENTION)


def presence_only(family, form, *, convention_exists):
    """The as-built check (spawn's R-CL-24): a field is refused only if blank."""
    finds = tuple(cc.Finding(n, cc.BLANK, "blank") for n in FIELDS
                  if not str((form.get(n) or cc.Field()).value or "").strip())
    return cc.Assessment(family, cc.COMPLETE if not finds else cc.INCOMPLETE,
                         finds, dict(form))


# ------------------------------------------------------------------- plants
def run_plants(seed, n, assessor):
    rng = random.Random(seed)
    fails = collections.Counter()
    fams = FAMILIES_WITH_CONVENTION + FAMILIES_WITHOUT
    for _ in range(n):
        fam = rng.choice(fams)
        base = _complete(rng, fam)
        # I1
        if _assess(base, fam, assessor).verdict != cc.COMPLETE:
            fails["I1 complete form held"] += 1
        # I2
        drop = rng.choice(FIELDS)
        f2 = dict(base); f2[drop] = cc.Field()
        a2 = _assess(f2, fam, assessor)
        if a2.verdict == cc.COMPLETE or drop not in a2.missing():
            fails["I2 missing field not named"] += 1
        # I3 — convention fill and RULE 1 (only meaningful for the real module)
        if assessor is cc.assess and fam in FAMILIES_WITH_CONVENTION:
            omit = rng.choice(FIELDS)
            conv = cc.Convention(fam, f"E15a {fam}", "primary source cited",
                                 "the family's cited parameterisation",
                                 {omit: f"CONVENTION-{omit}"})
            spec = dict(base); spec[omit] = cc.Field()
            built = cc.build_form(fam, spec, conv)
            got = built[omit]
            if (got.source != cc.FROM_CONVENTION or got.value != f"CONVENTION-{omit}"
                    or f"E15a {fam}" not in got.basis):
                fails["I3 omitted field not filled from the convention"] += 1
            kept = cc.build_form(fam, base, conv)[omit]
            if kept.value != base[omit].value or kept.source != cc.FROM_SPEC:
                fails["I3 convention overrode a stated spec field (RULE 1)"] += 1
        # I4
        f4 = dict(base); s = rng.choice(FIELDS)
        f4[s] = cc.Field(cc.SPEC_SILENT, cc.FROM_SPEC, cc.SPEC_SILENT, "")
        a4 = _assess(f4, fam, assessor)
        if not any(x.field == s and x.kind == cc.SPEC_SILENT_GAP for x in a4.findings):
            fails["I4 SPEC SILENT not named"] += 1
        # I5
        f5 = dict(base); b = rng.choice(FIELDS)
        f5[b] = cc.Field(base[b].value, cc.FROM_SPEC, "", "")
        if b not in _assess(f5, fam, assessor).missing():
            fails["I5 unbased value not named"] += 1
        f5b = dict(base)
        f5b[b] = cc.Field(base[b].value, cc.FROM_SPEC, "seemed right", "x")
        if b not in _assess(f5b, fam, assessor).missing():
            fails["I5 non-R1 basis not named"] += 1
        # I6 with twin
        f6 = dict(base)
        f6["E10_exit"] = cc.Field("fixed 10-bar hold", cc.FROM_SPEC,
                                  "chosen a priori", "no natural end")
        f6["E11_holding"] = cc.Field("while entry holds, re-evaluated each bar",
                                     cc.FROM_SPEC, "chosen a priori", "x")
        if not any(x.kind == cc.CONTRADICTION for x in _assess(f6, fam, assessor).findings):
            fails["I6 E11/E10 contradiction not named"] += 1
        t6 = dict(f6)
        t6["E11_holding"] = cc.Field("10 bars, the time barrier", cc.FROM_SPEC,
                                     "chosen a priori", "follows E10")
        if any(x.kind == cc.CONTRADICTION for x in _assess(t6, fam, assessor).findings):
            fails["I6 twin: consistent hold named as a contradiction"] += 1
        # I7 with twin
        f7 = dict(base)
        f7["E15_candidate"] = cc.Field("N=999,k=9.9", cc.FROM_SPEC,
                                       "primary source cited", "x")
        if not any(x.kind == cc.CANDIDATE_NOT_IN_SWEEP
                   for x in _assess(f7, fam, assessor).findings):
            fails["I7 off-sweep candidate not named"] += 1
        if any(x.kind == cc.CANDIDATE_NOT_IN_SWEEP
               for x in _assess(base, fam, assessor).findings):
            fails["I7 twin: in-sweep candidate named"] += 1
    return dict(fails)


# -------------------------------------------------------------- live replay
def _loop_tables():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    out = {}
    for node in ast.parse(src).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in ("E_FIELDS", "E_COMMON", "EFFECTS")):
            out[node.targets[0].id] = ast.literal_eval(node.value)
    return out


def live_replay():
    import run_specifications as rs
    t = _loop_tables()
    per_family = {}
    for _eff, fam in t["EFFECTS"]:
        raw = {**t["E_COMMON"], **t["E_FIELDS"].get(fam, {})}
        # The form AS BUILT: values only — the loop's table carries no basis.
        spec = {k: cc.Field(str(v), cc.FROM_SPEC) for k, v in raw.items()}
        grid, cand = rs.GRIDS[fam]
        conv = None
        if fam in FAMILIES_WITH_CONVENTION:
            conv = cc.Convention(fam, f"E15a {fam}", "primary source cited",
                                 "Strategy-Intake-Feasibility-Checklist.md E15a",
                                 {"E15_candidate": cc.canonical(cand),
                                  "E15_sweep": cc.sweep_text(grid)})
        form = cc.build_form(fam, spec, conv)
        a = cc.assess(fam, form, convention_exists=conv is not None)
        per_family[fam] = {"verdict": a.verdict,
                           "kinds": sorted({f.kind for f in a.findings}),
                           "fields": cc.classify(a),
                           "findings": [vars(f) for f in a.findings]}

    def rows(p):
        p = REPO / p
        return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()] \
            if p.exists() else []

    def tally(rs_, label):
        held = collections.Counter(); kinds = collections.Counter()
        for r in rs_:
            pf = per_family.get(r.get("family"))
            if pf is None:
                held["no form for family"] += 1
                continue
            if pf["verdict"] != cc.COMPLETE:
                held["held"] += 1
            for k in pf["kinds"]:
                kinds[k] += 1
        return {"set": label, "n": len(rs_), "would_be_held": held.get("held", 0),
                "no_form": held.get("no form for family", 0), "by_kind": dict(kinds)}

    passes = rows("data/loop_state/bg_passes.jsonl")
    judged = rows("data/loop_state/bg_failures.jsonl")
    return {"per_family": per_family,
            "passes": tally(passes, "bg_passes.jsonl"),
            "judged": tally(judged, "bg_failures.jsonl"),
            "presence_only_held": {
                "passes": sum(1 for r in passes if per_family.get(r.get("family"), {})
                              .get("fields") and any(
                                  v == "author_only" and k not in ("E15_candidate", "E15_sweep")
                                  for k, v in per_family[r["family"]]["fields"].items())),
                "note": "the as-built blank check refuses only E9-E14 blanks; the "
                        "loop's table fills every one, so it holds nothing"}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--first-seed", type=int, default=20261016)
    ap.add_argument("--out", default=str(REPO / "artifacts" / "mc_creation_completeness.json"))
    args = ap.parse_args(argv)

    seeds = [args.first_seed + i for i in range(args.seeds)]
    real = {s: run_plants(s, args.n, cc.assess) for s in seeds}
    presence = {s: run_plants(s, args.n, presence_only) for s in seeds}
    real_fails = {s: f for s, f in real.items() if f}
    presence_caught = all(bool(f) for f in presence.values())
    presence_kinds = sorted({k for f in presence.values() for k in f})
    gates_pinned = cc.GATES is False
    green = not real_fails and presence_caught and gates_pinned

    out = {"gate": "mc_creation_completeness", "verdict": "GREEN" if green else "RED",
           "seeds": seeds, "n_per_seed": args.n,
           "I1_I7_failures_by_seed": real_fails,
           "I8_presence_only_red_on_every_seed": presence_caught,
           "I8_presence_only_failed_invariants": presence_kinds,
           "gates_constant_false": gates_pinned,
           "live_replay": live_replay(),
           "role": "RECORDED: the live replay selects nothing and gates nothing"}
    # The record never overwrites one that says something else (CL-232):
    # a differing run goes to scratch, with how to keep it.
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True), args.out)
    print(f"{out['verdict']}: I1-I7 failures on {len(real_fails)} of {len(seeds)} seeds; "
          f"presence-only RED on every seed: {presence_caught} ({presence_kinds})")
    lr = out["live_replay"]
    print("live passes:", lr["passes"])
    print("live judged:", lr["judged"])
    for fam, v in lr["per_family"].items():
        print(f"  {fam:18s} {v['verdict']:10s} {v['kinds']}")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
