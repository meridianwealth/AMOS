"""The break-test gate for F88 / CL-298 (RULED, ledger addendum 799).

The creation loop records the full §E form, assessed in shadow before the
judge, and gates nothing. Research: `research/R-F88-creation-form.md`; §0
fixed these invariants before the first run.

PLANTS, each with a twin, over every hunted family and `--seeds` seeds of
randomised perturbation (which field, which family):

  P1  the shipped form of every family is COMPLETE except the families whose
      candidate basis is stated nowhere, which read exactly NO_BASIS on E12
      and E15 (the twin: those same families are named, never passed)
  P2  remove any one field's basis -> NO_BASIS named by THAT field; the twin
      (basis kept) names nothing new
  P3  restore the common "while entry holds" E11 on a fixed-hold or target
      family -> CONTRADICTION; the twin (the rule's own E11) names none
  P4  a candidate moved out of its sweep -> CANDIDATE_NOT_IN_SWEEP; the twin
      (in its sweep) names none
  P5  the digest is deterministic and moves with any value, source or basis
  P6  GATES is False; a record claiming otherwise does not build, and the
      builder never raises

BEFORE / AFTER ON THE LIVE STORES (recorded, never a gate): every judged row
and pass, read against the form its family carried BEFORE F88 (HEAD's tables:
no basis anywhere, the common E11 everywhere) and AFTER (`form_record`).

    py -3.14 scripts/mc_f88_creation_form.py [--seeds 20] [--root .]

Writes `artifacts/mc_f88_creation_form.json`. Exit 0 GREEN, 1 RED. No clock.
"""

from __future__ import annotations

import argparse
import ast
import collections
import json
import os
import pathlib
import random
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.loop_background as lb  # noqa: E402
from adaptive_apex.research import creation_completeness as cc  # noqa: E402
from adaptive_apex.research import creation_form as cf  # noqa: E402

AUTHOR_OWES = set()   # F92 / CL-328: all three now based (RULED)
FIXED_HOLD = ("seasonality", "martingale_dca", "volume_spike", "vrp_timing")


def _kw(fam, **over):
    fb = lb.FORM_BASIS.get(fam, {})
    grid, cand = lb.rs.GRIDS[fam]
    effect = next((e for e, f in lb.EFFECTS if f == fam), fam)

    def cit(n):
        try:
            from adaptive_apex.research import known_knowns as kk
            return kk.by_name(n).citation
        except Exception:                               # noqa: BLE001
            return None
    kw = dict(family=fam, effect=effect, e_common=lb.E_COMMON,
              e_fields=lb.E_FIELDS.get(fam, {}),
              candidate_basis=fb.get("candidate"), e11_basis=fb.get("E11"),
              grid=list(grid), candidate=dict(cand), ku_hyps=lb.KU_HYPS,
              kk_citation=cit)
    kw.update(over)
    return kw


def _named(rec):
    return {(x["field"], x["kind"]) for x in rec.get("findings") or ()}


def plants(seed):
    rnd = random.Random(seed)
    fails = []
    fams = [f for _, f in lb.EFFECTS]
    # P1
    for fam in fams:
        rec = lb.form_record(fam)
        want = ({("E12_lookback", "NO_BASIS"), ("E15_candidate", "NO_BASIS")}
                if fam in AUTHOR_OWES else set())
        if _named(rec) != want:
            fails.append(("P1", fam, sorted(_named(rec))))
    complete = [f for f in fams if f not in AUTHOR_OWES]
    # P2: strip one field's basis
    fam = rnd.choice(complete)
    form, _ = cf.build(**_kw(fam))
    name = rnd.choice(cc.FORM_FIELDS)
    f = form[name]
    form[name] = cc.Field(value=f.value, source=f.source, basis_form="", basis="")
    a = cc.assess(fam, form, convention_exists=True)
    if (name, "NO_BASIS") not in {(x.field, x.kind) for x in a.findings}:
        fails.append(("P2", fam, name))
    twin, _ = cf.build(**_kw(fam))
    if cc.assess(fam, twin, convention_exists=True).findings:
        fails.append(("P2-twin", fam))
    # P3
    fam = rnd.choice(FIXED_HOLD)
    e = dict(lb.E_FIELDS[fam]); e.pop("E11_holding", None)
    if ("E11_holding", "CONTRADICTION") not in _named(cf.record(**_kw(fam, e_fields=e))):
        fails.append(("P3", fam))
    if any(k == "CONTRADICTION" for _, k in _named(lb.form_record(fam))):
        fails.append(("P3-twin", fam))
    # P4
    fam = rnd.choice(complete)
    grid, cand = lb.rs.GRIDS[fam]
    moved = {k: (v * 7 + 1 if isinstance(v, (int, float)) and not isinstance(v, bool) else v)
             for k, v in cand.items()}
    if moved == cand:
        moved = dict(cand, __planted__=1)
    if ("E15_candidate", "CANDIDATE_NOT_IN_SWEEP") not in _named(cf.record(**_kw(fam, candidate=moved))):
        fails.append(("P4", fam))
    # P5
    fam = rnd.choice(fams)
    d1, d2 = lb.form_record(fam)["digest"], lb.form_record(fam)["digest"]
    alt = cf.record(**_kw(fam, candidate_basis=("chosen a priori", f"planted {seed}")))
    if d1 != d2 or alt["digest"] == d1:
        fails.append(("P5", fam))
    # P6
    if cc.GATES is not False:
        fails.append(("P6", "GATES"))
    if cf.record(family=fam).get("verdict") != "UNBUILT":
        fails.append(("P6", "never-raise"))
    return fails


def _rows(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def before_tables():
    """HEAD's loop tables BEFORE F88, parsed (never imported)."""
    src = subprocess.check_output(
        ["git", "show", "a5943ed:scripts/loop_background.py"], cwd=REPO).decode("utf-8")
    vals = {}
    for n in ast.parse(src).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in (
                "E_FIELDS", "E_COMMON"):
            vals[n.targets[0].id] = ast.literal_eval(n.value)
    return vals


def before_after(root):
    old = before_tables()
    judged = (_rows(os.path.join(root, "data/loop_state/bg_failures.jsonl"))
              + [dict(r, _pass=True) for r in
                 _rows(os.path.join(root, "data/loop_state/bg_passes.jsonl"))])
    fams = sorted({r.get("family") for r in judged if r.get("family") in lb.rs.GRIDS})
    form_before, form_after = {}, {}
    for fam in fams:
        e_old = {k: v for k, v in old["E_FIELDS"].get(fam, {}).items()}
        # BEFORE: no basis anywhere (none was recorded), the common E11
        b, _ = cf.build(**_kw(fam, e_common=old["E_COMMON"], e_fields=e_old,
                              candidate_basis=None, e11_basis=None,
                              ku_hyps={}, kk_citation=lambda n: None))
        for n in cc.FORM_FIELDS:
            f = b[n]
            b[n] = cc.Field(value=f.value, source=f.source)
        form_before[fam] = cc.assess(fam, b, convention_exists=False)
        form_after[fam] = lb.form_record(fam)
    out = {}
    for label, get in (("before", lambda fam: (form_before[fam].verdict,
                                               {x.kind for x in form_before[fam].findings})),
                       ("after", lambda fam: (form_after[fam]["verdict"],
                                              {x["kind"] for x in form_after[fam]["findings"]}))):
        v, k, kp = collections.Counter(), collections.Counter(), collections.Counter()
        for r in judged:
            fam = r.get("family")
            if fam not in form_after:
                v["unformed family"] += 1
                continue
            verdict, kinds = get(fam)
            v[verdict] += 1
            for kind in kinds:
                k[kind] += 1
                if r.get("_pass"):
                    kp[kind] += 1
        out[label] = {"rows_by_verdict": dict(v), "rows_by_finding_kind": dict(k),
                      "passes_by_finding_kind": dict(kp)}
    out["rows_carrying_a_form_today"] = sum(1 for r in judged if r.get("form"))
    out["judged_rows"] = len(judged)
    out["passes"] = sum(1 for r in judged if r.get("_pass"))
    out["families_after"] = {f: {"verdict": form_after[f]["verdict"],
                                 "findings": sorted(_named(form_after[f]))}
                             for f in fams}
    out["contradictions_before"] = sorted(
        f for f in fams if any(x.kind == "CONTRADICTION" for x in form_before[f].findings))
    out["role"] = "RECORDED: before/after selects nothing and gates nothing"
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--first-seed", type=int, default=20261019)
    ap.add_argument("--root", default=str(REPO),
                    help="the tree whose data/ stores the before/after reads")
    ap.add_argument("--out", default=str(REPO / "artifacts" / "mc_f88_creation_form.json"))
    args = ap.parse_args(argv)
    seeds = [args.first_seed + k for k in range(args.seeds)]
    fails = {s: f for s, f in ((s, plants(s)) for s in seeds) if f}
    green = not fails
    out = {"gate": "mc_f88_creation_form", "verdict": "GREEN" if green else "RED",
           "seeds": seeds, "failures_by_seed": {str(k): v for k, v in fails.items()},
           "gates_constant_false": cc.GATES is False,
           "form_version": cf.FORM_VERSION,
           "before_after": before_after(args.root)}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True, default=str), args.out)
    ba = out["before_after"]
    print(f"{out['verdict']}: plant failures on {len(fails)} of {len(seeds)} seeds")
    print("before:", ba["before"]["rows_by_verdict"], "| after:", ba["after"]["rows_by_verdict"])
    print("contradictions before:", ba["contradictions_before"])
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
