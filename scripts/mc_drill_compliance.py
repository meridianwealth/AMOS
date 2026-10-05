"""MC gate — how should the FIX DRILL reach the agent so it is followed by
default? (research/R-DRILL-default.md, 2026-10-05)

THE MODEL. A row passes through the 19 steps of the drill
(HANDOVER_2026-10-05_fix_loop_agent.md §2). Under each DELIVERY MODE a step
is skipped with a probability:

  PROSE_VAULT      the drill lives in a vault file the agent is not shown by
                   default (the vault CLAUDE.md was not loaded this session —
                   measured): the agent follows what it remembers, s = 0.35
  PROSE_LOADED     the drill is in an auto-loaded file (repo CLAUDE.md): the
                   rules are in context; this session skipped R4 step 6 on 2 of
                   ~7 defect claims while R4 sat in the loaded CLAUDE.md
                   (derived from the record), s = 0.12 per step
  POINTER_BANNER   PROSE_LOADED + a short pause-point banner at the TOP of the
                   register naming the drill and the queue command (checklists
                   at a pause point, Haynes 2009; position, Liu 2024), s = 0.07
  TOOL_ENFORCED    the steps that leave an artefact are refused by the tool if
                   the artefact is absent (poka-yoke): those steps skip only
                   by BYPASSING the tool, s = 0.02 (e9eec58: one gate bypassed
                   in ~15 commits this session, halved because a refusal is
                   louder than an ungated chain); prose-only steps as
                   POINTER_BANNER
  ENFORCED_AUDITED TOOL_ENFORCED + the checker audits the artefacts of every
                   recorded row nightly and reopens on a missing one (catch
                   0.9, a priori): a skip becomes REWORK, not a shipped row

Of the 19 steps, 11 leave an artefact a tool can check (take, inventory
call, research note, measurement leg, plant, simulation, agreement line,
prove, addendum + citations, commit, record); 8 are judgement (route, name the
gap, classify, reconcile, break-test, build the gap, watch, learn).
CONSEQUENCES of a skip (a priori, sourced): plant or prove skipped -> the fix
is wrong with p 0.2 (Yin 2011); route, research, reconcile or name-the-gap
skipped -> the wrong gap is built with p 0.3 (this session: 2 of 6 misreadings
traced to a skipped route step); classify skipped -> a HALT-class act is taken
without a ruling with p q = 0.15 (the share of rows on the money path or a new
number, a priori).

MEASURED per mode over `--rows`: rows with every step done, wrong fixes
shipped, wrong gaps built, unruled HALT-class acts, rework rows.

PLANTS (R-24 (a)): --plant-no-skip (s = 0 everywhere) must give every mode a
perfect row rate -> RED (plant seen): the difference between modes rests on
skipping being real. --plant-audit-blind (the audit catches nothing) must
give ENFORCED_AUDITED the same shipped-wrong count as TOOL_ENFORCED -> RED.
Seeded; no clock; exit 1 on a plant seen.
"""
from __future__ import annotations

import argparse
import json
import os
import random

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-no-skip: with no skipping every mode is perfect -> RED (plant seen)",
            "--plant-audit-blind: an audit that catches nothing equals TOOL_ENFORCED -> RED (plant seen)"],
    "green": ["the unplanted run: complete rows, wrong fixes, wrong gaps, unruled HALT acts and rework per mode; exit 0"],
    "same_path": "the same rows and draws under each delivery mode",
    "seeds": {"fixed": [20261005], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_drill_compliance.json")
ARTEFACT = ["take", "inventory", "research", "measure", "plant", "simulate", "agreement",
            "prove", "record_addendum", "commit", "link"]
JUDGEMENT = ["route", "name_gap", "classify", "reconcile", "break_test", "build_gap", "watch", "learn"]
MODES = {
    "PROSE_VAULT": (0.35, 0.35, 0.0),
    "PROSE_LOADED": (0.12, 0.12, 0.0),
    "POINTER_BANNER": (0.07, 0.07, 0.0),
    "TOOL_ENFORCED": (0.02, 0.07, 0.0),
    "ENFORCED_AUDITED": (0.02, 0.07, 0.9),
    # + the four judgement steps that CAN leave an artefact are made to (the
    # R4 claim with file and quote; the gap paragraph; the reconciliation
    # section; the HALT classification line) — presence checked, quality not
    "AUDITED_JUDGEMENT_ARTEFACTS": (0.02, 0.07, 0.9),
}
JUDGEMENT_WITH_ARTEFACT = ["route", "name_gap", "reconcile", "classify"]
W_FIX, W_GAP, Q_HALT = 0.2, 0.3, 0.15


def run_row(rng, s_art, s_judge, audit, judge_art=False):
    art = ARTEFACT + (JUDGEMENT_WITH_ARTEFACT if judge_art else [])
    judge = [j for j in JUDGEMENT if not (judge_art and j in JUDGEMENT_WITH_ARTEFACT)]
    skipped = {st for st in art if rng.random() < s_art} | {st for st in judge if rng.random() < s_judge}
    rework = False
    if audit and skipped & set(art) and rng.random() < audit:
        rework = True               # the audit reopened it; the missing artefact is made
        skipped -= set(art)
    wrong_fix = bool(skipped & {"plant", "prove"}) and rng.random() < W_FIX
    wrong_gap = bool(skipped & {"route", "research", "reconcile", "name_gap"}) and rng.random() < W_GAP
    halt = "classify" in skipped and rng.random() < Q_HALT
    return {"complete": not skipped, "wrong_fix": wrong_fix, "wrong_gap": wrong_gap,
            "halt_unruled": halt, "rework": rework}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261005)
    ap.add_argument("--rows", type=int, default=20000)
    ap.add_argument("--plant-no-skip", action="store_true")
    ap.add_argument("--plant-audit-blind", action="store_true")
    args = ap.parse_args()
    out = {}
    for mode, (sa, sj, audit) in MODES.items():
        rng = random.Random(f"{args.seed}:{mode}")    # same seed per mode; draws differ by mode's skips
        if args.plant_no_skip:
            sa = sj = 0.0
        if args.plant_audit_blind:
            audit = 0.0
        tot = {"complete": 0, "wrong_fix": 0, "wrong_gap": 0, "halt_unruled": 0, "rework": 0}
        for _ in range(args.rows):
            r = run_row(rng, sa, sj, audit, judge_art=(mode == "AUDITED_JUDGEMENT_ARTEFACTS"))
            for k in tot:
                tot[k] += int(r[k])
        out[mode] = {k: round(v / args.rows * 100, 2) for k, v in tot.items()}   # per 100 rows
    print(f"seed {args.seed}; {args.rows} rows per mode; figures per 100 rows")
    print(f"{'mode':18} {'complete':>9} {'wrong_fix':>10} {'wrong_gap':>10} {'halt_unruled':>13} {'rework':>8}")
    for m, r in out.items():
        print(f"{m:18} {r['complete']:>9} {r['wrong_fix']:>10} {r['wrong_gap']:>10} {r['halt_unruled']:>13} {r['rework']:>8}")
    red = False
    if args.plant_no_skip:
        red = all(r["complete"] == 100.0 for r in out.values())
        print("PLANT " + ("RED (plant seen): without skipping every mode is perfect" if red else "MISSED"))
    if args.plant_audit_blind:
        red = abs(out["ENFORCED_AUDITED"]["wrong_fix"] - out["TOOL_ENFORCED"]["wrong_fix"]) < 0.5
        print("PLANT " + ("RED (plant seen): a blind audit adds nothing over enforcement" if red else "MISSED"))
    os.makedirs(os.path.join(REPO, "artifacts"), exist_ok=True)
    path = os.path.join(REPO, OUT)
    prev = []
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding="utf-8"))
            prev = prev if isinstance(prev, list) else [prev]
        except (OSError, ValueError):
            prev = []
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(prev + [{"seed": args.seed, "rows": args.rows, "modes": MODES,
                           "plants": {"no_skip": args.plant_no_skip, "audit_blind": args.plant_audit_blind},
                           "per_100_rows": out}], fh, indent=1)
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
