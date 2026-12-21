"""Real stage probers for the known-opportunity replay (H37) — each stage
answered from the loop's OWN records, read-only, or honestly UNMEASURED.

Wired 2026-09-09 on operator instruction ("wire and build"), against
SAMPLED schemas (the schema_assumed_not_sampled escalation exists because
analyzers used to meet real stores for the first time in production):
* universe_u-*.json: nodes[].instrument/status/catalogue{bar_sizes,
  research_symbol} — sampled 2026-09-09;
* targeting_table.json: rows[].instrument/index_value/screen_status;
* kc4_pool.jsonl: REGISTERED/RESOLVED events with instrument_bar_size
  ("AKE-USD.CC 8h"), family, regime_label, strategy_id, result_summary;
* data/backtests/<strategy_id>/post_test.jsonl;
* data/tester/registry.jsonl: instrument, strategy_id, scorecard_status.

WHAT EACH STAGE MEANS HERE, DECLARED (R1 — so a verdict can be checked):
* universe      — instrument listed in the newest universe snapshot;
* data          — the snapshot's catalogue names a research symbol and
                  bar sizes for it (the data route exists);
* detection     — the instrument appears in the CURRENT targeting table
                  (historical tables are not retained; the basis says so);
* regime        — trials for the instrument carry a regime label;
* family        — trials for the instrument name a family;
* creation /    — REGISTERED trials exist for the instrument (creation
  registration    and registration are one record in this estate: a
                  spawn IS a registry row);
* backtest      — a joined trial has a result_summary or its strategy
                  has a post_test.jsonl (the test RAN; a ran-and-failed
                  candidate dies at QUALIFICATION, where a held gate is
                  G0 by ruling, never a gap);
* qualification — a tester-registry row for the instrument with
                  scorecard_status passed;
* paper         — the qualified strategy appears in the tester's own
                  state (registry row; t1_state carries it).

WHERE RECORDS CANNOT SEPARATE STAGES, THE PROBER SAYS SO: with zero
trials for an instrument, regime/family/creation losses are not
separable — the trace goes UNMEASURED from ``regime`` with that exact
sentence as the waiting input, rather than blaming a stage the records
cannot convict (the first-lost rule cuts both ways).

A NEVER-FILLED SLOT CONVICTS NOTHING (F54 / CL-157, 2026-10-08). The same
rule, one level down: a stage judged from a FIELD may fail only if that
field is a measurement somewhere in the store. ``regime_label`` was carried
on all 167,455 trial events and filled on none (fault CL-55, cluster F06),
so the regime stage could not pass for any instrument — every opportunity
that cleared detection was "first lost at regime", 4-6 a night, each filed
as a G7 work order whose own next test could never pass, and register G03
split the bottleneck on it.

The rule is PER ROW, not per field: a stage judged from a slot PASSES on a
value and is UNMEASURED where every one of the instrument's rows is blank —
never a fail. A field-level rule ("convict once anyone fills it") was the
first design and was dropped: it is the missing-indicator method one step
removed (Greenland & Finkle 1995, grade A — biased even when data are
missing completely at random), and it would re-convict every blank row the
night one row was written. The quantity says WHICH blank it is — blank
estate-wide (no writer; the fault named) or blank on this instrument while
filled elsewhere (the writer skipped it) — and what the downstream records
DO show. This module never fills a slot (that is CL-55's writer).

LIMIT, STATED: a slot can now establish a pass and never a loss. A real
regime-station refusal needs its own record saying so; until one exists
the replay cannot convict the regime or family stage, and says so on every
such trace rather than guessing. research/R-F54-opportunity-stage-moved.md.
"""

from __future__ import annotations

import glob
import json
import os
from typing import Dict, List, Optional, Set

from .opportunity_replay import Opportunity, StageState
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: The trial-event slots a stage verdict is read from alone (regime, family).
#: ``result_summary`` is not here: the backtest stage has a second record,
#: the strategy's post_test, so a blank slot alone never convicts it.
JUDGED_SLOTS = ("regime_label", "family")

#: The fault that owns each slot's writer, named in the UNMEASURED quantity.
SLOT_OWNER = {"regime_label": "CL-55", "family": "no fault logged"}


class EstateStageProber:
    """Loads every store once; answers per (opportunity, stage). All
    reads; no store is ever written."""

    def __init__(self, root: str = ".") -> None:
        self.root = root
        self.universe: Dict[str, dict] = {}
        self.universe_name = "no universe snapshot found"
        uni_files = sorted(glob.glob(os.path.join(
            root, "data/prospecting/universe_u-*.json")))
        if uni_files:
            self.universe_name = os.path.basename(uni_files[-1])
            with open(uni_files[-1], encoding="utf-8") as fh:
                for n in json.load(fh).get("nodes", []):
                    if n.get("status") == "listed":
                        self.universe[n["instrument"]] = n

        self.targeted: Dict[str, dict] = {}
        tpath = os.path.join(root, "data/prospecting/targeting_table.json")
        if os.path.exists(tpath):
            with open(tpath, encoding="utf-8") as fh:
                tt = json.load(fh)
            for row in (tt if isinstance(tt, list) else tt.get("rows", [])):
                if row.get("instrument"):
                    self.targeted[row["instrument"]] = row

        # kc4 trials indexed by instrument prefix ("AKE-USD" from
        # "AKE-USD.CC 8h").
        self.trials: Dict[str, List[dict]] = {}
        kpath = os.path.join(root, "data/trials/kc4_pool.jsonl")
        self.trials_scanned = 0
        #: Rows that carry a VALUE in each slot a stage is judged from,
        #: estate-wide. Zero means the slot is not a measurement.
        self.slot_filled: Dict[str, int] = {f: 0 for f in JUDGED_SLOTS}
        kept: List[dict] = []
        corrections: Dict[tuple, object] = {}
        if os.path.exists(kpath):
            with open(kpath, encoding="utf-8") as fh:
                for line in _jsonl_rows.lines(fh):
                    if not line.strip():
                        continue
                    try:
                        r = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if r.get("event") == "CORRECTED":
                        # F06 / CL-1479: a dated correction is not a trial
                        # event; the slot it fills is applied to the trial's
                        # own rows below, so it is counted once per row as if
                        # the writer had filled it.
                        slot = r.get("correction_slot")
                        if slot in JUDGED_SLOTS and r.get(slot):
                            corrections[(r.get("trial_id"), slot)] = r[slot]
                        continue
                    if not str(r.get("event", "")).startswith("REGISTERED") \
                            and r.get("event") != "RESOLVED":
                        continue
                    self.trials_scanned += 1
                    kept.append(r)
        for r in kept:
            for slot in JUDGED_SLOTS:
                fill = corrections.get((r.get("trial_id"), slot))
                if not r.get(slot) and fill:
                    r[slot] = fill
                if r.get(slot):
                    self.slot_filled[slot] += 1
            ibs = str(r.get("instrument_bar_size") or "")
            inst = ibs.split(".", 1)[0].split(" ", 1)[0]
            if inst:
                self.trials.setdefault(inst, []).append(r)

        self.registry: Dict[str, List[dict]] = {}
        rpath = os.path.join(root, "data/tester/registry.jsonl")
        if os.path.exists(rpath):
            from adaptive_apex.governance import jsonl_rows as _jr
            for row in _jr.rows(rpath):
                if row.get("instrument"):
                    self.registry.setdefault(
                        row["instrument"], []).append(row)

    # -- helpers -----------------------------------------------------------

    def _trials_for(self, asset: str) -> List[dict]:
        return self.trials.get(asset, [])

    def _st(self, stage: str, passed: Optional[bool], quantity: str,
            basis: str) -> StageState:
        return StageState(stage=stage, passed=passed, quantity=quantity,
                          basis=basis)

    # -- the prober --------------------------------------------------------

    def __call__(self, opp: Opportunity, stage: str) -> StageState:
        asset = opp.asset
        node = self.universe.get(asset)
        rows = self._trials_for(asset)

        if stage == "universe":
            if not self.universe:
                return self._st(stage, None, "no universe snapshot",
                                self.universe_name)
            return self._st(
                stage, node is not None,
                f"asset {'in' if node else 'NOT in'} universe "
                f"({len(self.universe)} listed)", self.universe_name)

        if stage == "data":
            if node is None:
                return self._st(stage, False, "no universe node to carry "
                                "a catalogue", self.universe_name)
            cat = node.get("catalogue") or {}
            ok = bool(cat.get("research_symbol")) and bool(
                cat.get("bar_sizes"))
            return self._st(
                stage, ok,
                (f"catalogue: {cat.get('research_symbol')} bars="
                 f"{cat.get('bar_sizes')}" if ok else
                 "catalogue names no research symbol / bar sizes — no "
                 "data route"), f"{self.universe_name}:catalogue")

        if stage == "detection":
            row = self.targeted.get(asset)
            # F322 / CL-1403: a row's index_value is None where no attention
            # index was computed for its patch — said, never formatted as 0.
            iv = row.get("index_value") if row else None
            iv_txt = f"{iv:.3f}" if isinstance(iv, (int, float)) else "none"
            return self._st(
                stage, row is not None,
                (f"in targeting table (index={iv_txt}, "
                 f"screen={row.get('screen_status')})" if row else
                 f"NOT in the current targeting table "
                 f"({len(self.targeted)} rows; historical tables not "
                 "retained — basis is tonight's table only)"),
                "data/prospecting/targeting_table.json")

        if stage in ("regime", "family", "creation", "registration"):
            if not rows:
                return self._st(
                    stage, None,
                    f"0 of {self.trials_scanned:,} trial events name "
                    f"{asset} — regime/family/creation losses are not "
                    "separable from records; waiting on: per-stage loop "
                    "records for untried instruments",
                    "data/trials/kc4_pool.jsonl")
            slot = {"regime": "regime_label", "family": "family"}.get(stage)
            if slot and not any(r.get(slot) for r in rows):
                regd = sum(1 for r in rows if str(
                    r.get("event", "")).startswith("REGISTERED"))
                elsewhere = self.slot_filled.get(slot, 0)
                why = (f"`{slot}` is blank on all {self.trials_scanned:,} "
                       f"trial events estate-wide ({SLOT_OWNER[slot]}); "
                       f"waiting on: a writer for `{slot}`"
                       if not elsewhere else
                       f"`{slot}` is blank on all {len(rows)} of {asset}'s "
                       f"trial events while {elsewhere:,} elsewhere carry "
                       "one — the writer runs and skipped this instrument; "
                       "waiting on: why")
                return self._st(
                    stage, None,
                    f"{why} — a blank slot is not a measurement and "
                    f"convicts nothing; downstream, {asset} has {regd} "
                    "REGISTERED trial(s)",
                    "data/trials/kc4_pool.jsonl")
            if stage == "regime":
                labeled = sum(1 for r in rows if r.get("regime_label"))
                return self._st(stage, labeled > 0,
                                f"{labeled}/{len(rows)} trial events carry "
                                "a regime label",
                                "data/trials/kc4_pool.jsonl")
            if stage == "family":
                fams = sorted({r["family"] for r in rows
                               if r.get("family")})
                return self._st(stage, bool(fams),
                                f"families on trials: {fams or 'NONE'}",
                                "data/trials/kc4_pool.jsonl")
            # creation / registration: a spawn IS a registry row here.
            regd = [r for r in rows
                    if str(r.get("event", "")).startswith("REGISTERED")]
            return self._st(stage, bool(regd),
                            f"{len(regd)} REGISTERED trial(s)",
                            "data/trials/kc4_pool.jsonl")

        if stage == "backtest":
            with_result = [r for r in rows if r.get("result_summary")]
            sids = sorted({str(r.get("strategy_id")).lower()
                           for r in rows if r.get("strategy_id")})
            tested_sids = [s for s in sids if os.path.exists(os.path.join(
                self.root, "data/backtests", s, "post_test.jsonl"))]
            ran = bool(with_result) or bool(tested_sids)
            return self._st(
                stage, ran if rows else None,
                (f"{len(with_result)} trial(s) with results; post_test "
                 f"for {tested_sids or 'none'}" if rows else
                 "no trials to have been tested; waiting on: trials"),
                "kc4_pool + data/backtests/")

        if stage == "qualification":
            qrows = [r for r in self.registry.get(asset, [])
                     if r.get("scorecard_status") == "passed"]
            if qrows:
                return self._st(stage, True,
                                f"{len(qrows)} passed tester-registry "
                                f"row(s): {[r['strategy_id'] for r in qrows]}",
                                "data/tester/registry.jsonl")
            # Tested but never qualified: the gate held — G0 by ruling.
            return self._st(stage, False,
                            "no passed tester-registry row — the gates "
                            "held for every candidate on this instrument",
                            "data/tester/registry.jsonl")

        if stage == "paper":
            prows = self.registry.get(asset, [])
            return self._st(stage, bool(prows),
                            (f"in tester intake: "
                             f"{[r['strategy_id'] for r in prows]}"
                             if prows else "no tester intake row"),
                            "data/tester/registry.jsonl")

        return self._st(stage, None, "prober unwired", "n/a")
