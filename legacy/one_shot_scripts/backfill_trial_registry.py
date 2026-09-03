"""Fold the measurements that predate the registry into the KC4 trial pool.

**RETROSPECTIVE BY CONSTRUCTION, AND SAID SO ON EVERY ROW.** These runs
happened before `research/trial_registry` existed. They consumed looks at the
data whether or not anything recorded them, so leaving them out understates
the pool and flatters every deflation computed against it. Folding them in as
prospective would claim an ordering that did not happen. So every row this
writes is branded `REGISTERED_RETROSPECTIVELY` and can never be mistaken for
evidence that a question preceded its answer.

**THE COUNT THIS PRODUCES IS A FLOOR, NOT A TOTAL.** One `episode` trial is
written per recorded measurement. The sweeps INSIDE each of those runs are not
counted here — several measurements report "5 configurations compared" in
their own `n_trials` field, and one family's grid runs to 18 variants. Those
are `sweep variant` trials that nobody registered and that this script cannot
reconstruct from the post-test record, because the record keeps the comparison
count but not the identity of each comparison.

So: the pool after this backfill is larger than the 5 the estate was
deflating against, and still smaller than the truth. Both facts are stated on
every run rather than left for a reader to infer.

Idempotent: a trial id already present is skipped, so re-running adds nothing.

Usage:
    python scripts/backfill_trial_registry.py --recorded-on 2026-08-27
    python scripts/backfill_trial_registry.py --recorded-on 2026-08-27 --dry-run
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from adaptive_apex.research.trial_registry import (  # noqa: E402
    Trial, TrialRegistryMisuse, TrialType, count, prospective_fraction,
    read, register_retrospectively)

REPO = pathlib.Path(__file__).resolve().parents[1]
BACKTESTS = REPO / "data" / "backtests"
REGISTRY = REPO / "data" / "trials" / "kc4_pool.jsonl"


def _rows():
    """The last post-test row per strategy — the standing measurement."""
    for path in sorted(BACKTESTS.rglob("post_test.jsonl")):
        lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if not lines:
            continue
        yield path, json.loads(lines[-1])


def _summarise(measured: dict) -> str:
    """A one-line result, preferring the figures a reader would check first."""
    for key in ("deflated_t_and_pbo", "net_vs_benchmark", "cross_asset_majority"):
        value = measured.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()[:220]
    return "measured; no headline figure recorded in the post-test row"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recorded-on", required=True,
                    help="the date this backfill is being recorded, threaded "
                         "in rather than read from the clock")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    before = count(REGISTRY)
    existing = {t.trial_id for t in read(REGISTRY)}

    written = skipped = refused = 0
    sweeps_named = 0
    for path, row in _rows():
        sid = row.get("strategy_id") or path.parent.name
        trial_id = f"{sid}-{row.get('run_id', 'unknown')}"
        if trial_id in existing:
            skipped += 1
            continue
        measured = row.get("measured") or {}
        n_trials = measured.get("n_trials")
        if isinstance(n_trials, str) and n_trials.strip():
            sweeps_named += 1
        trial = Trial(
            trial_id=trial_id,
            date=str(row.get("recorded_on") or args.recorded_on),
            trial_type=TrialType.EPISODE,
            basis=("backfilled from the post-test record that predates the "
                   f"trial registry; source {path.relative_to(REPO)}, "
                   f"code_hash {row.get('code_hash')}, data_snapshot_hash "
                   f"{row.get('data_snapshot_hash')}"),
            strategy_id=sid,
            result_summary=_summarise(measured),
        )
        if args.dry_run:
            written += 1
            continue
        try:
            register_retrospectively(REGISTRY, trial)
            written += 1
        except TrialRegistryMisuse as exc:
            refused += 1
            print(f"  REFUSED {trial_id}: {exc}")

    after = before if args.dry_run else count(REGISTRY)
    frac = prospective_fraction(REGISTRY)

    print()
    print("KC4 trial pool" + (" (DRY RUN, nothing written)" if args.dry_run else ""))
    print(f"  registry            {REGISTRY.relative_to(REPO)}")
    print(f"  trials before       {before}")
    print(f"  written             {written}")
    print(f"  skipped (present)   {skipped}")
    print(f"  refused             {refused}")
    print(f"  trials after        {after}")
    if frac is not None:
        print(f"  prospective share   {frac:.1%}")
    print()
    print("  THE COUNT IS A FLOOR. One episode per recorded measurement; the")
    print(f"  sweep variants inside them are NOT counted, and {sweeps_named} of the")
    print("  measurements report a comparison count of their own that this")
    print("  script cannot reconstruct into individual trials.")
    print("  The estate was deflating against 5.")


if __name__ == "__main__":
    main()
