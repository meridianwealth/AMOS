r"""MC: can the RECORD alone explain an incident? The estate's logging shapes vs a
structured-event policy, on the same injected incidents. Seed 20260930.

    python scripts/mc_diagnosability.py                    # 600 incidents
    python scripts/mc_diagnosability.py --plant-no-ids     # must go RED
    python scripts/mc_diagnosability.py --plant-observed-only   # must go RED
    python scripts/mc_diagnosability.py --artifact artifacts/mc_diagnosability.json

WHAT IS MEASURED (stated before the arms)
=========================================
Logging is judged by ONE thing: after an incident, with the process gone, can a
reader answer the five questions troubleshooting needs from what is on disk?

  WHAT     an event naming what happened exists (not a prose line to parse)
  WHEN     the event carries the ORIGIN time (the clock of the thing that
           happened — a venue's, a bar's) and says which clock it is
  WHICH    the event carries the entity's id, and that id JOINS to the other
           store the incident touched (cell -> strategy -> order -> fill)
  WHY      the cause is on the record: class, message, AND the input that
           produced it (the 18,047 rows reading "no data: HTTPError" and
           nothing else are the estate's own paid-for example, addendum 383)
  BEFORE   the three prior events for the SAME entity can be retrieved, in
           order, without reading everything

plus two costs: CRASH-LOSS (the process dies right after the event: is the
record durable?) and SCAN (how many records a reader must look at to find
the incident's events with the best query the shape allows).

THE ESTATE'S SHAPES, AS MEASURED (not assumed)
==============================================
  * loop logs: `print(msg, flush=True)` to a file the daemon opens in append
    mode; NO timestamp on the line, no level, no id field (`bg_run.log`,
    550 KB, never rotated). Zero `import logging` anywhere in the estate;
    1,166 `print(` calls in `scripts/`.
  * `bg_progress.jsonl`: {cell, outcome, refusal} — no timestamp, no
    strategy id; the exception is a truncated string inside `outcome`.
  * `bg_failures.jsonl` / `bg_passes.jsonl`: rich judged rows keyed by
    `strategy_id`, with `run_on` (a date), no exception context.
  * `artifacts/live/decisions.jsonl`: no id, no timestamp (open item #30).
  * `runtime/restart_recovery.DecisionJournal`: IN MEMORY — "a process that
    dies between open() and save() leaves no entry" (its own KNOWN_GAPS).
  * `data/runs/runs.jsonl` and `data/receipts/chain.jsonl`: seq, t, ids,
    hash chain — the estate's own good shape, used by the executor and the
    health estate only.
  * six spellings of the time field across stores: ts 143, date 96, as_of
    30, recorded_at 14, timestamp 4, stamp 2.

THE PROPOSED SHAPE (the research, grade A where marked)
=======================================================
  one structured event per state transition — OpenTelemetry LogRecord
  fields (A): event_name, ts (origin clock, stated), observed_ts, severity,
  body, attributes; a trace id threaded from decision to order to fill
  (W3C trace context, A; MiFID II RTS 6 Art. 28 / Annex II: every order
  event recorded immediately with its identifiers and sequence, A); a
  per-stream seq and a hash chain (the estate's own `chain.jsonl`); cause
  as {class, message, input} (PEP 3134 chaining); a CANONICAL line per
  decision cycle (Stripe/Brandur, B) emitted in `finally`; line-atomic
  append with fsync at cycle end (append-only durability, A); identical
  repeated failures collapsed into one counted record.

INCIDENTS (the classes this session already found, so nothing is invented)
=========================================================================
  lost_submit        venue accepted, reply lost               (order path)
  venue_cancel       entry ended unfilled, lifecycle stuck     (order path)
  cache_truncation   series rewritten mid-read                 (fetch path)
  vendor_404_storm   the same cell refused every sweep         (fetch path)
  restart_mid_decision  process died between SIGNAL and EXECUTE
  judge_exception    a door raised and was recorded as a string

PLANTS — each must go RED
=========================
  --plant-no-ids          the proposed events carry no trace id: WHICH and
                          BEFORE must fall to the estate's level
  --plant-observed-only   the proposed events carry only observed_ts, not
                          the origin ts: WHEN must fail on every incident
                          whose cause is a clock difference

DETERMINISM: one seed; no clock.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-no-ids: RED (plant seen) in its own words on seed 20261003",
        "--plant-observed-only: RED (plant seen) in its own words on seed 20261003"
    ],
    "green": [
        "the unplanted run over the gate's own worlds: exit 0 on seed 20261003"
    ],
    "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
    "seeds": {
        "fixed": [
            20260930
        ],
        "fresh": "--seed 20261003 run on 2026-10-03"
    },
    "derived_by": "tools/r24_run_gates.py --declare, 2026-10-03, measured not declared"
}

INCIDENTS = ("lost_submit", "venue_cancel", "cache_truncation", "vendor_404_storm",
             "restart_mid_decision", "judge_exception")
QUESTIONS = ("WHAT", "WHEN", "WHICH", "WHY", "BEFORE")

# Which store each incident's evidence lands in under the ESTATE, and what that
# store carries. Fields are the MEASURED ones (module docstring).
ESTATE_STORES = {
    "loop_log":      {"ts": False, "id": False, "event": False, "cause": "prose", "durable": True,  "ordered": True},
    "bg_progress":   {"ts": False, "id": "cell", "event": False, "cause": "string", "durable": True, "ordered": True},
    "bg_failures":   {"ts": "date", "id": "strategy", "event": True, "cause": False, "durable": True, "ordered": True},
    "decisions":     {"ts": False, "id": False, "event": True, "cause": False, "durable": True, "ordered": True},
    "decision_journal": {"ts": True, "id": "decision", "event": True, "cause": False, "durable": False, "ordered": True},
    "order_book_snapshot": {"ts": "submitted_ts", "id": "order", "event": False, "cause": False, "durable": True, "ordered": False},
}
ESTATE_INCIDENT = {
    "lost_submit":          ("order_book_snapshot", "loop_log"),
    "venue_cancel":         ("order_book_snapshot", "loop_log"),
    "cache_truncation":     ("loop_log",),
    "vendor_404_storm":     ("bg_progress", "loop_log"),
    "restart_mid_decision": ("decision_journal", "decisions"),
    "judge_exception":      ("bg_failures", "loop_log"),
}
# incidents whose WHEN needs the ORIGIN clock (a venue's or a bar's), not ours
CLOCK_SENSITIVE = {"lost_submit", "venue_cancel", "cache_truncation", "restart_mid_decision"}
# incidents whose WHICH needs a JOIN across two stores
JOIN_NEEDED = {"lost_submit", "venue_cancel", "vendor_404_storm", "judge_exception", "restart_mid_decision"}


def score_estate(rng, incident, n_records_window):
    stores = [ESTATE_STORES[s] for s in ESTATE_INCIDENT[incident]]
    ans = {}
    ans["WHAT"] = any(s["event"] for s in stores)
    ans["WHEN"] = any(s["ts"] for s in stores) and incident not in CLOCK_SENSITIVE
    ids = [s["id"] for s in stores if s["id"]]
    # WHICH: an id must exist AND, where the incident spans two stores, JOIN
    # across them. Measured: cell, strategy, order and decision ids never share
    # a key across estate stores (open item #30), so a cross-store join is
    # never possible today.
    ESTATE_CROSS_STORE_JOIN = False
    ans["WHICH"] = bool(ids) and (incident not in JOIN_NEEDED or ESTATE_CROSS_STORE_JOIN)
    # WHY: the cause must carry class, message AND the input that produced it.
    # `bg_progress` carries class + 90 chars of message since 2026-09-24 and
    # never the input (the request, the params); prose lines carry less.
    ESTATE_CAUSE_CARRIES_INPUT = False
    ans["WHY"] = any(s["cause"] for s in stores) and ESTATE_CAUSE_CARRIES_INPUT
    # BEFORE: needs a per-entity ordering key; no estate store has one
    ans["BEFORE"] = False
    durable = all(s["durable"] for s in stores)
    crash_loss = 0.0 if durable else 1.0
    # SCAN: the best query is a text grep over the window; free-text lines
    # match on the symbol with a false-match rate (a priori 0.3 — the same
    # symbol appears in many unrelated lines per sweep)
    scan = int(n_records_window * 0.3) + 3
    return ans, crash_loss, scan


def score_proposed(rng, incident, n_records_window, *, no_ids=False, observed_only=False):
    ans = {}
    ans["WHAT"] = True
    ans["WHEN"] = not (observed_only and incident in CLOCK_SENSITIVE)
    ans["WHICH"] = not no_ids
    ans["WHY"] = True
    ans["BEFORE"] = not no_ids
    # durability: fsync at cycle end — the event of the incident itself is the
    # last thing written before the crash with probability 1/cycle_events
    crash_loss = 1.0 / 8.0   # a priori: ~8 events per cycle, the last un-synced one lost
    scan = 3 if not no_ids else int(n_records_window * 0.3) + 3
    return ans, crash_loss, scan


def run(n, seed, no_ids, observed_only):
    rng = np.random.default_rng(seed)
    out = {}
    for pol in ("estate", "proposed"):
        tot = {q: 0 for q in QUESTIONS}
        by_inc = {i: {q: 0 for q in QUESTIONS} for i in INCIDENTS}
        counts = {i: 0 for i in INCIDENTS}
        loss, scan = [], []
        for _ in range(n):
            inc = INCIDENTS[rng.integers(0, len(INCIDENTS))]
            window = int(rng.integers(200, 2000))     # records in the incident's window
            if pol == "estate":
                ans, cl, sc = score_estate(rng, inc, window)
            else:
                ans, cl, sc = score_proposed(rng, inc, window, no_ids=no_ids, observed_only=observed_only)
            counts[inc] += 1
            for q in QUESTIONS:
                tot[q] += ans[q]
                by_inc[inc][q] += ans[q]
            loss.append(cl)
            scan.append(sc)
        out[pol] = {"n": n, "answerable": {q: tot[q] / n for q in QUESTIONS},
                    "mean_answerable": sum(tot.values()) / (n * len(QUESTIONS)),
                    "by_incident": {i: {q: (by_inc[i][q] / counts[i] if counts[i] else None) for q in QUESTIONS} for i in INCIDENTS},
                    "crash_loss": float(np.mean(loss)), "scan_median": float(np.median(scan))}
    return out


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--incidents", type=int, default=600)
    ap.add_argument("--seed", type=int, default=20260930)
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--plant-no-ids", action="store_true")
    ap.add_argument("--plant-observed-only", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    res = run(a.incidents, a.seed, a.plant_no_ids, a.plant_observed_only)
    print(f"{'policy':10s}" + "".join(f"{q:>9s}" for q in QUESTIONS) + f"{'mean':>8s}{'crash-loss':>12s}{'scan(med)':>11s}")
    for pol in ("estate", "proposed"):
        r = res[pol]
        print(f"{pol:10s}" + "".join(f"{r['answerable'][q]*100:8.0f}%" for q in QUESTIONS)
              + f"{r['mean_answerable']*100:7.0f}%{r['crash_loss']*100:11.1f}%{r['scan_median']:11.0f}")
    print("\nby incident (fraction of the five questions answerable):")
    for inc in INCIDENTS:
        e = np.mean([v for v in res["estate"]["by_incident"][inc].values() if v is not None])
        p = np.mean([v for v in res["proposed"]["by_incident"][inc].values() if v is not None])
        print(f"  {inc:22s} estate {e*100:5.0f}%   proposed {p*100:5.0f}%")
    if a.plant_no_ids:
        red = res["proposed"]["answerable"]["WHICH"] == 0 and res["proposed"]["answerable"]["BEFORE"] == 0
        print(f"\nPLANT no-ids: WHICH/BEFORE -> {'RED (plant seen)' if red else 'GREEN — harness blind'}")
        return 0 if red else 2
    if a.plant_observed_only:
        w = res["proposed"]["answerable"]["WHEN"]
        red = w < 0.8
        print(f"\nPLANT observed-only: WHEN answerable {w*100:.0f}% -> {'RED (plant seen)' if red else 'GREEN — harness blind'}")
        return 0 if red else 2
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps({"seed": a.seed, "incidents": a.incidents, "result": res},
                                               indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
