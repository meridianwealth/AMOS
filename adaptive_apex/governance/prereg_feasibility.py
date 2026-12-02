r"""PRE-REGISTRATION FEASIBILITY — can each deciding input hold its own decision rule, read BEFORE scoring?
F259 / CL-951 (session A11, 2026-12-02). Research note `research/R-CL951-prereg-feasibility.md`.

THE GAP, NAMED (R3). A pre-registration names the inputs its verdict DECIDES on ("leg 1 PASSES for a T
when T HOLDS on R1 and R2"). Nothing read, before the scored run, whether each of those inputs holds
even one decision. R-CL803-2's R2 held 12 minutes where one decision needs 75, so R2 had 0 decisions
and the conjunction could only read FAIL, whatever the data said (gate 483c372b, record
artifacts/mc_cl803_2_tif_fees/run1_seeds_803_1065_80302.json). `ask_readiness` read the ask READY,
because it reads the ORDER of the four steps and, by its own docstring, never their substance. What
the system did in the check's absence: the builder noticed while writing the gate, ran it anyway (the
pre-registration was committed), and the ask carried a foregone verdict to Hussain, READY.

WHAT THIS DOES.
  * `preflight(counts, minima)` reads the number of decisions each DECIDING input holds, counted by the
    gate's own decision rule with no outcome scored, and names every input below its floor.
  * `require(counts, minima)` is the gate's call before it scores anything: it returns the record's
    `feasibility` block, or raises `Infeasible` carrying that block, so a gate that uses it cannot
    produce a scored verdict on an input that cannot be met. The amendment is then made where it is
    still honest: before any outcome is seen.
  * `empty_deciding(record)` reads a gate record, new or old, for a deciding input that held no
    decisions: an infeasible `feasibility` block, or the legacy shapes (a "NO DECISIONS" value or a
    NO_DECISIONS true, or a decision count of 0, under a key that names "decid"). `ask_readiness`
    reads it on the records the results commit carries (obligation F1).

WHAT THE CHECK DOES NOT REQUIRE, and this does. The row asks that an infeasible criterion be flagged
before the scored run. This also (i) gives every gate one shared block shape, so the readiness reader
needs no per-gate code; (ii) reads the records of gates written before it existed, so the instance that
found the gap (R-CL803-2) is caught on its own committed bytes; (iii) carries a declared per-input
minimum above the floor when a pre-registration states one with its basis, and refuses a minimum below
the floor.

THE FLOOR. `FLOOR = 1`: one decision. It is not chosen; it is the logical edge. A criterion that must
HOLD on an input with no decisions cannot hold, and one that must hold on EVERY decision holds
vacuously; either way the input decides nothing. Any higher minimum (a power floor) is a number in a
decision path, so it is never defaulted here: the pre-registration declares it, with its basis.

LIMITS, stated.
  * It reads the counts the gate hands it. A gate that counts with a different rule from the one it
    scores, or never calls `require`, is not caught here; `ask_readiness` F2 catches only the missing
    block, for pre-registrations landing on or after `ask_readiness.FEASIBILITY_FROM`.
  * `read_before_scoring` is the gate's own word. Order inside one process is not provable from the
    record; the gate's code is, and it is committed alone before the run (G1).
  * The legacy reading is by key names ("decid", n, n_decisions, decisions, n_dec) and the marker words;
    a gate that recorded emptiness under other words is not read. Measured over every ask note on
    record in `research/R-CL951-prereg-feasibility.md`.

Determinism: no clock, no randomness; pure functions of their arguments.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Tuple

FLOOR = 1
BLOCK = "feasibility"

_MARK = re.compile(r"^no[ _]decisions$", re.I)
_ZERO_KEYS = frozenset({"n", "n_decisions", "decisions", "n_dec"})


class Infeasible(ValueError):
    """A deciding input holds fewer decisions than its floor: the gate must not score."""

    def __init__(self, block: Dict[str, Any]):
        self.block = block
        names = ", ".join(f"{k} ({block['deciding'][k]} < {block['minimum'][k]})" for k in block["infeasible"])
        super().__init__(f"INFEASIBLE before scoring: {names}; amend the pre-registration before any "
                         f"scored run (no outcome has been seen)")


@dataclass(frozen=True)
class Reading:
    counts: Dict[str, int]
    minima: Dict[str, int]
    infeasible: Tuple[str, ...] = field(default_factory=tuple)

    @property
    def feasible(self) -> bool:
        return not self.infeasible


def preflight(counts: Mapping[str, int], minima: Optional[Mapping[str, int]] = None) -> Reading:
    """Name every deciding input whose decision count is below its floor. `counts` maps each DECIDING
    input to the decisions the gate's own rule finds in it (no outcome scored); `minima` carries a
    pre-registered minimum per input, which may only RAISE the floor."""
    if not counts:
        raise ValueError("no deciding input named: a pre-registration decides on at least one")
    minima = dict(minima or {})
    unknown = sorted(set(minima) - set(counts))
    if unknown:
        raise ValueError(f"a minimum names an input that is not deciding: {', '.join(unknown)}")
    lo = {k: v for k, v in minima.items() if not isinstance(v, int) or isinstance(v, bool) or v < FLOOR}
    if lo:
        raise ValueError(f"a declared minimum below the floor {FLOOR}: {lo}")
    c, m = {}, {}
    for k, v in counts.items():
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            raise ValueError(f"the count for {k!r} is not a decision count: {v!r}")
        c[str(k)] = v
        m[str(k)] = minima.get(k, FLOOR)
    return Reading(counts=c, minima=m, infeasible=tuple(k for k in c if c[k] < m[k]))


def block(reading: Reading) -> Dict[str, Any]:
    """The record's `feasibility` block: the counts, the floors, and the inputs below them."""
    return {"read_before_scoring": True, "deciding": dict(reading.counts), "minimum": dict(reading.minima),
            "infeasible": list(reading.infeasible), "verdict": "FEASIBLE" if reading.feasible else "INFEASIBLE"}


def require(counts: Mapping[str, int], minima: Optional[Mapping[str, int]] = None) -> Dict[str, Any]:
    """The gate's call BEFORE it scores: the block to put in the record under `BLOCK`, or `Infeasible`."""
    b = block(preflight(counts, minima))
    if b["infeasible"]:
        raise Infeasible(b)
    return b


def declared(record: Any) -> Optional[Dict[str, Any]]:
    """The record's top-level `feasibility` block, or None."""
    if isinstance(record, dict) and isinstance(record.get(BLOCK), dict):
        return record[BLOCK]
    return None


def _legacy(obj: Any, path: Tuple[str, ...], out: List[str]) -> None:
    deciding = any("decid" in p.lower() for p in path)
    if isinstance(obj, dict):
        for k, v in obj.items():
            ks = str(k)
            if deciding and ks.upper() == "NO_DECISIONS" and v is True:
                out.append("/".join(path + (ks,)))
            elif deciding and ks.lower() in _ZERO_KEYS and isinstance(v, int) and not isinstance(v, bool) and v == 0:
                out.append("/".join(path + (ks,)))
            else:
                _legacy(v, path + (ks,), out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _legacy(v, path + (str(i),), out)
    elif isinstance(obj, str) and deciding and _MARK.match(obj.strip()):
        out.append("/".join(path))


def empty_deciding(record: Any) -> List[str]:
    """Every deciding input the record shows empty or below its floor: the `feasibility` block's
    infeasible inputs, then each legacy marker's key path (outside the block)."""
    out: List[str] = []
    b = declared(record)
    if b:
        out += [f"{BLOCK}/{k} ({b.get('deciding', {}).get(k)} decisions)" for k in b.get("infeasible") or []]
    rest = {k: v for k, v in record.items() if k != BLOCK} if isinstance(record, dict) else record
    _legacy(rest, (), out)
    return out
