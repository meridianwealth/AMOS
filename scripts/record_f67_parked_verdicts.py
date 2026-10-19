"""Record martingale_dca's past judged rows as verdicts on a DIFFERENT rule.

F67 / R-F67-1 (RULED by Hussain, ledger addendum 797, verbatim "yes for
both"): martingale_dca is PARKED as untestable under full-or-flat sizing,
"its 63 past rows are recorded as verdicts on a different rule, nothing
deleted". This writes that record. It reads the judged stores and the KC4 pool
and changes neither: the stores are append-only and every row stays where it
is. A reader who meets a martingale_dca row looks here to learn that the rule
it judged was buy-and-hold with sell-and-rebuy churn, not a martingale.

It also records CL-206's trial-count finding by id: every
`SWEEP-MARTINGALE_DCA-...-STEP0.1-...` sweep variant in the pool duplicates
the `STEP0.05` id with the same take, instrument, interval and run date (the
rule never read `step`).

    py -3.14 scripts/record_f67_parked_verdicts.py [--root .]

Writes `artifacts/f67_martingale_dca_verdicts.json`, once: `write_record`
refuses to overwrite a record that says something else. No clock.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

FAMILY = "martingale_dca"
JUDGED = ("data/loop_state/bg_failures.jsonl", "data/loop_state/bg_passes.jsonl")
POOL = "data/trials/kc4_pool.jsonl"


def _rows(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def build(root: str) -> dict:
    rows = []
    for rel in JUDGED:
        for r in _rows(os.path.join(root, rel)):
            if r.get("family") != FAMILY:
                continue
            rows.append({
                "store": rel, "strategy_id": r.get("strategy_id"),
                "batch_id": r.get("batch_id"), "instrument": r.get("instrument"),
                "interval": r.get("interval"), "run_on": r.get("run_on"),
                "judgement": r.get("judgement"),
                "final_pass": r.get("final_pass"),
                "effective_trials": r.get("effective_trials"),
                "run_id": (r.get("record") or {}).get("run_id")})
    ids = set()
    for t in _rows(os.path.join(root, POOL)):
        tid = (t.get("trial_id") or "")
        if tid.upper().startswith("SWEEP-MARTINGALE_DCA-") and "-STEP0.1-" in tid.upper():
            ids.add(tid)
    dups = sorted({"duplicate": d, "of": d.replace("-STEP0.1-", "-STEP0.05-")}.items()
                  for d in ids)
    dups = [dict(x) for x in dups]
    return {
        "record": "f67_martingale_dca_verdicts",
        "family": FAMILY,
        "ruling": "R-F67-1, RULED by Hussain 2026-10-19, ledger addendum 797 "
                  "(verbatim \"yes for both\"): park as untestable under "
                  "full-or-flat sizing; the family stays admitted; its past rows "
                  "are recorded as verdicts on a different rule, nothing deleted",
        "the_rule_these_rows_judged": (
            "scripts/run_specifications.py r_martingale_dca before F67: long at "
            "once when flat; out once the close is `take` above the 63-bar "
            "trough; back in the next bar. Buy-and-hold with sell-and-rebuy "
            "churn: in the market 99.1% / 94.1% / 73.6% of 15m / 1h / daily "
            "bars, return correlation with holding 0.999 / 0.965 / 0.858 "
            "(scripts/mc_cl30_martingale_shape.py, 2026-10-12). NOT a "
            "martingale: it never scaled and never read `step`."),
        "the_strategy_it_was_named_for": (
            "S268: a baseline buy, then successively larger safety orders at "
            "deeper drawdowns, sold above the average cost. Measured off the "
            "judge by scripts/mc_f67_martingale_ladder.py "
            "(artifacts/mc_f67_martingale_ladder.json)."),
        "judged_rows": rows,
        "judged_rows_count": len(rows),
        "passes": sum(1 for r in rows if r.get("final_pass")),
        "cl206_duplicate_sweep_trials": dups,
        "cl206_duplicate_sweep_trials_count": len(dups),
        "cl206_note": ("every judged row's effective_trials reads 2: the "
                       "trial clustering merged each duplicate with its twin, "
                       "so the deflation's effective count was not inflated; "
                       "the pool's NOMINAL registrations were"),
        "stores_changed": "none",
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(REPO),
                    help="the tree whose data/ stores are read")
    ap.add_argument("--out", default=str(REPO / "artifacts" / "f67_martingale_dca_verdicts.json"))
    args = ap.parse_args(argv)
    out = build(args.root)
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True), args.out)
    print(f"{out['judged_rows_count']} judged rows ({out['passes']} passes), "
          f"{out['cl206_duplicate_sweep_trials_count']} duplicate sweep trial ids")
    return 0


if __name__ == "__main__":
    sys.exit(main())
