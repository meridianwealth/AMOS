"""F333 / CL-1414: measure the attempt-identity recut on a live store.

Runs the recut as committed at BASE (read with `git show`, never checked out)
and the recut in this tree over the SAME bytes of bg_progress.jsonl, and
records: the census that must NOT move (attempts, hits, passes, presence per
record), the coverage of dates and trial ids per attempt, the span the
records now show, and the store's size and the recut's wall time.

    PYTHONPATH=. py -3.14 research/measure_cl1414_presence_attempts.py \
        --ledger <live>/data/loop_state/bg_progress.jsonl --base <sha> \
        --out artifacts/cl1414_presence_attempts/measure_<date>.json \
        --recut-on <date> --pool <live>/data/trials/kc4_pool.jsonl
"""
from __future__ import annotations

import argparse
import collections
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def _old_module(base: str):
    src = subprocess.run(
        ["git", "show", f"{base}:adaptive_apex/prospecting/presence_seeding.py"],
        capture_output=True, text=True, check=True, encoding="utf-8").stdout
    import types
    m = types.ModuleType("presence_seeding_base")
    exec(compile(src, f"{base}:presence_seeding.py", "exec"), m.__dict__)
    return m


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--recut-on", required=True)
    ap.add_argument("--pool", required=True)
    a = ap.parse_args()

    from adaptive_apex.prospecting import presence as pr
    from adaptive_apex.prospecting import presence_seeding as new

    # One copy of the bytes, so both recuts read the same snapshot.
    def _snapshot(src, suffix):
        # a temp-folder copy, never under artifacts/: both recuts read the
        # same bytes while the live store keeps growing
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as fh:
            fh.write(Path(src).read_bytes())
        return Path(fh.name)
    snap = _snapshot(a.ledger, "_bg_progress.jsonl")
    raw = snap.read_bytes()
    pool = _snapshot(a.pool, "_kc4_pool.jsonl")

    old = _old_module(a.base)
    t0 = time.perf_counter()
    old_recs = old.recut_from_bg_progress(snap, recut_on=a.recut_on)
    t_old = time.perf_counter() - t0
    t0 = time.perf_counter()
    new_recs = new.recut_from_bg_progress(snap, recut_on=a.recut_on,
                                          pool_path=pool)
    t_new = time.perf_counter() - t0

    def census(rs):
        return {(r.family, r.instrument): (r.n_attempts, r.n_hits, r.n_passes,
                                           r.present, r.data_snapshot_hash)
                for r in rs}
    co, cn = census(old_recs), census(new_recs)
    moved = sorted(k for k in set(co) | set(cn) if co.get(k) != cn.get(k))

    atts = [x for r in new_recs for x in r.attempts]
    firsts = collections.Counter(
        "UNRECORDED" if r.first_attempt_on == pr.UNRECORDED else "dated"
        for r in new_recs)
    lasts = collections.Counter(
        "UNRECORDED" if r.last_attempt_on == pr.UNRECORDED else "dated"
        for r in new_recs)
    id_src = collections.Counter()
    for x in atts:
        if not x.trial_id:
            id_src["none"] += 1
        else:
            id_src[x.trial_id_basis] += 1
    multi = [r for r in new_recs if r.n_attempts > 1]
    multi_fully_ided = sum(1 for r in multi if r.n_attempts_unidentified == 0)
    dated_ons = sorted(r.last_attempt_on for r in new_recs
                       if r.last_attempt_on != pr.UNRECORDED)

    d = Path(tempfile.mkdtemp())
    pr.save_records(old_recs, d / "old.json")
    pr.save_records(new_recs, d / "new.json")
    back = pr.load_records(d / "new.json")

    out = {
        "base": a.base, "ledger": a.ledger, "ledger_bytes": len(raw),
        "recut_on": a.recut_on,
        "records_old": len(old_recs), "records_new": len(new_recs),
        "census_moved": len(moved), "census_moved_first": [list(k) for k in moved[:5]],
        "attempts": len(atts),
        "attempts_dated": sum(1 for x in atts if x.at),
        "attempts_with_trial_id": sum(1 for x in atts if x.trial_id),
        "attempts_with_data_as_of": sum(1 for x in atts if x.data_as_of),
        "trial_id_source": dict(id_src),
        "first_attempt_on": dict(firsts), "last_attempt_on": dict(lasts),
        "last_attempt_on_range": [dated_ons[0], dated_ons[-1]] if dated_ons else None,
        "records_dated_recut_day_old": sum(
            1 for r in old_recs if r.first_attempt_on == a.recut_on),
        "multi_attempt_records": len(multi),
        "multi_attempt_records_one_id_per_attempt": multi_fully_ided,
        "attempts_with_strategy_id": sum(1 for x in atts if x.strategy_id),
        "attempts_sharing_a_screen_trial": sum(
            v - 1 for v in collections.Counter(
                x.trial_id for x in atts if x.trial_id).values() if v > 1),
        "unidentified_by_stamp": dict(collections.Counter(
            ("stamped" if x.at else "unstamped") for x in atts
            if not x.trial_id)),
        "store_bytes_old": (d / "old.json").stat().st_size,
        "store_bytes_new": (d / "new.json").stat().st_size,
        "round_trip_equal": back == new_recs,
        "recut_seconds_old": round(t_old, 2), "recut_seconds_new": round(t_new, 2),
    }
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=2, sort_keys=True) + "\n", a.out)
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
