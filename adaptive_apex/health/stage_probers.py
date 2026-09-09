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
"""

from __future__ import annotations

import glob
import json
import os
from typing import Dict, List, Optional, Set

from .opportunity_replay import Opportunity, StageState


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
        if os.path.exists(kpath):
            with open(kpath, encoding="utf-8") as fh:
                for line in fh:
                    if not line.strip():
                        continue
                    try:
                        r = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if not str(r.get("event", "")).startswith("REGISTERED") \
                            and r.get("event") != "RESOLVED":
                        continue
                    self.trials_scanned += 1
                    ibs = str(r.get("instrument_bar_size") or "")
                    inst = ibs.split(".", 1)[0].split(" ", 1)[0]
                    if inst:
                        self.trials.setdefault(inst, []).append(r)

        self.registry: Dict[str, List[dict]] = {}
        rpath = os.path.join(root, "data/tester/registry.jsonl")
        if os.path.exists(rpath):
            with open(rpath, encoding="utf-8") as fh:
                for line in fh:
                    if line.strip():
                        row = json.loads(line)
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
            return self._st(
                stage, row is not None,
                (f"in targeting table (index={row.get('index_value'):.3f}, "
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
