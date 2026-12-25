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
  * The legacy reading is by key names (a key whose words name `deciding`, `names_deciding`, CL-1701;
    until 2026-12-25 any key holding "decid"; then n, n_decisions, decisions, n_dec) and the marker words;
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
    deciding = any(names_deciding(p) for p in path)   # CL-1701: by words, not the "decid" substring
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


# ---------------------------------------------------------------------- o4e (R-CL951-1, PROVISIONAL)
# F259 / CL-951, R-CL951-1 o4e, built PROVISIONAL 2026-12-02 by session A11 from the four steps in
# `research/R-CL951-1-feasibility-obligation.md` (READY: prereg 2b1c7349, results 0a05f3bf; gate
# `scripts/mc_cl951_1_feasibility_scope.py` 2a57102c, its `read_o4e` ported here unchanged in meaning).
# A pre-registration that decides on data DECLARES its deciding inputs on one line; its record's block
# names the same inputs, each counted from its EXTENT, or from the rule's decision times with no forward
# return read (Lakens 2024: an update before the data costs no severity if independent of the test data;
# Rubin, contrary: a sample-based deviation does). A count that disagrees with its own arithmetic is
# refused; deciding keys in a record that declares nothing is a finding. Enforced by `ask_readiness` F2
# only from its FEASIBILITY_FROM, 2026-12-03 as ratified in ledger addendum 1542 (R-CL951-1).
_DECLARED = re.compile(r"^\s*\**\s*Deciding inputs\s*:?\**\s*:?\s*(.+?)\s*$", re.M | re.I)
COUNT_FROM = ("extent", "decision_times")


def extent_count(span_min: float, step_min: float, need_min: float) -> int:
    """Decision times whose look-back and horizon fit inside the span: floor((span - need) / step) + 1,
    and 0 when the span is shorter than the need. Read from the input's extent, never its outcomes."""
    if step_min <= 0:
        raise ValueError("the decision step must be positive")
    if span_min < need_min:
        return 0
    return int((span_min - need_min) // step_min) + 1


def declared_inputs(prereg_text: str) -> List[str]:
    """The deciding inputs a pre-registration declares on its `Deciding inputs:` line, in order."""
    m = _DECLARED.search(prereg_text or "")
    if not m:
        return []
    return [x.strip(" `*") for x in re.split(r"[,;]", m.group(1)) if x.strip(" `*")]


def extent_entry(span_min: float, step_min: float, need_min: float, minimum: int = FLOOR) -> Dict[str, Any]:
    """A block entry counted from the input's extent."""
    return {"count_from": "extent", "span_min": float(span_min), "step_min": float(step_min),
            "need_min": float(need_min), "count": extent_count(span_min, step_min, need_min),
            "minimum": int(minimum)}


def times_entry(count: int, minimum: int = FLOOR) -> Dict[str, Any]:
    """A block entry counted from the rule's decision times, read with no forward return."""
    return {"count_from": "decision_times", "count": int(count), "minimum": int(minimum)}


def require_inputs(entries: Mapping[str, Mapping[str, Any]]) -> Dict[str, Any]:
    """The gate's call BEFORE it scores, o4e form: each declared input's entry (`extent_entry` or
    `times_entry`). Returns the block, or raises `Infeasible`; a dishonest entry raises ValueError."""
    for k, e in entries.items():
        if scope_entry_findings(k, e):
            raise ValueError("; ".join(scope_entry_findings(k, e)))
    counts = {k: int(e["count"]) for k, e in entries.items()}
    b = block(preflight(counts, {k: int(e.get("minimum", FLOOR)) for k, e in entries.items()}))
    b["inputs"] = {k: dict(e) for k, e in entries.items()}
    if b["infeasible"]:
        raise Infeasible(b)
    return b


def scope_entry_findings(name: str, e: Any) -> List[str]:
    """What is wrong with one block entry: no stated source, or a count its own arithmetic does not give."""
    if not isinstance(e, Mapping):
        return [f"{name}: no entry"]
    src = e.get("count_from")
    if src not in COUNT_FROM:
        return [f"{name}: the count names no source ({'/'.join(COUNT_FROM)})"]
    if src == "extent":
        try:
            want = extent_count(float(e["span_min"]), float(e["step_min"]), float(e["need_min"]))
        except (KeyError, TypeError, ValueError):
            return [f"{name}: an extent count without span, step and need"]
        if e.get("count") != want:
            return [f"{name}: count {e.get('count')} is not its extent arithmetic {want}"]
    return []


# F197 / CL-1701 (session A6, 2026-12-25; note `research/R-CL1701-deciding-key-names.md`). Which KEY NAMES a
# deciding input. Until this, both readers matched "decid" anywhere in a key, case-folded, so a gate's own
# STATE names (UNDECIDED, forward_edge_check's ruled state; UNDECIDABLE), a key saying it does NOT decide
# (`..._not_deciding`) and provenance (`decided_by`) read as deciding inputs, and F2 read an ask NOT READY on
# a name (measured: A10's R-CL1239-1 runs 1 and 2). The rule now reads WORDS: a key names a deciding input
# when one of its words is DECIDING_WORD and the word before it is not a negation. "deciding" is the word
# the rule was written for: the block's own `deciding` map and R-CL951-1's P4 plant ("a NO DECISIONS cell
# or a `deciding` map"). Census of every "decid" key in 5,024 JSON records under artifacts/ and research/,
# 2026-12-25: the three that name an input (`deciding`, `deciding_input`, `store_and_deciding`) still read;
# the fifteen others (states, negations, provenance, outcomes) do not. LIMIT: a gate naming a deciding input
# by another word (`decides_on`, `decider`) is not read; the census found none.
DECIDING_WORD = "deciding"
_NEGATIONS = frozenset({"not", "non", "no", "un"})
_WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")


def names_deciding(key: Any) -> bool:
    """True when the key's words name a deciding input: DECIDING_WORD, not negated by the word before it.
    Words split at non-alphanumerics and case changes (`decidingInputs`, `NOT_DECIDING`, `nonDeciding`)."""
    words = [w.lower() for w in _WORD.findall(str(key))]
    return any(w == DECIDING_WORD and (i == 0 or words[i - 1] not in _NEGATIONS) for i, w in enumerate(words))


def _deciding_keys(obj: Any) -> bool:
    if isinstance(obj, dict):
        return any(k != BLOCK and (names_deciding(k) or _deciding_keys(v)) for k, v in obj.items())
    if isinstance(obj, list):
        return any(_deciding_keys(v) for v in obj)
    return False


def scope_findings(prereg_text: str, records: Mapping[str, Any]) -> List[str]:
    """o4e over a pre-registration's text and the records its results stand on ({path: parsed})."""
    names = declared_inputs(prereg_text)
    if not names:
        keyed = sorted(p for p, r in records.items() if _deciding_keys(r))
        return [f"the pre-registration declares no deciding input and {p} carries deciding keys" for p in keyed]
    blocks = {p: declared(r) for p, r in records.items()}
    blocks = {p: b for p, b in blocks.items() if b and b.get("read_before_scoring") is True and "inputs" in b}
    if not blocks:
        return [f"deciding inputs declared ({', '.join(names)}) and no record carries an o4e block read "
                f"before scoring (`prereg_feasibility.require_inputs`)"]
    out = []
    for p, b in sorted(blocks.items()):
        ent = b.get("inputs") or {}
        if sorted(ent) != sorted(names):
            out.append(f"{p}: the block names {sorted(ent)}, the pre-registration declares {sorted(names)}")
        for name in names:
            if name not in ent:
                continue
            bad = scope_entry_findings(name, ent[name])
            if bad:
                out += [f"{p}: {x}" for x in bad]
            elif int(ent[name].get("count", 0)) < max(FLOOR, int(ent[name].get("minimum", FLOOR))):
                out.append(f"{p}: {name} holds {ent[name].get('count')} decisions, below its floor")
    return out
