"""The MECHANISM PROPOSER's ledger — a UU lead's path to a stated mechanism.

**THE GAP, NAMED BEFORE THE BUILD (R3).** CL-34: *"Nothing proposes a mechanism
for a found pattern, registers falsifiable side-predictions before the
holdout, scores them after, or keeps a per-proposer tally."* `edge_screen`
already says what the step must guard: *"a mechanism reverse-fitted to an
anomaly is a hypothesis written after its own test"* — and a UU lead becomes a
strategy only by re-entering as a known_unknown with its mechanism stated,
which costs a second screen. What the estate does without this: a UU lead
(`uu_finder.Lead`) has nowhere to go, so the tier can confirm nothing and
learn nothing; and no proposer — operator, session or rule — is ever scored.

WHO PROPOSES IS NOT THIS MODULE'S BUSINESS
===========================================
CL-34's own words: *"the rule is before-falsifiable-scored, not who writes
it."* This is the LEDGER and its discipline, not a mechanism generator. A
proposer is a named source; the ledger makes every one of them obey the same
order — register, then look, then score — and keeps each one's track record.

THE SCORE, AND ITS SOURCE
=========================
R1 — BASIS: **primary source cited, quoted from source.** Gneiting & Raftery
(2007), *JASA* 102: a scoring rule *"is strictly proper if the maximum is
unique"* — the forecaster maximises the expected score only by issuing the
probability they believe. The Brier (quadratic) score is strictly proper
(their Example 1); so a proposer cannot improve its tally by shading its
stated probabilities. Skill is reported against the 0.5 reference (the Brier
score of a coin, 0.25) and never as a bare hit count.

**The source that argues the other way:** Gu, Kelly & Xiu (2020), *RFS* 33 —
machine forecasts earn large out-of-sample gains with no stated mechanism.
They concede in the same paper: *"these improved predictions are only
measurements. The measurements do not tell us about economic mechanisms ...
It requires the economist to add structure—to build a hypothesized mechanism
into the estimation problem."* Reconciled: a lead without a mechanism is not
noise (so leads WAIT, they are never deleted), and a mechanism is the
structure the estate's spec requires before anything spawns.

ORDER, ENFORCED
================
* A proposal must name its lead, its proposer, a mechanism of at least 20
  characters (the same bar `edge_screen` sets a known_unknown), the
  counterparty — *who is on the other side and why they lose* (the edge scope
  note's item 6, Harris) — and at least ONE side-prediction, each a binary
  claim with a stated probability strictly inside (0, 1).
* A proposal is REFUSED if its lead's holdout has been read
  (`holdout_read_on` on or before the registration date).
* An outcome may be recorded only for a registered prediction, once, on a
  date AFTER registration.

RULED — CL-34's budget (Hussain, 2026-10-13, "yes"; note under addendum 665)
==============================================================================
*(Before 2026-10-13 this heading read PROVISIONAL, before Hussain as of
2026-10-07.)* Session 7d's formulation (`research/R-CL34-uu-new-shapes.md` §7): no new
budget share; the proposer's registrations draw on UU's ruled 15% and are
charged and credited to UU **by origin** (the lead id in the origin
reference). `origin_reference_for` writes that marker; `uu_origin_credit`
reads it back. NEITHER changes how `tier_budget.re_rule` counts today: the
ruling authorises the re-count by origin, and wiring it into
`creation_feedback.tier_counts` is register row L22's open work, not built.

DETERMINISM
===========
No clock: every date is a parameter. Append-only JSONL, one row per act.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research.edge_screen import ScreenRecord
from adaptive_apex.research.shape_family_map import SHAPE_TO_FAMILY
from adaptive_apex.governance.locked_append import open_append

MIN_MECHANISM_CHARS = 20
#: The Brier score of an uninformed 0.5 forecast — the skill reference.
REFERENCE_BRIER = 0.25
#: Marker carried in a spawned strategy's origin reference (CL-34, RULED 2026-10-13).
UU_ORIGIN_MARKER = "UU-LEAD:"
#: A NONE lead's shape: not a shape — a candidate for a map version bump.
NEW_SHAPE = "NEW-SHAPE"


class ProposerMisuse(Exception):
    """The ledger refused an act out of its order."""


@dataclass(frozen=True)
class SidePrediction:
    claim: str
    probability: float

    def __post_init__(self):
        if not 0.0 < float(self.probability) < 1.0:
            raise ProposerMisuse(
                f"probability {self.probability} for {self.claim!r}: a certainty is not "
                "a forecast, and a strictly proper score cannot grade one")
        if len(self.claim.strip()) < 10:
            raise ProposerMisuse("a side-prediction must say what would falsify it")


@dataclass(frozen=True)
class Proposal:
    proposal_id: str
    lead_id: str
    proposer: str
    shape: str
    mechanism: str
    counterparty: str
    predictions: Tuple[SidePrediction, ...]

    def __post_init__(self):
        if len(self.mechanism.strip()) < MIN_MECHANISM_CHARS:
            raise ProposerMisuse("the mechanism must be stated in enough words to be wrong")
        if len(self.counterparty.strip()) < 10:
            raise ProposerMisuse("name who is on the other side of the trade and why they lose")
        if not self.predictions:
            raise ProposerMisuse("at least one falsifiable side-prediction, registered now")
        if self.shape != NEW_SHAPE and self.shape not in SHAPE_TO_FAMILY:
            raise ProposerMisuse(
                f"shape {self.shape!r} is outside the map's vocabulary; a structure "
                f"no shape names is proposed as {NEW_SHAPE!r} and goes to governance")
        if not self.proposer.strip():
            raise ProposerMisuse("a proposal without a proposer cannot be tallied")


def _rows(path: Path) -> List[dict]:
    if not Path(path).exists():
        return []
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def _append(path: Path, row: Mapping) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open_append(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def register(path, proposal: Proposal, *, date: str,
             holdout_read_on: Optional[str] = None) -> dict:
    """Register a proposal and its side-predictions BEFORE any look."""
    if holdout_read_on is not None and str(holdout_read_on) <= str(date):
        raise ProposerMisuse(
            f"{proposal.lead_id}: its holdout was read on {holdout_read_on}, on or "
            f"before this registration ({date}) — a mechanism written after the "
            "data it explains is a hypothesis written after its own test")
    rows = _rows(path)
    if any(r.get("kind") == "registered" and r["proposal_id"] == proposal.proposal_id
           for r in rows):
        raise ProposerMisuse(f"{proposal.proposal_id} is already registered")
    row = {"kind": "registered", "seq": len(rows) + 1, "date": str(date),
           "proposal_id": proposal.proposal_id, "lead_id": proposal.lead_id,
           "proposer": proposal.proposer, "shape": proposal.shape,
           "mechanism": proposal.mechanism, "counterparty": proposal.counterparty,
           "predictions": [{"i": i, "claim": p.claim, "probability": p.probability}
                           for i, p in enumerate(proposal.predictions)]}
    _append(path, row)
    return row


def resolve(path, proposal_id: str, outcomes: Mapping[int, bool], *, date: str) -> dict:
    """Record what happened to each side-prediction — once, after registration."""
    rows = _rows(path)
    reg = next((r for r in rows if r.get("kind") == "registered"
                and r["proposal_id"] == proposal_id), None)
    if reg is None:
        raise ProposerMisuse(f"{proposal_id} was never registered — nothing to score")
    if str(date) <= reg["date"]:
        raise ProposerMisuse("an outcome dated on or before its registration was known "
                             "when the prediction was written")
    done = {(r["proposal_id"], r["i"]) for r in rows if r.get("kind") == "resolved"}
    preds = {p["i"]: p for p in reg["predictions"]}
    out = []
    for i, hit in outcomes.items():
        if i not in preds:
            raise ProposerMisuse(f"{proposal_id}: no prediction {i}")
        if (proposal_id, i) in done:
            raise ProposerMisuse(f"{proposal_id}: prediction {i} is already scored")
        p = float(preds[i]["probability"])
        row = {"kind": "resolved", "seq": len(rows) + 1 + len(out), "date": str(date),
               "proposal_id": proposal_id, "proposer": reg["proposer"], "i": i,
               "outcome": bool(hit), "probability": p,
               "brier": (p - (1.0 if hit else 0.0)) ** 2}
        out.append(row)
    for row in out:
        _append(path, row)
    return {"proposal_id": proposal_id, "scored": len(out)}


@dataclass(frozen=True)
class Tally:
    proposer: str
    n: int
    mean_brier: Optional[float]
    skill: Optional[float]          # 1 − mean Brier / 0.25
    open_predictions: int


def tally(path) -> Dict[str, Tally]:
    """Per-proposer track record. n is stated beside every figure."""
    rows = _rows(path)
    regs = [r for r in rows if r.get("kind") == "registered"]
    res = [r for r in rows if r.get("kind") == "resolved"]
    out = {}
    for who in sorted({r["proposer"] for r in regs}):
        mine = [r for r in res if r["proposer"] == who]
        total = sum(len(r["predictions"]) for r in regs if r["proposer"] == who)
        mb = (sum(r["brier"] for r in mine) / len(mine)) if mine else None
        out[who] = Tally(who, len(mine), mb,
                         (1 - mb / REFERENCE_BRIER) if mb is not None else None,
                         total - len(mine))
    return out


def to_screen_record(proposal: Proposal, *, instrument: str, position: str,
                     window_bars: int, rule: str) -> ScreenRecord:
    """The SECOND screen: the lead re-enters as a known_unknown, mechanism first.

    Refused for a NEW-SHAPE proposal: no shape statistic exists for it, and a
    map version bump is a governance act (`shape_family_map`).
    """
    if proposal.shape == NEW_SHAPE:
        raise ProposerMisuse(
            f"{proposal.proposal_id} proposes a structure no shape names; it goes "
            "to governance as a map-version candidate, never to a screen")
    return ScreenRecord(instrument=instrument, position=position,
                        window_bars=window_bars, direction="positive",
                        shape=proposal.shape, tier="known_unknown",
                        hypothesis=proposal.mechanism, rule=rule)


def origin_reference_for(proposal: Proposal, *, screen_trial_id: str) -> str:
    """CL-34 (RULED 2026-10-13): the origin text that charges and credits UU by origin."""
    return (f"{UU_ORIGIN_MARKER}{proposal.lead_id}; proposal {proposal.proposal_id} "
            f"by {proposal.proposer}; screen {screen_trial_id}; {proposal.mechanism}")


def uu_origin_credit(origin_references: Iterable[str]) -> int:
    """How many strategies trace to a UU lead by ORIGIN — a reading only.

    `tier_budget.re_rule` counts by spawn tier, under which UU is zero by
    construction (7d's correction 3). CL-34's ruling (2026-10-13) says the
    re-ruling counts by origin; this function only reads, and the re-count
    is L22's wiring, not yet built.
    """
    return sum(1 for o in origin_references if UU_ORIGIN_MARKER in (o or ""))
