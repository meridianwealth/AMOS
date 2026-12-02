"""CL-349 (and CL-119) — a creation-loop station is graded by the FOOTPRINT
its own output leaves on the judged rows, never by its file existing.

THE GAP, NAMED BEFORE THE BUILD (R3). `monitors._batch_station` graded the
four batch stations (Q24.C1 edge map, Q25.C1 family conventions, Q28.C1 spec
ensemble, Q29.C1 nested regime test) GREEN on two file existences: the
station's module, and `data/batches/batch_001.jsonl`, last written
2026-08-28. Neither input depends on the station being called, so Q28 read
GREEN through the whole time the ensemble station had no caller (CL-51), and
Q29 reads GREEN today on a station with no caller at all (CL-52, register row
L21). A GREEN no input can turn RED is a vacuous pass: the property holds
"by any system that never produces a request" (Gurfinkel & Chechik; Beer et
al.'s 20% of specifications passing vacuously, quoted by Armoni et al. 2003).

WHAT THIS DOES. Each station's footprint is DECLARED in `STATIONS`: the
judged-row key the creation loop writes with the station's output (the spec's
`checklist_fields_by_station` says what a station must write; the loop's code
says under which key), a per-row classifier, a value check where the row
carries what the station's own question asks about, and a writer marker. The
reading is over the judged rows (`bg_failures.jsonl`, `bg_passes.jsonl`) of
the NEWEST RUN only, so an old run's history neither keeps a fixed station
RED nor lets a newly broken one read GREEN:

  RAN       the station's output is on the row
  DECLINED  the station was consulted and recorded its own reason
  BYPASSED  the row records that the station's object was NOT judged
  ABSENT    the key is missing: the code path that writes it did not run

  module absent .................................. RED (unchanged)
  no footprint declared ........................... RED, NOT_WIRED
  no judged row in either store ................... SKIPPED, UNMEASURED
  any row ABSENT or BYPASSED ...................... RED, k of n, with a cause
  a RAN row failing its value check ............... RED, named
  every row DECLINED .............................. AMBER
  otherwise ....................................... GREEN, r of n, run named

The runtime record DECIDES and the code only EXPLAINS (Saltzer, Reed & Clark
1984: the acknowledgement wanted is the end-to-end "I did it"; Leucker &
Schallhart 2009: runtime verification as the partner of static analysis).
The cause of an absence is read from the code the creation daemon is running
(its pid record's `root`): the writer marker absent there is DEPLOY_LAG,
present is SKIPPED, unreadable or a different process is UNLOCATED.

NOT DONE HERE, STATED. A footprint proves a station RAN, not that it ran
CORRECTLY: the correctness clauses that need a planted mutation of the
station itself (Q24 "feed held-out → refused", Q28 "averaging, never
selection") are not answered, and every detail says so. The window is the
newest run, so a loop that has stopped judging is graded on its last run;
whether it stopped is the liveness question's, and the detail names the date.

Research: `research/R-CL349-station-footprint.md`. Gate:
`scripts/mc_cl349_station_footprint.py`, pre-registered before any code
(the gate's docstring names where).

DETERMINISM: pure reads of the stores and one source file; no clock, no
randomness.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

RAN, DECLINED, BYPASSED, ABSENT = "RAN", "DECLINED", "BYPASSED", "ABSENT"
DEPLOY_LAG, SKIPPED_BY_CODE, UNLOCATED = "DEPLOY_LAG", "SKIPPED", "UNLOCATED"

#: The judged-row stores, both written by `scripts/loop_background.py`.
STORES = ("data/loop_state/bg_failures.jsonl", "data/loop_state/bg_passes.jsonl")
#: How many of each store's NEWEST rows are read. The newest run is what is
#: graded, and a run judges tens of cells a day (measured 2026-10-22: at
#: most 62 judged rows on one day since 2026-10-03), so this reaches back
#: far beyond one run. Chosen a priori; a run longer than this reads as the
#: rows that fit, and the detail says how many were read.
TAIL_ROWS = 5000
PID_RECORD = "data/daemon/creation.pid.json"
LOOP_SOURCE = os.path.join("scripts", "loop_background.py")

Classify = Callable[[object], Tuple[str, str]]
Validate = Callable[[object], List[str]]


@dataclass(frozen=True)
class Station:
    qid: str
    name: str
    module: str
    spec_fields: str            #: what the spec says the station writes
    key: Optional[str]          #: the judged-row key; None = NOT WIRED
    classify: Optional[Classify]
    validate: Optional[Validate]
    marker: Optional[str]       #: regex the WRITING code carries
    basis: str                  #: where the key is written, in code
    unanswered: str             #: what this reading cannot answer


# ---- per-station classifiers -------------------------------------------------

def _edge_map(v) -> Tuple[str, str]:
    if not isinstance(v, dict):
        return ABSENT, "not a mapping"
    note = str(v.get("note") or "")
    if note.startswith("refused"):
        return DECLINED, note[:120]
    if note == "no labelled returns":
        return DECLINED, note
    if "weights" in v and "cells" in v:
        return RAN, ""
    return ABSENT, "unrecognised shape"


def _edge_map_values(v) -> List[str]:
    out = []
    cells = v.get("cells") or {}
    for label, w in (v.get("weights") or {}).items():
        if not isinstance(w, (int, float)) or not 0.0 <= float(w) <= 1.0:
            out.append(f"weight {label}={w!r} outside [0, 1]")
        c = cells.get(label)
        if not isinstance(c, dict) or not isinstance(c.get("observations"), int):
            out.append(f"weight {label} cites no cell with a count")
    return out


def _mechanism(v) -> Tuple[str, str]:
    if not isinstance(v, dict):
        return ABSENT, "not a mapping"
    if v.get("version"):
        return RAN, ""
    return DECLINED, str(v.get("note") or "no version and no note")[:120]


def _ensemble(v) -> Tuple[str, str]:
    if not isinstance(v, dict):
        return ABSENT, "not a mapping"
    kind = v.get("kind")
    if kind == "station":
        return RAN, ""
    if kind == "candidate":
        return BYPASSED, "the row judged the cited point, not the station"
    return ABSENT, f"unrecognised kind {kind!r}"


def _ensemble_values(v) -> List[str]:
    out = []
    if not v.get("members"):
        out.append("no members listed")
    if not v.get("bets"):
        out.append("no bets listed")
    return out


def _nested(v) -> Tuple[str, str]:
    """Q29 (F11 / CL-782): RAN stays RAN. REFUSED and NOT_CONSULTED are
    DECLINED, each with its reason; an all-DECLINED run reads AMBER by the
    footprint's rule. RAISED is ABSENT, named, because the station did not
    answer."""
    if not isinstance(v, dict):
        return ABSENT, "not a mapping"
    status = v.get("status")
    reason = str(v.get("reason") or "")[:120]
    if status == "RAN":
        return RAN, ""
    if status in ("REFUSED", "NOT_CONSULTED"):
        return DECLINED, f"{status}: {reason}"
    if status == "RAISED":
        return ABSENT, f"RAISED: {reason}"
    return ABSENT, f"unrecognised status {status!r}"


def _nested_values(v) -> List[str]:
    """The spec's checklist for the station: controls used, w cases run, and
    a result per case on a stated cost basis."""
    out = []
    if not v.get("w_cases_run"):
        out.append("no w case run named")
    if not v.get("controls_used"):
        out.append("no controls named")
    if not str(v.get("cost_basis") or "").strip():
        out.append("no cost basis stated")
    if not isinstance(v.get("result"), dict):
        out.append("no result for the case run")
    return out


STATIONS: Dict[str, Station] = {s.qid: s for s in (
    Station("Q24.C1", "edge map", "adaptive_apex/research/edge_map.py",
            "F20.regime_weight_values (recorded, not acted on), novelty score",
            "regime_weights_in_sample", _edge_map, _edge_map_values,
            r"[\"']regime_weights_in_sample[\"']\s*:",
            "scripts/loop_background.py judge_survivor, from "
            "creation_feedback.regime_weights (edge_map.estimate's only "
            "caller in the loop)",
            "whether the fit is in-sample only (a planted held-out feed)"),
    Station("Q25.C1", "family conventions",
            "adaptive_apex/research/family_mechanism.py",
            "the question's own clause: mechanism flag present and ruled",
            "mechanism", _mechanism, None,
            r"[\"']mechanism[\"']\s*:\s*\(\s*\{",
            "scripts/loop_background.py judge_survivor, the mechanism the "
            "judge read from family_mechanism (F05, CL-143)",
            "plateau recognition and pooling within a bucket version"),
    Station("Q28.C1", "spec ensemble", "adaptive_apex/research/spec_ensemble.py",
            "E10 exit with volatility estimator and window named, variant "
            "set and averaged rule",
            "judged_object", _ensemble, _ensemble_values,
            r"[\"']judged_object[\"']\s*:",
            "scripts/loop_background.py judge_survivor, `_station_record` "
            "(F12, CL-51 / CL-326)",
            "averaging-never-selection on planted worlds"),
    Station("Q29.C1", "nested regime test",
            "adaptive_apex/research/regime_weight_test.py",
            "controls used, w cases run, net-of-cost results per case",
            "regime_weight_station", _nested, _nested_values,
            r"[\"']regime_weight_station[\"']\s*:",
            # ~~"no caller: `run_station` is unwired (CL-52, register row L21)"~~
            # (struck 2026-12-02, F11 / CL-782: wired, the line below)
            "scripts/loop_background.py judge_survivor, after KC4, through "
            "`_regime_weight_station` (F11 / CL-782); gates nothing",
            "whether its p-value ever SHOULD gate, and whether its trial is "
            "counted in effective N (CL-994)"),
)}


# ---- the reading -------------------------------------------------------------

@dataclass(frozen=True)
class Reading:
    qid: str
    outcome: str        #: GREEN / AMBER / RED / SKIPPED
    detail: str
    inputs_note: str
    counts: Dict[str, int]
    run: Optional[str]
    cause: Optional[str]


def _run_of(row: dict) -> Tuple[Optional[str], str]:
    rec = row.get("record") if isinstance(row.get("record"), dict) else {}
    return rec.get("run_id"), str(rec.get("t_end") or rec.get("t_start") or "")


def newest_run(rows: Sequence[dict]) -> Tuple[Optional[str], List[dict]]:
    """The rows of the newest run: the `record.run_id` of the row with the
    greatest `record.t_end`; where no row carries a run, the rows of the
    newest `run_on`. Returns (run label, rows)."""
    if not rows:
        return None, []
    with_run = [(t, rid, r) for r in rows for rid, t in [_run_of(r)] if rid]
    if with_run:
        _t, rid, _r = max(with_run, key=lambda x: (x[0], x[1]))
        return rid, [r for r in rows if _run_of(r)[0] == rid]
    day = max(str(r.get("run_on") or "") for r in rows)
    return f"run_on {day or '?'}", [r for r in rows if str(r.get("run_on") or "") == day]


def _read_text(path: str) -> Optional[str]:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def cause_of_absence(ctx, station: Station, run: Optional[str],
                     read_text: Callable[[str], Optional[str]] = _read_text
                     ) -> Tuple[str, str]:
    """Why the footprint is missing, read from the code the creation daemon
    RUNS. Diagnosis only: the verdict is already RED."""
    pid = ctx.json(PID_RECORD)
    if not isinstance(pid, dict) or not pid.get("root"):
        return UNLOCATED, "the creation daemon's pid record names no code root"
    proc = str(pid.get("pid") or "")
    if run and not run.startswith("run_on") and not run.endswith("-" + proc):
        return UNLOCATED, (f"the rows are run {run}'s and the running process is "
                           f"pid {proc}, so its code is not the code that wrote them")
    src = read_text(os.path.join(str(pid["root"]), LOOP_SOURCE))
    where = f"{pid.get('release') or pid['root']} at {str(pid.get('git_commit') or '?')[:7]}"
    if src is None:
        return UNLOCATED, f"the running code ({where}) could not be read"
    if station.marker and re.search(station.marker, src):
        return SKIPPED_BY_CODE, (f"the running code ({where}) writes this key and "
                                 "these rows lack it")
    return DEPLOY_LAG, (f"the running code ({where}) does not write this key — "
                        "the station is not running in production until a release "
                        "carrying its writer is adopted")


def judged_rows(ctx) -> Tuple[Optional[List[dict]], str]:
    rows: List[dict] = []
    seen = []
    for rel in STORES:
        got = ctx.jsonl(rel, limit=TAIL_ROWS, tail=True)
        if got is None:
            continue
        seen.append(f"{os.path.basename(rel)} {len(got)} rows read")
        rows.extend(r for r in got if isinstance(r, dict))
    if not seen:
        return None, "neither judged-row store exists"
    return rows, "; ".join(seen)


def read_station(ctx, station: Station,
                 read_text: Callable[[str], Optional[str]] = _read_text) -> Reading:
    q = station.qid
    note = f"module={station.module}; key={station.key}"
    if not ctx.exists(station.module):
        return Reading(q, "RED", f"{station.module} ABSENT — the spec names a "
                       "station that is not built", note, {}, None, None)
    if station.key is None:
        pid = ctx.json(PID_RECORD)
        src = (read_text(os.path.join(str(pid["root"]), LOOP_SOURCE))
               if isinstance(pid, dict) and pid.get("root") else None)
        called = (None if src is None else
                  bool(station.marker and re.search(station.marker, src)))
        how = ("the running code does not reference it" if called is False else
               "the running code references it but no footprint is declared "
               "for it here — declare its key in STATIONS" if called else
               "the running code could not be read")
        return Reading(q, "RED", f"{station.name}: NOT WIRED — no judged row "
                       f"carries this station's output ({station.spec_fields}); "
                       f"{station.basis}; {how}", note, {}, None, "NOT_WIRED")
    rows, read_note = judged_rows(ctx)
    if not rows:
        return Reading(q, "SKIPPED", f"UNMEASURED — waiting on: judged rows "
                       f"for {station.name} ({read_note if rows is None else 'stores empty'})",
                       note, {}, None, None)
    run, window = newest_run(rows)
    counts = {RAN: 0, DECLINED: 0, BYPASSED: 0, ABSENT: 0}
    reasons: Dict[str, int] = {}
    bad_values: List[str] = []
    for r in window:
        if station.key not in r:
            state, why = ABSENT, "key missing"
        else:
            state, why = station.classify(r[station.key])
            if state == RAN and station.validate is not None:
                for p in station.validate(r[station.key]):
                    bad_values.append(f"{r.get('strategy_id', '?')}: {p}")
        counts[state] += 1
        if why and state != RAN:
            reasons[why] = reasons.get(why, 0) + 1
    n = len(window)
    newest_day = max(str(r.get("run_on") or "") for r in window) or "?"
    where = f"run {run}, newest judged {newest_day}; {read_note}"
    unanswered = f"not answered here: {station.unanswered}"
    missing = counts[ABSENT] + counts[BYPASSED]
    if missing:
        cause, why = cause_of_absence(ctx, station, run, read_text)
        return Reading(q, "RED", (
            f"{station.name}: footprint `{station.key}` ABSENT on {counts[ABSENT]} "
            f"and BYPASSED on {counts[BYPASSED]} of {n} judged rows ({where}) — "
            f"the station did not run on them. Cause {cause}: {why}"), note,
            counts, run, cause)
    if bad_values:
        return Reading(q, "RED", (
            f"{station.name}: {len(bad_values)} value problem(s) on RAN rows "
            f"({where}): " + "; ".join(bad_values[:4])), note, counts, run, None)
    if counts[RAN] == 0:
        top = ", ".join(f"{k} ({v})" for k, v in sorted(reasons.items())[:3])
        return Reading(q, "AMBER", (
            f"{station.name}: consulted on all {n} judged rows and ran on none "
            f"({where}); its own reasons: {top}"), note, counts, run, None)
    return Reading(q, "GREEN", (
        f"{station.name}: footprint `{station.key}` RAN on {counts[RAN]} and "
        f"DECLINED on {counts[DECLINED]} of {n} judged rows ({where}); "
        f"{unanswered}"), note, counts, run, None)


def read_all(ctx, read_text: Callable[[str], Optional[str]] = _read_text
             ) -> Dict[str, Reading]:
    return {q: read_station(ctx, s, read_text) for q, s in STATIONS.items()}
