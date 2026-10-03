"""I13 HC-GROUNDED-PASS — the nightly grounds the estate's REAL citations.

THE GAP, NAMED BEFORE THE BUILD (R3). The nightly's GROUNDED step resolved
ONE citation, written into the runner by hand on 2026-09-04 —
`Citation("BTC-USD", "bucket", "approved")` against the screen store — and
every night read "all citations ground", a statement about one constant.
The resolvers that answer from the real stores (`record_resolvers.py`)
and the deterministic pass (`check_citations`) were built and never shown
a claim an emitter actually made.

WHAT THE ESTATE'S OUTPUTS ACTUALLY CLAIM, each grounded nightly:

  creation.passes -> screen    every final pass carries `screening_note`
      beginning PASS: a claim that the instrument's screen verdict exists
      and its bucket is approved (a pass on an unscreened or rejected
      instrument is the compliance hallucination, the worst kind — the
      resolver's own words).
  creation.passes -> kc4       every pass with `kc4_pass` claims a RESOLVED
      trial exists in the kc4 pool under its strategy id (a deflated score
      citing an unregistered trial is the uncounted-trial defect).
  tester.registry -> screen    every registry row of SPAWN origin is a
      strategy admitted to paper on its instrument: the same screen claim.
      A hand-registered row (the ISUS benchmark, ruled in the ledger —
      addenda 136-137 — not in the screen store) is set aside BY NAME and
      printed, never cited against a store that does not own its ruling.

A RED halts the emitter on the halt board and files the hallucination
finding, as run_grounded_check always did; nothing reads the halt board
yet (I27's row), and the record says so.

New rule: none. The citation grammar is grounded.py's.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Tuple

from .checkers.grounded import Citation, HaltBoard, run_grounded_check
from .ledger import CheckReceipt
from .record_resolvers import kc4_pool_resolver, screen_verdict_resolver

PASSES = "data/loop_state/bg_passes.jsonl"
REGISTRY = "data/tester/registry.jsonl"
SCREEN = "data/prospecting/screen_buckets.json"
KC4 = "data/trials/kc4_pool.jsonl"


@dataclass(frozen=True)
class Emitter:
    name: str
    component_no: int
    component_label: str
    loop: str
    citations: Tuple[Citation, ...]
    resolve: Callable
    set_aside: Tuple[str, ...] = ()
    absent: Optional[str] = None     #: the store that was missing, if any


def _rows(path: str) -> Optional[List[dict]]:
    if not os.path.exists(path):
        return None
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return out


def live_emitters(root: str = ".") -> List[Emitter]:
    passes = _rows(os.path.join(root, PASSES))
    registry = _rows(os.path.join(root, REGISTRY))
    screen = screen_verdict_resolver(os.path.join(root, SCREEN))
    kc4 = kc4_pool_resolver(os.path.join(root, KC4))
    out: List[Emitter] = []
    if passes is None:
        out.append(Emitter("creation.passes", 26, "Spawn (single-first)", "CREATION LOOP",
                           (), screen, absent=PASSES))
    else:
        final = [p for p in passes if p.get("final_pass")]
        screened = tuple(
            Citation(str(p["instrument"]), "bucket", "approved", output_ts=1)
            for p in final if p.get("instrument")
            and str(p.get("screening_note", "")).upper().find("PASS") >= 0)
        out.append(Emitter("creation.passes", 26, "Spawn (single-first)", "CREATION LOOP",
                           screened, screen))
        kc = tuple(Citation(str(p["strategy_id"]), "event", "RESOLVED", output_ts=1)
                   for p in final if p.get("kc4_pass") and p.get("strategy_id"))
        out.append(Emitter("creation.passes.kc4", 23, "Trial registry", "CREATION LOOP",
                           kc, kc4))
    if registry is None:
        out.append(Emitter("tester.registry", 41, "Promotion judge", "TESTING LOOP",
                           (), screen, absent=REGISTRY))
    else:
        spawn_ids = {str(p.get("strategy_id")) for p in (passes or [])}
        cited, aside = [], []
        for r in registry:
            sid = str(r.get("strategy_id"))
            if sid in spawn_ids and r.get("instrument"):
                cited.append(Citation(str(r["instrument"]), "bucket", "approved", output_ts=1))
            else:
                aside.append(f"{sid} ({r.get('instrument')})")
        out.append(Emitter("tester.registry", 41, "Promotion judge", "TESTING LOOP",
                           tuple(cited), screen, set_aside=tuple(sorted(aside))))
    return out


def grounded_receipts(run_on: str, board: HaltBoard, root: str = ".",
                      ) -> Tuple[List[CheckReceipt], list]:
    receipts: List[CheckReceipt] = []
    findings: list = []
    for e in live_emitters(root):
        if e.absent is not None or not e.citations:
            why = (f"{e.absent} absent" if e.absent else "the emitter made no claim tonight")
            receipts.append(CheckReceipt(
                run_on=run_on, checker="GROUNDED", component_no=e.component_no,
                component_label=e.component_label, question_id="Q50.G1",
                outcome="SKIPPED", seed=None,
                inputs_note=f"emitter={e.name} citations=0",
                detail=f"UNMEASURED — {why}"))
            continue
        r, f = run_grounded_check(run_on, e.name, e.component_no, e.component_label,
                                  e.loop, list(e.citations), e.resolve, board)
        note = r.inputs_note
        if e.set_aside:
            note += (f"; set aside (ruled outside this store, not cited): "
                     f"{', '.join(e.set_aside)}")
        receipts.append(CheckReceipt(
            run_on=r.run_on, checker=r.checker, component_no=r.component_no,
            component_label=r.component_label, question_id=r.question_id,
            outcome=r.outcome, seed=None, inputs_note=note,
            detail=(r.detail if r.outcome != "GREEN"
                    else f"all {len(e.citations)} citations ground ({e.name})"),
            finding_id=r.finding_id))
        if f is not None:
            findings.append(f)
    return receipts, findings
