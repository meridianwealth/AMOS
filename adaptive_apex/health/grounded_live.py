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

CL-556 (F20, 2026-11-11): A STORE THAT CANNOT BE READ IN FULL. Every row
store here is read through `record_resolvers.read_rows`, which names each
line that is not a row and never raises on one. Two consequences, and no
new number:
  * a citation that fails while the store it RESOLVES against has unreadable
    rows cannot be told from one whose record sits on the unreadable line, so
    it reads AMBER, naming both, with no halt and no hallucination finding --
    an accusation needs the record to be readable;
  * an emitter whose OWN store has unreadable rows made claims nobody can
    read, so a clean pass over the rest reads AMBER, naming the lines;
    a RED among its readable claims stays RED.
THE SCREEN'S NAMESPACE (found while building CL-556, logged FIXED through
the fault door): the screen store keys a crypto pair in its plain form
(`BTC-USD`) while a hold-premium registry row carries the vendor's
(`BTC-USD.CC`), so a TRUE claim read "cited record does not exist" and the
emitter was halted every night from 2026-10-30. `ScreenLookup` tries the
cited spelling first and then, only for a suffix in
`crypto_screening.SECTION8_VENDOR_SUFFIXES` (G34 CP-SYMBOL-NS, the ONE
declared crypto vendor suffix), the spelling without it. It strips nothing
else, so an equity spelling, an unknown asset or a rejected verdict reads
exactly as before, and every alias it used is printed on the receipt.
`grounded_step` is what the nightly calls: anything the step still raises (a
torn screen document, an unreadable file) becomes one ERROR receipt saying
so, the estate's "said, never silent" guard, and the nightly runs on.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Tuple

from .checkers.grounded import (Citation, HaltBoard, check_citations,
                                run_grounded_check)
from ..compliance.crypto_screening import SECTION8_VENDOR_SUFFIXES
from .checkers.grounded import RecordView
from .ledger import CheckReceipt
from .record_resolvers import (RowRead, kc4_pool_resolver, read_rows,
                               screen_verdict_resolver)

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
    #: CL-556: the emitter's OWN store's unreadable rows, described ('' if none)
    source_unreadable: str = ""


class ScreenLookup:
    """The screen resolver, read through the ruled crypto vendor suffix."""

    def __init__(self, inner):
        self._inner = inner
        self.aliases: dict = {}

    def describe(self) -> str:
        return getattr(self._inner, "describe", lambda: "")()

    def __call__(self, record_id: str) -> RecordView:
        rec = self._inner(record_id)
        if rec.exists:
            return rec
        for suf in SECTION8_VENDOR_SUFFIXES:
            if record_id.endswith(suf) and len(record_id) > len(suf):
                plain = record_id[: -len(suf)]
                alt = self._inner(plain)
                if alt.exists:
                    self.aliases[record_id] = plain
                    return alt
        return rec

    def note(self) -> str:
        if not self.aliases:
            return ""
        pairs = ", ".join(f"{a}->{b}" for a, b in sorted(self.aliases.items()))
        return f"read through the ruled vendor suffix (G34): {pairs}"


def _rows(path: str) -> Optional[List[dict]]:
    """The store's rows, or None when it is absent. Kept for its callers; the
    unreadable lines it used to drop in silence are on ``read_rows``."""
    got = read_rows(path)
    return list(got.rows) if got.exists else None


def _read(root: str, rel: str) -> RowRead:
    return read_rows(os.path.join(root, rel))


def live_emitters(root: str = ".") -> List[Emitter]:
    p_read, r_read = _read(root, PASSES), _read(root, REGISTRY)
    passes = list(p_read.rows) if p_read.exists else None
    registry = list(r_read.rows) if r_read.exists else None
    screen = screen_verdict_resolver(os.path.join(root, SCREEN))
    kc4 = kc4_pool_resolver(os.path.join(root, KC4))
    out: List[Emitter] = []
    if passes is None:
        out.append(Emitter("creation.passes", 26, "Spawn (single-first)", "CREATION LOOP",
                           (), ScreenLookup(screen), absent=PASSES))
    else:
        final = [p for p in passes if p.get("final_pass")]
        screened = tuple(
            Citation(str(p["instrument"]), "bucket", "approved", output_ts=1)
            for p in final if p.get("instrument")
            and str(p.get("screening_note", "")).upper().find("PASS") >= 0)
        out.append(Emitter("creation.passes", 26, "Spawn (single-first)", "CREATION LOOP",
                           screened, ScreenLookup(screen), source_unreadable=p_read.describe()))
        kc = tuple(Citation(str(p["strategy_id"]), "event", "RESOLVED", output_ts=1)
                   for p in final if p.get("kc4_pass") and p.get("strategy_id"))
        out.append(Emitter("creation.passes.kc4", 23, "Trial registry", "CREATION LOOP",
                           kc, kc4, source_unreadable=p_read.describe()))
    if registry is None:
        out.append(Emitter("tester.registry", 41, "Promotion judge", "TESTING LOOP",
                           (), ScreenLookup(screen), absent=REGISTRY))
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
                           tuple(cited), ScreenLookup(screen), set_aside=tuple(sorted(aside)),
                           source_unreadable=r_read.describe()))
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
        store_damage = getattr(e.resolve, "describe", lambda: "")()
        verdict = None
        if store_damage:
            # CL-556: decide BEFORE the halting path whether a failure can be
            # an accusation at all. check_citations is pure.
            verdict = check_citations(e.name, list(e.citations), e.resolve)
        if verdict is not None and verdict.outcome == "RED":
            n = len(verdict.failures)
            receipts.append(CheckReceipt(
                run_on=run_on, checker="GROUNDED", component_no=e.component_no,
                component_label=e.component_label, question_id="Q50.G1",
                outcome="AMBER", seed=None,
                inputs_note=(f"emitter={e.name} citations={len(e.citations)}; "
                             f"resolver store {store_damage}"),
                detail=(f"UNRESOLVED, NOT ACCUSED -- {n} citation(s) fail "
                        f"({'; '.join(verdict.failures[:3])}) and {store_damage}: "
                        "a missing record cannot be told from an unreadable one, "
                        "so nothing is halted and no hallucination is filed")))
            continue
        r, f = run_grounded_check(run_on, e.name, e.component_no, e.component_label,
                                  e.loop, list(e.citations), e.resolve, board)
        note = r.inputs_note
        if store_damage:
            note += f"; resolver store {store_damage}"
        outcome, detail = r.outcome, (r.detail if r.outcome != "GREEN"
                                      else f"all {len(e.citations)} citations ground ({e.name})")
        alias = getattr(e.resolve, "note", lambda: "")()
        if alias:
            note += f"; {alias}"
        if e.source_unreadable:
            note += f"; emitter store {e.source_unreadable}"
            if outcome == "GREEN":
                outcome = "AMBER"
                detail = (f"every readable claim grounds ({len(e.citations)}), but "
                          f"{e.source_unreadable}: the claims on those lines were "
                          "never read, so they are not grounded")
        if e.set_aside:
            note += (f"; set aside (ruled outside this store, not cited): "
                     f"{', '.join(e.set_aside)}")
        receipts.append(CheckReceipt(
            run_on=r.run_on, checker=r.checker, component_no=r.component_no,
            component_label=r.component_label, question_id=r.question_id,
            outcome=outcome, seed=None, inputs_note=note,
            detail=detail, finding_id=r.finding_id))
        if f is not None:
            findings.append(f)
    return receipts, findings


def grounded_step(run_on: str, board: HaltBoard, root: str = ".",
                  ) -> Tuple[List[CheckReceipt], list]:
    """The nightly's GROUNDED step, which cannot end the nightly (CL-556).

    Whatever `grounded_receipts` still raises becomes ONE ERROR receipt on
    Q50.G1 naming the exception, and the run goes on to the next step. ERROR
    bands with RED (`ledger._OUTCOME_BAND`), so a night that could not ground
    never reads as one that did."""
    try:
        return grounded_receipts(run_on, board, root)
    except Exception as exc:                          # said, never silent
        return [CheckReceipt(
            run_on=run_on, checker="GROUNDED", component_no=50,
            component_label="Harness itself", question_id="Q50.G1",
            outcome="ERROR", seed=None,
            inputs_note=f"stores={PASSES}, {REGISTRY}, {SCREEN}, {KC4}",
            detail=(f"could not run: {type(exc).__name__}: {exc} -- no citation "
                    "was grounded tonight"))], []
