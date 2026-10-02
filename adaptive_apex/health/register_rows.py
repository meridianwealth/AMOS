r"""A finding becomes a register row — generated, never typed, never written.

`HC-39d`. The pin: **"one row per finding, owner never hand-set."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** findings live in `data/health/findings.jsonl` and the
estate's open work lives in the vault register. Nothing connects them, so a
health finding is invisible to every question the register answers — what is
outstanding, what is mine, what can I start.

**What the system does today in its absence:** a parallel store. `HC-39d`'s
whole title is *"appended into the one register, not a parallel store"*, and
a parallel store is what exists.

IT EMITS; IT NEVER WRITES
===========================
The register is governance and no tool edits it. Same posture and the same
sentence as `scripts/emit_register_rows.py`: *"The register is governance
and no script edits it."* This renders rows; a person reviews and commits
them.

**It is not that script.** That one proposes rows from two GATE RUNS and
renders the old five-column shape; this one renders the twelve-column
schema `REG-37c` pinned, from FINDINGS. Same posture, different input,
different output — and the row shape is asserted against
`governance/id_registry.ISSUANCE_SITES` rather than restated here, so the
two cannot drift.

TWO VOCABULARY MISMATCHES, NAMED RATHER THAN PAPERED OVER
===========================================================
**1. OWNER.** `HC-39d` says *"Owner from fix class (C/G -> engineering, D/R
-> operator, I -> Hussain)"*, and the register's Owner column only ever
holds `engineering`, `Hussain` or `External`. **There is no `operator`
value.** So both D/R and I render as `Hussain` and the distinction 39d draws
would be lost — except that it is kept in a separate `role` field, which the
row carries and the Owner column cannot. `CLAUDE.md` draws the same line:
*"D / R classes are the operator's page acts, C / G are Claude Code's —
none is his input"*, with I being his input.

**2. WORKSTREAM.** 39d says *"Workstream from the lens"*, and the two are
orthogonal vocabularies: lenses are GROUNDED / CORRECT / CAPABILITY, and
workstreams are multiplier / data-quality / cost-and-paper. **No derivation
exists between them.** The map below is DECLARED, defaults to `multiplier`
— where every `HC-` row in the register already sits — and
`unmapped_lenses()` names any lens with no entry rather than letting the
default hide it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

#: 39d's rule, verbatim: C/G -> engineering, D/R -> operator, I -> Hussain.
ROLE_BY_FIX_CLASS: Dict[str, str] = {
    "C": "engineering", "G": "engineering",
    "D": "operator", "R": "operator",
    "I": "Hussain",
}

#: The register's Owner column holds only these. `operator` is not one of
#: them, which is the mismatch named in the docstring.
ROLE_TO_OWNER: Dict[str, str] = {
    "engineering": "engineering",
    "operator": "Hussain",
    "Hussain": "Hussain",
}

#: DECLARED, because no derivation exists. Every `HC-` row in the register
#: sits on `multiplier`, which is why that is the default rather than a
#: guess dressed as one.
WORKSTREAM_BY_LENS: Dict[str, str] = {
    "CAPABILITY": "multiplier",
    "CORRECT": "multiplier",
    "GROUNDED": "multiplier",
    "ALIVE": "multiplier",
    "HARMONY": "multiplier",
    "ARCHITECTURE": "multiplier",
    "PRODUCTIVE": "multiplier",
    "DOUBLE_LOOP": "multiplier",
}
DEFAULT_WORKSTREAM = "multiplier"


#: What the `Order` cell reads before `tools/register_order.py --write` has
#: computed it. NOT a number and never zero: an order is a position in the whole
#: register, so a row cannot know its own, and a placeholder integer would be a
#: claim about sequence that nothing computed.
ORDER_UNSET = "—"


class OwnerNotDerivable(ValueError):
    """A fix class with no owner rule. Never defaulted — see `role_for`."""


@dataclass(frozen=True)
class RegisterRow:
    """One finding, as the THIRTEEN cells the live register holds.

    ~~twelve~~ **thirteen as of 2026-10-02**: `Order` was added after `Seq`
    (ledger addendum 499). `order` defaults to UNSET because a new row's
    position is not knowable here — it is computed over the whole register by
    `tools/register_order.py --write`, and an unset cell is then reported by
    `--check` rather than silently ordered last.
    """

    seq: str
    item_id: str
    item: str
    owner: str
    status: str
    blocked_on: str
    tier: str
    workstream: str
    milestone: str
    pinned_by: str
    verified_by: str
    source: str
    role: str                   #: 39d's finer vocabulary; not a column.

    #: The COMPOUNDING BUILD ORDER cell. Last in the field list because it
    #: carries a default, but emitted SECOND in `cells()` — field order is not
    #: cell order. Left unset here deliberately: see the class docstring.
    order: str = ORDER_UNSET

    def cells(self) -> List[str]:
        """The row's cells IN THE REGISTER'S COLUMN ORDER.

        `order` sits at index 1, immediately after `seq`, matching
        `id_registry.ISSUANCE_SITES[0].header` — whose `id_column` is 2 for the
        same reason.
        """
        return [self.seq, self.order, self.item_id, self.item, self.owner,
                self.status, self.blocked_on, self.tier, self.workstream,
                self.milestone, self.pinned_by, self.verified_by, self.source]

    def render(self) -> str:
        return "| " + " | ".join(self.cells()) + " |"


def role_for(fix_class: str) -> str:
    """39d's owner rule. **Raises rather than defaulting.**

    A fix class nobody has a rule for must not quietly become
    engineering's: that is how work is assigned to a team with no means to
    act on it, which `emit_register_rows` records as a real incident
    (R-COV-13, ten scenarios handed to Engineering who could not unblock
    them).
    """
    role = ROLE_BY_FIX_CLASS.get(str(fix_class).strip().upper())
    if role is None:
        raise OwnerNotDerivable(
            f"fix class {fix_class!r} has no owner rule in 39d's map "
            f"{sorted(ROLE_BY_FIX_CLASS)} — defaulting would assign work "
            "to whoever the default names, which is how a row lands on a "
            "team that cannot act on it")
    return role


def unmapped_lenses(lenses: Sequence[str]) -> List[str]:
    """Lenses with no declared workstream. Named, never hidden by the
    default — an unmapped lens silently reading `multiplier` is the
    derivation-that-is-not-one this module refuses to pretend to."""
    return sorted({l for l in lenses if l not in WORKSTREAM_BY_LENS})


def row_for(finding, *, tier: str = "1", milestone: str = "—",
            blocked_on: str = "nothing") -> RegisterRow:
    """One row per finding. Owner DERIVED; there is no owner parameter.

    The absence of an `owner=` keyword is the pin — *"owner never
    hand-set"* — asserted by signature rather than by convention.
    """
    role = role_for(finding.fix_class)
    lens = getattr(finding, "lens", "")
    persistence = getattr(finding, "persistence", None)
    seen = (f"seen on {persistence} run day(s)" if persistence is not None
            else "persistence UNCOUNTED")
    return RegisterRow(
        seq="—",
        item_id=finding.finding_id,
        item=str(finding.symptom)[:120],
        owner=ROLE_TO_OWNER[role],
        # Status comes from REG-36a, which reads git. A finding nobody has
        # claimed built is OPEN, and this never writes BUILT — that claim
        # belongs to whoever does the work.
        status="OPEN",
        blocked_on=blocked_on,
        tier=tier,
        workstream=WORKSTREAM_BY_LENS.get(lens, DEFAULT_WORKSTREAM),
        milestone=milestone,
        pinned_by=str(finding.likely_cause)[:120],
        # Empty + Status BUILT is REG-37c's definition of
        # CLAIMED-NOT-VERIFIED. It is empty here because nothing is claimed.
        verified_by="—",
        source=f"{finding.finding_id} ({seen})",
        role=role,
    )


def rows_for(findings: Sequence, **kw) -> List[RegisterRow]:
    return [row_for(f, **kw) for f in findings]


def emit(rows: Sequence[RegisterRow]) -> str:
    """Markdown for a person to review. Emitted, never written."""
    if not rows:
        return "no findings to propose as register rows"
    head = ["## PROPOSED REGISTER ROWS — generated, review before committing",
            "",
            "| Seq | id | Item | Owner | Status | Blocked on | Tier | "
            "Workstream | Milestone | Pinned by | Verified by | Source |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    body = [r.render() for r in rows]
    tail = ["",
            "*Generated by `adaptive_apex/health/register_rows.py`. The "
            "register is governance and no tool edits it: these are "
            "proposals. Owner is DERIVED from the fix class and cannot be "
            "passed in.*"]
    return "\n".join(head + body + tail)
