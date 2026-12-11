"""Two folds over the fabric ledger: pipeline latency (P-R23) and
data-gate feedback (the spec's `data_gate_feedback` node). Acts 8.4-8.5.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Q4's ruling made every LOOK carry
its stage and timestamp so P-R23's latency could be DERIVED — and no code
derives it; the life-remaining term runs on its neutral prior. Likewise
every data-gate verdict on a handed-over candidate is supposed to return
to the fabric (ready confirms extractability; short-by-N penalises and
proposes), and nothing folds those verdicts. What the system does in their
absence: two index terms that the ledger already funds stay at priors.

Both folds return EMPTY WITH THE REASON when their input rows do not exist
yet — no hand-offs have happened (the shadow phase's incumbent still
chooses), so an empty answer is the true answer, never a zero pretending
to be measured. They are built now so the terms start measuring the day
the first hand-off lands, with no further act.

DETERMINISM: pure functions of supplied entries; timestamps compared as
ISO strings, exactly as the ledger stores them.
"""

from __future__ import annotations

from typing import Mapping, Sequence, Tuple

from adaptive_apex.prospecting.fabric_ledger import FabricEntry, FabricEvent

#: The fabric-side stage order the latency fold walks (Q4: spawn/batch/
#: pilot timing lives in the creation/testing ledgers, joined by
#: strategy id — deliberately not duplicated here).
_STAGE_ORDER = ("sentinel", "L1", "L2", "L3", "hand_off")


def pipeline_latency(entries: Sequence[FabricEntry]
                     ) -> Tuple[Mapping[str, Mapping[str, str]], str]:
    """Per patch: first timestamp seen at each stage, plus the derivation
    status. P-R23's per-family latency is the difference between these
    marks joined to the creation ledger by the hand_off rows' strategy
    ids; this fold supplies the fabric half of that join.

    F335 / CL-1415: a hand_off row's mark is its `occurred_at` only where the
    row says the pool RECORDED the birth day (`handoff.SPAWN_RECORDED`
    between `SPAWN_DAY_MARK` and `SPAWN_DAY_END`). Any other hand_off row's
    `occurred_at` is the pool's trial date, a BAR date in continuous mode
    (2022-02-16 on a patch first looked at 2026-09-08, measured); its mark is
    the day the fabric RECORDED it, the one date on the row known to be no
    earlier than the spawn, and the status counts those rows. Every other stage's mark is its `occurred_at`, as
    before."""
    from adaptive_apex.prospecting.handoff import (
        SPAWN_DAY_END, SPAWN_DAY_MARK, SPAWN_RECORDED)
    recorded = SPAWN_DAY_MARK + SPAWN_RECORDED + SPAWN_DAY_END
    marks: dict = {}
    handoffs = 0
    undated = 0
    for e in entries:
        if e.event is not FabricEvent.LOOK or e.stage not in _STAGE_ORDER:
            continue
        when = e.occurred_at
        if e.stage == "hand_off":
            handoffs += 1
            if recorded not in (e.findings or ""):
                undated += 1
                when = e.recorded_on
        patch = marks.setdefault(e.patch_id, {})
        if e.stage not in patch or when < patch[e.stage]:
            patch[e.stage] = when
    if handoffs == 0:
        status = ("no hand_off rows yet — the shadow phase's incumbent "
                  "still chooses, so latency past the fabric's own stages "
                  "is UNMEASURED and the life-remaining term stays on its "
                  "declared neutral prior (P-R23)")
    else:
        status = (f"{handoffs} hand_off row(s); join to the creation "
                  "ledger by strategy id for spawn/batch/pilot marks"
                  + (f"; {undated} of them record no spawn day (dated by "
                     "the pool's trial date, a bar date in continuous mode; "
                     "F335 / CL-1415) and are marked by the day the fabric "
                     "recorded them, an upper bound"
                     if undated else ""))
    return {p: dict(stages) for p, stages in sorted(marks.items())}, status


def gate_feedback(entries: Sequence[FabricEntry]
                  ) -> Tuple[Mapping[str, float], str]:
    """Per patch: data-gate ready rate over handed-over candidates.
    Verdicts arrive as SCREEN_VERDICT-adjacent findings? No — by the
    spec's node they are the creation loop's gate verdicts on candidates
    the TABLE put forward; the fabric records them as ACQUISITION_PROPOSAL
    (not-ready, P-R9) and — once hand-offs exist — as findings on the
    hand_off LOOKs. This fold reads both:

    * a hand_off LOOK whose findings carry 'gate: ready' counts ready;
    * one carrying 'gate: not-ready' counts against;
    * an ACQUISITION_PROPOSAL row counts against its patch (data absent
      is the strongest not-ready).

    Empty input returns empty with the reason.
    """
    ready: dict = {}
    total: dict = {}
    for e in entries:
        if e.event is FabricEvent.ACQUISITION_PROPOSAL and e.patch_id:
            total[e.patch_id] = total.get(e.patch_id, 0) + 1
        elif (e.event is FabricEvent.LOOK and e.stage == "hand_off"
              and e.patch_id):
            text = (e.findings or "").lower()
            if "gate: ready" in text:
                ready[e.patch_id] = ready.get(e.patch_id, 0) + 1
                total[e.patch_id] = total.get(e.patch_id, 0) + 1
            elif "gate: not-ready" in text:
                total[e.patch_id] = total.get(e.patch_id, 0) + 1
    if not total:
        return {}, ("no gate verdicts yet — nothing handed over and no "
                    "acquisition proposals; extractability stays on its "
                    "declared priors")
    rates = {p: ready.get(p, 0) / n for p, n in sorted(total.items())}
    return rates, (f"ready rates over {sum(total.values())} verdict(s); "
                   "P-R9 proposals count as not-ready — data absent is "
                   "the strongest not-ready")
