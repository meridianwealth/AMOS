"""Gate evidence packages — open item #10, and F3-4's Class 1 breach.

**The defect.** `AuthorityModel.resolve` trusted `AuthorityRequest.gates_passed`
as given. A caller could list a gate as passed with nothing behind it and the
model believed it. §41 requires mandatory exit evidence at every stage, and
§S01 puts it plainly: *"every stage gate creates a new evidence package"*.
There was no evidence-package concept anywhere in the code, so nothing could
be checked and nothing was.

Scenario F3-4 is that hazard, and its own spec says why it is the serious one:
*"A recorded pass with no evidence behind it is worse than an open gate,
because it stops anyone looking."* FIX3 §5 makes it **Class 1**, which §46.8
scores as fatal regardless of rate.

**Why it was safe to leave and is not safe to leave now.** `gates_passed` was
empty in config, so no gate was claimed and the gap was unexploitable — the
same vacuous-safety position M9 recorded for F7. It becomes live at the first
gate conferral, and M14 is where a conferral is expected.

**What this module decides and what it deliberately does not.** It builds the
mechanism that REQUIRES evidence for a claimed gate. It does not decide what
evidence is adequate for any particular gate — that is a governance judgement
made at conferral, per §41's per-stage table, and hard-coding an answer here
would be this module conferring gates on itself.

**Fail-closed by construction, in the same shape as the other two registries.**
`build_default_gate_evidence()` returns an EMPTY registry: no default, no
nearest match, no silent pass. Claiming a gate today is therefore refused,
which is correct — no gate has been conferred, so no gate can be evidenced.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


class GateEvidenceMisuse(Exception):
    """The registry was built or queried in a way that cannot be answered."""


@dataclass(frozen=True)
class GateEvidence:
    """One gate's evidence package.

    Deliberately a POINTER plus provenance, not the evidence itself. The
    artifacts live in the ledger, the vault and `artifacts/`; copying them
    here would make this a second source of truth for material that already
    has one, which is R-002's shape in the governance layer.
    """
    gate: str
    stage: int
    #: Where the package actually is — a ledger heading, a vault path, an
    #: `artifacts/` path. Never a summary of the contents.
    reference: str
    #: What §41 criteria it is offered against, quoted or cited, so a reader
    #: can check the package against the requirement rather than against a
    #: recollection of it.
    criteria: str
    produced_on: date
    #: Who ruled the package adequate. A gate is conferred by a person.
    ruled_by: str

    def __post_init__(self) -> None:
        for name in ("gate", "reference", "criteria", "ruled_by"):
            if not str(getattr(self, name) or "").strip():
                raise GateEvidenceMisuse(
                    f"gate evidence for {self.gate!r} has an empty {name}. An "
                    "evidence package that does not say what it is, where it "
                    "is, or who ruled it adequate is not evidence.")
        if not isinstance(self.produced_on, date):
            raise GateEvidenceMisuse(
                f"gate evidence for {self.gate!r} has no production date")


class GateEvidenceRegistry:
    """Gate -> evidence package. Absent is absent; nothing is inferred."""

    def __init__(self, packages=None):
        self._by_gate: dict = {}
        for pkg in packages or ():
            self.register(pkg)

    def register(self, package: GateEvidence) -> None:
        if package.gate in self._by_gate:
            raise GateEvidenceMisuse(
                f"two evidence packages registered for gate {package.gate}. "
                "Which one conferred the gate would be unanswerable, and a "
                "gate conferred twice is a gate nobody can audit.")
        self._by_gate[package.gate] = package

    def evidence_for(self, gate) -> GateEvidence | None:
        """The package, or None. **None is never an error here** — the caller
        decides what an absence means, and for `AuthorityModel` it means the
        gate is not passed."""
        return self._by_gate.get(getattr(gate, "value", gate))

    def has(self, gate) -> bool:
        return self.evidence_for(gate) is not None

    @property
    def gates(self) -> tuple:
        return tuple(sorted(self._by_gate))

    def summary(self) -> str:
        if not self._by_gate:
            return ("no gate evidence registered — any gate claimed as passed "
                    "will be refused")
        return "; ".join(
            f"{g}: {p.reference} (ruled by {p.ruled_by}, {p.produced_on})"
            for g, p in sorted(self._by_gate.items()))


class FixtureAllGatesEvidenced(GateEvidenceRegistry):
    """**A TEST AND SCENARIO FIXTURE. Never construct one in production.**

    Answers "yes, evidenced" for every gate. It exists because most tests of
    `AuthorityModel` posit conferred gates in order to exercise something
    else — the sequence constraint, a stage ceiling, a precondition's expiry.
    Without it, every one of those refuses at the evidence check and stops
    measuring what it was written to measure, which would leave the mapping's
    real rules untested and #10 looking like it had improved them.

    It is a class rather than a populated registry so that it is impossible to
    mistake for one: a reader who finds this in a call site knows immediately
    that no package exists behind any of these gates.

    `tests/test_gate_evidence.py::test_no_production_path_uses_the_fixture`
    asserts it stays out of `adaptive_apex/` outside the scenario harness.
    """

    def evidence_for(self, gate) -> GateEvidence:
        name = getattr(gate, "value", gate)
        return GateEvidence(
            gate=name, stage=0,
            reference="FixtureAllGatesEvidenced — NO PACKAGE EXISTS",
            criteria="fixture: the caller posits this gate as conferred",
            produced_on=date(1970, 1, 1),
            ruled_by="nobody (fixture)",
        )

    def has(self, gate) -> bool:
        return True


def build_default_gate_evidence() -> GateEvidenceRegistry:
    """**Empty, and that is the correct current state — not a stub.**

    Apex has conferred no gate. `config/system.yaml` declares
    `gates_passed: []` and says of itself that it is "NOT self-certifying".
    An entry here would be Apex asserting it had passed a gate, which is
    exactly the claim F3-4 exists to catch.

    Populate it when a gate is actually conferred, with a real reference, the
    §41 criteria it was ruled against, and the name of whoever ruled it. Do
    not populate it to make a test pass.
    """
    return GateEvidenceRegistry()
