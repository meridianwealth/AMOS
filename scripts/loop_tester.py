"""LOOP — the standing tester cycle: intake new passes, T0 parity, T1
paper, telemetry, forever. Operator directive 2026-09-02: "it should be
always running to see how the pass strategies are performing in paper and
if any have gone live or not — that's why we call it a loop."

**THE GAP, NAMED BEFORE THE BUILD (R3).** Every station existed — the
verified intake door (correction 4), the daily T0 parity runner, the
idempotent T1 paper stepper — and nothing FIRED them: the tester ran when
a hand invoked it (once, 2026-08-30), while the creation daemon appended
passes nobody admitted. What the system did in its absence: four passes
sat unadmitted in bg_passes.jsonl and T1 had not stepped since 09-01.

WHAT ONE CYCLE DOES
====================
1. **Intake sweep** — every bg_passes row not yet in the tester registry
   goes through `intake.verify` (feed vs scorecard authority, spec hash
   frozen; a mismatch HALTS that strategy and files the lesson — visible
   backlog, never a silent skip) then `intake.admit` (idempotent by id).
   Near-duplicates (same family+instrument already admitted) are ADMITTED
   but SURFACED in the progress log — slot allocation is T-R15..T-R18's
   ruled ground, not this runner's to pre-empt.
2. **T0 parity** then **T1 paper** for the data day, via the existing
   runners unchanged (their own docstrings rule the order and promise
   idempotence; re-runs on a bar already recorded are harmless).
3. A progress row to data/tester/loop_progress.jsonl.

Continuous mode sleeps and re-runs; T0/T1 fire once per data day (their
idempotence makes the extra invocations harmless), the intake sweep runs
every cycle so a fresh pass waits at most one interval. The wall clock is
read HERE, in the runner's scheduling — never inside any station's
decision path — matching loop_background's own pattern.

Usage:
    python scripts/loop_tester.py --run-on 2026-09-02 [--continuous]
                                  [--interval-seconds 3600]
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import pathlib
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing.intake import (  # noqa: E402
    IntakeHalted,
    admit,
    verify,
)

PASSES = REPO / "data" / "loop_state" / "bg_passes.jsonl"
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
BOOK = REPO / "Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx"
REGISTRY = REPO / "data" / "tester" / "registry.jsonl"
LESSONS = REPO / "data" / "forward" / "lessons.jsonl"
PROGRESS = REPO / "data" / "tester" / "loop_progress.jsonl"


def _progress(row: dict) -> None:
    PROGRESS.parent.mkdir(parents=True, exist_ok=True)
    with PROGRESS.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _registry_ids() -> set:
    if not REGISTRY.exists():
        return set()
    return {json.loads(l)["strategy_id"]
            for l in REGISTRY.read_text(encoding="utf-8").splitlines()
            if l.strip()}


def _registry_keys() -> set:
    if not REGISTRY.exists():
        return set()
    return {(json.loads(l).get("family"), json.loads(l).get("instrument"))
            for l in REGISTRY.read_text(encoding="utf-8").splitlines()
            if l.strip()}


def intake_sweep(on: str) -> dict:
    admitted, halted, duplicates = [], [], []
    known = _registry_ids()
    keys = _registry_keys()
    if PASSES.exists():
        for line in PASSES.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            sid = row.get("strategy_id")
            if not sid or sid in known:
                continue
            try:
                strategy = verify(row, pool_path=POOL, book_path=BOOK,
                                  verified_on=on, lessons_path=LESSONS)
            except IntakeHalted as exc:
                halted.append(f"{sid}: {exc}")
                continue
            key = (strategy.family, strategy.instrument)
            if key in keys:
                duplicates.append(
                    f"{sid} duplicates admitted {key} — admitted anyway; "
                    "slot allocation is T-R15..T-R18's call, surfaced here")
            if admit(REGISTRY, strategy):
                admitted.append(sid)
                known.add(sid)
                keys.add(key)
    return {"admitted": admitted, "halted": halted,
            "duplicates_surfaced": duplicates}


def run_stations(fetched_on: str) -> dict:
    out = {}
    for script, flag in (("t0_parity_run.py", "--fetched-on"),
                         ("t1_paper_run.py", "--fetched-on"),
                         ("t2_live_run.py", "--as-of")):
        proc = subprocess.run(
            [sys.executable, str(REPO / "scripts" / script),
             flag, fetched_on],
            capture_output=True, text=True, cwd=str(REPO))
        out[script] = {"rc": proc.returncode,
                       "tail": (proc.stdout or proc.stderr)[-400:]}
    return out


def one_cycle(on: str) -> dict:
    sweep = intake_sweep(on)
    stations = run_stations(on)
    row = {"cycle_on": on, "intake": sweep,
           "t0_rc": stations["t0_parity_run.py"]["rc"],
           "t1_rc": stations["t1_paper_run.py"]["rc"],
           "t2_rc": stations["t2_live_run.py"]["rc"],
           "station_tails": stations}
    _progress(row)
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True,
                    help="ISO data date for the first cycle")
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int, default=3600)
    args = ap.parse_args()

    on = args.run_on
    while True:
        row = one_cycle(on)
        print(json.dumps({k: row[k] for k in
                          ("cycle_on", "intake", "t0_rc", "t1_rc")},
                         ensure_ascii=False))
        if not args.continuous:
            return 0
        time.sleep(args.interval_seconds)
        # Scheduling clock, runner-side only (loop_background's pattern):
        # advance the data date when the calendar does.
        on = _dt.date.today().isoformat()


if __name__ == "__main__":
    raise SystemExit(main())
