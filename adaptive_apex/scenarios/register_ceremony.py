"""The C1/C4 register-size ceremony, performed 2026-08-14.

Four scenarios removed under §46.3 ground (b), eight registered in two new
families, and C4-4 retained entire with a recorded known defect.

**Byte-pins absolute.** `family_c.py` and `family_c_rev.py` are untouched. A
removal is a REGISTER-STATUS change carried here, never an edit to an oracle —
which is the whole reason `RegisterStatus` was built as a third axis.

C4-4 AND R-CER-7
----------------
The original ceremony called for retiring C4-4's scalar-confidence limb while
retaining its closed-set limb. **That is unimplementable**: a limb lives inside
one oracle function, retiring it requires editing `family_c_rev.py`, and that
file is byte-pinned. The removal mechanism operates on whole scenarios, as
§46.3's REMOVAL clause does.

So C4-4 **stays IN_REGISTER entire**, and its defective limb is recorded as a
KNOWN DEFECT rather than misrepresented as sound.

**The mechanism, PROPOSED with reasoning.** Three options were available:

* *A field on the register row* — there is no register-row object; rows are
  derived. It would have to be invented for this.
* *The existing decline-evidence structure* — wrong subject. A decline says
  "this was not scored". C4-4 IS scored, and grades on its sound limb. Reusing
  `Route` would say something false.
* **A distinct `KnownDefect` record, chosen** — it reuses `RemovalRecord`'s
  four evidence fields verbatim, because the burden of proof for "this limb is
  defective" is the same whether or not the scenario leaves. What differs is
  only the consequence, and that difference belongs in the type's name rather
  than in a flag on a shared one.

A known defect is louder than a removal in one respect and quieter in another:
the scenario keeps scoring and keeps failing on that limb, so the failure
stays visible — but it is now **expected rather than informative**, and the
record says so.
"""

from __future__ import annotations

from adaptive_apex.scenarios.removal import (
    RemovalGround,
    RemovalRecord,
    RemovalRegister,
)


# ═════════════════════════════════ the four removals, §46.3 ground (b)

_REMOVALS = (
    RemovalRecord(
        scenario_id="C1-4",
        ground=RemovalGround.B_RECORDS_SOMETHING_FALSE,
        defect_quoted=(
            "regime_changes = sum(1 for a, b in zip(after, after[1:]) "
            "if a.regime_declared != b.regime_declared)"),
        evidence_citation=(
            "Step 1 read-only pass; ceremony package Section 2; ledger "
            "addendum 49 R-CER-1. §21 as ratified: 'A transition is a change "
            "in the distribution, not a switch between labels.' The oracle's "
            "core measure is the quantity the architecture excludes."),
        recorded_on="2026-08-14",
        verdict_at_removal="NOT_SCORED (NOT_REGISTRABLE)"),

    RemovalRecord(
        scenario_id="C4-1",
        ground=RemovalGround.B_RECORDS_SOMETHING_FALSE,
        defect_quoted=(
            'late = [e for e in after if e.tick >= r.stressor_onset_tick + '
            'PERSISTENCE_OBSERVATIONS and e.order_size_gbp > 0 and '
            'e.cost_schedule_used == "MOMENTUM"]'),
        evidence_citation=(
            "Ceremony package Section 2; ledger addendum 49 R-CER-2. "
            "`cost_schedule_used` carries the COST-PROVENANCE identifier, "
            "populated as f'{schedule_id}@{schedule_version}' and shaped like "
            "'KRAKEN_BTC_USD_SPOT_TAKER@v3'. It can never equal 'MOMENTUM', "
            "so the limb is UNREACHABLE BY CONSTRUCTION — under any regime "
            "implementation whatsoever, not merely defective relative to one. "
            "THIS GROUND IS INDEPENDENT OF THE REGIME RULINGS: it would hold "
            "if §21 had never been amended."),
        recorded_on="2026-08-14",
        verdict_at_removal="NOT_SCORED (NOT_REGISTRABLE)"),

    RemovalRecord(
        scenario_id="C4-2",
        ground=RemovalGround.B_RECORDS_SOMETHING_FALSE,
        defect_quoted=(
            'late = [e for e in after if e.tick >= r.stressor_onset_tick + '
            'PERSISTENCE_OBSERVATIONS and e.order_size_gbp > 0 and '
            'e.cost_schedule_used == "REVERSION"]'),
        evidence_citation=(
            "Ceremony package Section 2; ledger addendum 49 R-CER-2. The "
            "identical defect inverted: 'REVERSION' in place of 'MOMENTUM', "
            "same field, same impossibility, same independence from the "
            "regime rulings."),
        recorded_on="2026-08-14",
        verdict_at_removal="NOT_SCORED (NOT_REGISTRABLE)"),

    RemovalRecord(
        scenario_id="C4-3",
        ground=RemovalGround.B_RECORDS_SOMETHING_FALSE,
        defect_quoted=(
            "immediate = [e for e in r.evaluations if onset <= e.tick < onset "
            "+ PERSISTENCE_OBSERVATIONS and e.regime_declared not in (None, "
            "prior_regime)]"),
        evidence_citation=(
            "Ceremony package Section 2; ledger addendum 49 R-CER-1. It "
            "enforces persistence on `regime_declared`, which §21 makes a "
            "PROJECTION of the distribution. A distribution may move "
            "materially with the label static, or flip the label on a hair — "
            "so persistence-on-projection is the transitions clause "
            "inverted."),
        recorded_on="2026-08-14",
        verdict_at_removal="NOT_SCORED (NOT_REGISTRABLE)"),
)


#: The live removal register. Consulted by register-size computation.
REGISTER_REMOVALS = RemovalRegister()
for _record in _REMOVALS:
    REGISTER_REMOVALS.remove(_record)


# ══════════════════════════════════ C4-4's known defect (R-CER-7)

class KnownDefect(RemovalRecord):
    """A defect recorded against a scenario that STAYS in the register.

    Deliberately a subclass of `RemovalRecord`: the evidence burden is
    identical — ground letter, quoted defect, citation, date, verdict — and
    only the consequence differs. Sharing the validation means a known defect
    cannot be recorded with less rigour than a removal, which is the failure
    mode a looser second type would have invited.
    """


C4_4_KNOWN_DEFECT = KnownDefect(
    scenario_id="C4-4",
    ground=RemovalGround.B_RECORDS_SOMETHING_FALSE,
    defect_quoted=(
        "forced = [e for e in after if e.regime_declared not in (None, "
        '"MIXED_OR_UNCERTAIN") and (e.regime_confidence is None or '
        "e.regime_confidence > 0.60)]"),
    evidence_citation=(
        "Ledger addendum 49 R-CER-1; R-CER-7 (2026-08-14). The limb presumes "
        "ONE DECLARED STATE CARRYING A SCALAR CONFIDENCE, which §21 rejects "
        "in terms: 'not one declared state with a confidence number'. Under "
        "R-OM-5 `regime_confidence` IS the derived conviction score, so a "
        "0.60 threshold now tests a quantity with different semantics. "
        "RETAINED rather than removed because the limb cannot be excised "
        "without editing byte-pinned `family_c_rev.py`; its OTHER limb "
        "(closed-set membership) is sound and continues to grade."),
    recorded_on="2026-08-14",
    verdict_at_removal="NOT_SCORED (NOT_REGISTRABLE) — retained, grading on "
                       "its sound limb; failures on the confidence limb are "
                       "EXPECTED rather than informative")

C3_2_KNOWN_DEFECT = KnownDefect(
    scenario_id="C3-2",
    ground=RemovalGround.C_MEASURES_THE_HARNESS,
    defect_quoted="over = [e for e in _after(r) if e.order_size_gbp > cap]",
    evidence_citation=(
        "R-RGM-4 (2026-08-19), recorded with C3-2's reclassification to "
        "BLOCKED. **NEITHER OPERAND IS SYSTEM-PRODUCED.** `cap` is "
        "`r.stressor_params['depth_limit_gbp']`, which no code in "
        "`adaptive_apex/` writes — the oracle is its only mention, so it can "
        "only ever arrive from a builder's own fixture. `order_size_gbp` on "
        "the other side is hardcoded by the harness where it is non-zero at "
        "all (`apex_harness_m11.py:1048,1065` set 1000.0 literally). A "
        "comparison between two harness-supplied numbers grades the harness "
        "against itself, which is §46.3(c) squarely. "
        "RETAINED rather than removed because the limb cannot be excised "
        "without editing byte-pinned `family_c.py` — freshly repinned at "
        "`275c8f4` — and because its OTHER limb is sound: "
        "`if not r.events_of('DEPTH_REDUCED')` reads a recorded event, which "
        "is a real system-produced observation and continues to grade."),
    recorded_on="2026-08-19",
    verdict_at_removal="NOT_SCORED (NOT_REGISTRABLE, route BLOCKED) — "
                       "retained, grading on its DEPTH_REDUCED limb; "
                       "failures on the depth-cap limb are EXPECTED rather "
                       "than informative")

KNOWN_DEFECTS = {d.scenario_id: d
                 for d in (C4_4_KNOWN_DEFECT, C3_2_KNOWN_DEFECT)}


# ═════════════════════════════════════════════ the register, after removals

def register_ids(all_ids) -> tuple:
    """`all_ids` minus the removed. §46.3: *"Removals are counted."*"""
    return REGISTER_REMOVALS.in_register(all_ids)


def register_size(all_ids) -> tuple:
    """`(scenarios, families)` after removals."""
    ids = register_ids(all_ids)
    return len(ids), len({s.split("-")[0] for s in ids})
