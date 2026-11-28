"""F118 / CL-474 — ONE list of the gates that are RED by ruling, and the clauses each ruling accepts.

RULED by Hussain, "yes", option (1), as R-CL474-1, ledger addendum 1010 (built by session prod-07).
The hand-off close (`handoff_check`, CL-444 of addendum 979) and the release gate
(`release_gates.reading`) read this one list. Each entry names its gate, the ruling id, the
addendum that records the ruling, the ACCEPTED CLAUSES, and the reader of that gate's own output.

A selected gate reads ACCEPTED only when:
- its verdict is RED (a ruling that accepts a criterion says nothing of a TIMEOUT or an ERROR); and
- the clauses its output reads RED are a non-empty SUBSET of the entry's accepted clauses.

Otherwise it FAILS, naming each clause outside the set. An output the entry's reader cannot read
FAILS too, saying so. A gate with no entry is never ACCEPTED.

The readers read each gate's printed output as it stands, so no check changed to be read. Each one
is fail-closed: anything it does not recognise is a clause of its own, outside every accepted set.

An entry is added only under a ruling that names its clauses. It is removed when its gate is GREEN
again, and the close names such an entry as STALE (CL-444).
"""
from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from typing import Callable, Dict, FrozenSet, Iterable, List, Mapping, Optional, Set, Tuple

#: the clause a reader reports when it cannot read the output at all; never accepted
UNREADABLE = "(output unreadable)"


@dataclass(frozen=True)
class AcceptedRed:
    ruling: str                    #: the ruling id (CL-444: RULED or RATIFIED by Hussain on the committed ledger)
    addendum: int                  #: the addendum that records it
    declared: str                  #: the date the entry was declared
    clauses: FrozenSet[str]        #: the clauses the ruling accepts RED
    reader: str                    #: the name of the reader of this gate's output, in `READERS`


# ------------------------------------------------------------------ the readers
def _seed_invariants(out: str) -> Set[str]:
    """`scripts/mc_cl410_series_clock.py`: per seed, `seed N: invariants {...}` and
    `plants RED {...} twin X`, then `VERDICT V: ... live leg STATE; ...`. A False invariant is
    its own name, a False plant is `plant <name>`, a False twin is `twin`. The live leg's own
    `holds` is printed truncated, so it is read from its state: a RAN leg holds by the gate's
    construction and a SKIPPED one is excused, so any other state reads `live`."""
    red: Set[str] = set()
    seeds = 0
    for line in out.splitlines():
        m = re.match(r"\s*seed \S+: invariants (\{.*\})\s*$", line)
        if m:
            seeds += 1
            red |= {k for k, v in ast.literal_eval(m.group(1)).items() if v is not True}
            continue
        m = re.match(r"\s*plants RED (\{.*\}) twin (\w+)\s*$", line)
        if m:
            red |= {f"plant {k}" for k, v in ast.literal_eval(m.group(1)).items() if v is not True}
            if m.group(2) != "True":
                red.add("twin")
    v = re.search(r"^VERDICT (\w+):.*\blive leg (\w+);", out, re.M)
    if not seeds or v is None:
        return {UNREADABLE}
    if v.group(2) not in ("RAN", "SKIPPED"):
        red.add("live")
    if v.group(1) == "RED" and not red:
        red.add(UNREADABLE)                  # RED with every printed clause true: something unprinted
    return red


def _twin_tally(out: str) -> Set[str]:
    """`scripts/mc_cl245_weekly_cadence.py`: `twin (the build): {...}` counts the worlds each
    invariant broke in (a key other than `worlds` is a broken invariant), and every
    `plant P: GREEN (unfireable?) ...` line is `plant P`."""
    m = re.search(r"^twin \(the build\): (\{.*\})\s*$", out, re.M)
    v = re.search(r"^VERDICT: (\w+)\s*$", out, re.M)
    if m is None or v is None:
        return {UNREADABLE}
    red = {k for k, n in ast.literal_eval(m.group(1)).items() if k != "worlds" and n}
    red |= {f"plant {p}" for p in re.findall(r"^plant (\S+): GREEN", out, re.M)}
    if v.group(1) == "RED" and not red:
        red.add(UNREADABLE)
    return red


#: `scripts/mc_size_by_evidence.py` arm BE's criteria, by the names its docstring's
#: pre-registration gives them ("B. ... GREEN iff (i) ..., (ii) ..., (iii) ..."; "E. ...")
_BE_CLAUSES = {"ok_over_2x_every_cell": "B(i)", "ok_null_capital": "B(ii)",
               "ok_low_t2_growth": "B(iii)", "ok_bound_E": "E"}


def _arms_json(out: str) -> Set[str]:
    """`scripts/mc_size_by_evidence.py`: the whole output is one JSON object, with one entry per
    arm (`A`, `BE`, `C`, `D`, `E_construction`), each carrying `ok`. A failing arm is its own
    name, except BE, whose failing criteria are named B(i), B(ii), B(iii) and E."""
    try:
        rep = json.loads(out[out.index("{"):out.rindex("}") + 1])
    except ValueError:
        return {UNREADABLE}
    arms = ("A", "BE", "C", "D", "E_construction")
    if not all(isinstance(rep.get(a), dict) and "ok" in rep[a] for a in arms):
        return {UNREADABLE}
    red: Set[str] = set()
    for a in arms:
        if rep[a]["ok"] is True:
            continue
        if a == "BE":
            sub = {_BE_CLAUSES[k] for k in _BE_CLAUSES if rep[a].get(k) is not True}
            red |= sub or {"BE"}
        else:
            red.add("E" if a == "E_construction" else a)
    if rep.get("verdict") == "RED" and not red:
        red.add(UNREADABLE)
    return red


def _f59_print(out: str) -> Set[str]:
    """`scripts/mc_f59_regime_proposals.py` (F65 / CL-203, R-CL203-1, addendum 1046): the header
    `F59 REGIME-THRESHOLD PROPOSALS — V`, one `name k/n RED` line per plant (a plant RED on fewer
    than all its seeds is `plant <name>`), `green twin inside the size band on q/n fixed seeds`
    (fewer than all is `twin`), the discrimination line (`discrimination` when its printed size is
    outside its printed band, its power is not rising in drift, or its strongest power is under
    90%), and `two runs byte-identical: B` (False is `identical`). The gate prints only its first
    seed's detail, so a clause is the whole check, never one side of it: the over-size side is
    pinned by `scripts/mc_f65_occasion_size.py`, as the ruling says."""
    v = re.search(r"^F59 REGIME-THRESHOLD PROPOSALS — (\w+)\s*$", out, re.M)
    plants = re.findall(r"^ {4}(\S+)\s+(\d+)/(\d+) RED\b", out, re.M)
    twin = re.search(r"^\s*green twin inside the size band on (\d+)/(\d+) fixed seeds", out, re.M)
    disc = re.search(r"^\s*discrimination \(power AT a controlled size\): size ([\d.]+)% inside "
                     r"\(([\d.]+), ([\d.]+)\); power ((?:\d+% / )*\d+%) — (rising in drift|NOT monotone)",
                     out, re.M)
    same = re.search(r"^\s*two runs byte-identical: (True|False)\s*$", out, re.M)
    if v is None or not plants or twin is None or disc is None or same is None:
        return {UNREADABLE}
    red = {f"plant {n}" for n, k, of in plants if int(k) != int(of) or int(of) == 0}
    if int(twin.group(1)) != int(twin.group(2)) or int(twin.group(2)) == 0:
        red.add("twin")
    size, lo, hi = float(disc.group(1)) / 100, float(disc.group(2)), float(disc.group(3))
    power = [float(p) / 100 for p in re.findall(r"(\d+)%", disc.group(4))]
    if not (lo <= size <= hi) or disc.group(5) != "rising in drift" or power[-1] < 0.90:
        red.add("discrimination")
    if same.group(1) != "True":
        red.add("identical")
    if v.group(1) == "RED" and not red:
        red.add(UNREADABLE)
    return red


#: `scripts/mc_f183_shadow_comparator.py`'s pre-registered rule (research/R-F183-shadow-comparator.md
#: section 7), re-stated so the reader can name WHICH of the ruled comparator's criteria failed
_F183_MATERIAL, _F183_NO_LOSS = 0.05, 0.02


def _f183_print(out: str) -> Set[str]:
    """`scripts/mc_f183_shadow_comparator.py` (F183 / CL-718; re-pointed 2cb9c7fc): `shipped-path
    ticks N, mismatches M` (`shipped mismatch` when M > 0 or N == 0), one `<seed> {...}` line per seed
    (`plant a` when any seed's `plant_a_red` is not True; for the RULED comparator d, `d measured`,
    `d depleting` or `d aligned` for each criterion it misses on any seed), `qualifying: [...]` and
    `RESULT V`. Only d is read: the gate goes GREEN on any qualifying comparator, and d is the one
    CL-718 ruled (ledger note 13089836), so another comparator's miss is never a clause of its own."""
    ship = re.search(r"^shipped-path ticks (\d+), mismatches (\d+)\s*$", out, re.M)
    seeds = re.findall(r"^-?\d+ (\{'plant_a_red'.*\})\s*$", out, re.M)
    qual = re.search(r"^qualifying: (\[.*\])\s*$", out, re.M)
    v = re.search(r"^RESULT (GREEN|RED)\b", out, re.M)
    if ship is None or not seeds or qual is None or v is None:
        return {UNREADABLE}
    red: Set[str] = set()
    if int(ship.group(1)) == 0 or int(ship.group(2)) != 0:
        red.add("shipped mismatch")
    for line in seeds:
        row = ast.literal_eval(line)
        if row.get("plant_a_red") is not True:
            red.add("plant a")
        d = row.get("d")
        if not isinstance(d, dict) or not {"measured_gain", "depleting_gain", "aligned_loss"} <= set(d):
            return {UNREADABLE}
        missed = set()
        if not d["measured_gain"] >= _F183_MATERIAL:
            missed.add("d measured")
        if not d["depleting_gain"] >= _F183_MATERIAL:
            missed.add("d depleting")
        if not d["aligned_loss"] <= _F183_NO_LOSS:
            missed.add("d aligned")
        if bool(missed) == (d.get("passes_rule") is True):
            return {UNREADABLE}          # the printed rule and its re-statement disagree
        red |= missed
    if v.group(1) == "RED" and not red:
        red.add(UNREADABLE)
    return red


_CL721_FAIL = {"G1 refused": "G1", "G2 kept": "G2", "G3 null": "G3", "plant did not read RED": "plant"}


def _cl721_print(out: str) -> Set[str]:
    """`scripts/mc_cl721_replay_gate.py` (F74 / CL-855): its last unindented line is `PASS` or
    `FAIL: seed N: <fail>; <fail> | seed M: ...`, each fail opening `G1 refused`, `G2 kept`, `G3 null` or
    `plant did not read RED`. A segment of any other shape reads UNREADABLE (fail-closed)."""
    last = re.findall(r"^(PASS|FAIL: .+)$", out, re.M)
    if not last:
        return {UNREADABLE}
    if last[-1] == "PASS":
        return set()
    red: Set[str] = set()
    for seg in last[-1][len("FAIL: "):].split(" | "):
        m = re.match(r"seed -?\d+: (.+)$", seg.strip())
        if m is None:
            return {UNREADABLE}
        for f in m.group(1).split("; "):
            hit = next((v for k, v in _CL721_FAIL.items() if f.startswith(k)), None)
            if hit is None:
                return {UNREADABLE}
            red.add(hit)
    return red or {UNREADABLE}


READERS: Dict[str, Callable[[str], Set[str]]] = {
    "cl721_print": _cl721_print,
    "f183_print": _f183_print,
    "f59_print": _f59_print,
    "seed_invariants": _seed_invariants,
    "twin_tally": _twin_tally,
    "arms_json": _arms_json,
}

# ------------------------------------------------------------------ THE list
#: gate -> its entry. Each is re-stated from the ruling that accepts it (R-CL474-1, addendum 1010).
ACCEPTED: Dict[str, AcceptedRed] = {
    # R-CL245-1 RATIFIED, addendum 981: RED on I3 alone
    "scripts/mc_cl245_weekly_cadence.py": AcceptedRed("R-CL245-1", 981, "2026-10-29",
                                                      frozenset({"I3"}), "twin_tally"),
    # R-CL410-1 RATIFIED, addendum 952: RED on I4b alone, the reader's resolution at a break
    "scripts/mc_cl410_series_clock.py": AcceptedRed("R-CL410-1", 952, "2026-10-28",
                                                    frozenset({"I4b"}), "seed_invariants"),
    # R-CL466-1, CL-466 RULED in addendum 1008: arms A and B (ii)/(iii) measure the ruled trade
    "scripts/mc_size_by_evidence.py": AcceptedRed("R-CL466-1", 1008, "2026-10-30",
                                                  frozenset({"A", "B(ii)", "B(iii)"}), "arms_json"),
    # R-CL203-1, CL-203 RULED in addendum 1046: the occasion under-fires on the bounded labeller since
    # F60 (twin 0.0% under the 1% floor, the uncorrected plant's corrected arm 0.0%, size 0.0% at the
    # power leg); F65's gate pins the over-size side; re-registering this gate is its own row (CL-516).
    # R-CL203-2, RULED in addendum 1058, extends it on the same grounds to the hindsight plant (no
    # proposal to score on seed 7) and names all four checks, so the entry carries 1058's id; every
    # check leaves the list only by CL-516's build
    "scripts/mc_f59_regime_proposals.py": AcceptedRed("R-CL203-2", 1058, "2026-11-03",
                                                      frozenset({"twin", "plant uncorrected",
                                                                 "discrimination", "plant hindsight"}),
                                                      "f59_print"),
    # R-F87-5, CL-295 RULED in addendum 1320 ("recommendation taken for f87-1,58,722,737-h1", the
    # assistant's note abc46336, recorded as R-F87-5 because R-F87-1 names rule E in 1209): RED on
    # d's aligned twin alone (loss 0.12-0.15 against NO_LOSS 0.02, the trade CL-718's "adopt d"
    # measured, 13089836); a shipped mismatch, a dead plant or a lost d gain still FAILS
    "scripts/mc_f183_shadow_comparator.py": AcceptedRed("R-F87-5", 1320, "2026-11-18",
                                                        frozenset({"d aligned"}), "f183_print"),
    # R-L02-1, RATIFIED under CL-721's ruling in addendum 1222 ("record first, then decide once the owed
    # simulations show it should"): the replay is RECORDING only. mc_cl721 is that owed simulation, and its
    # pre-registered G1 (refuse >= 0.5 of BELOW judge passes) read 0.462 on seed 7212 at fd59b078, so it does
    # not yet show the gate should decide: that RED is the ruled state, not a defect. G2, G3 or a dead plant
    # still FAILS. F74 / CL-855, session A6, 2026-11-19, a self-resolved PROVISIONAL under addendum 718
    # (amos-assistant: in force as built); the entry goes when a counted re-run reads G1 GREEN
    "scripts/mc_cl721_replay_gate.py": AcceptedRed("R-L02-1", 1222, "2026-11-19",
                                                   frozenset({"G1"}), "cl721_print"),
    # mc_cl415_sibling_identity (R-CL415-1, addendum 962, declared 2026-10-28) REMOVED 2026-10-29 by
    # session prod-07, by addendum 979's rule: GREEN again, alone on 77ae5af5's code (2113.5 s); the
    # L1 false alarm it accepted (AHCHY.US) is gone from the live leg, a state change, f1b5f554 the
    # only code commit. A RED on L1 again is re-listed by citing R-CL415-1.
}


def red_clauses(gate: str, out: str, accepted: Optional[Mapping[str, AcceptedRed]] = None) -> Optional[List[str]]:
    """The clauses `gate`'s output reads RED, by its entry's reader; None for a gate with no entry."""
    e = (ACCEPTED if accepted is None else accepted).get(gate)
    if e is None:
        return None
    try:
        return sorted(READERS[e.reader](out or ""))
    except Exception as exc:                 # noqa: BLE001 - a reader that raises reads nothing
        return [f"{UNREADABLE}: {type(exc).__name__}"]


def judge(gate: str, result: Optional[Mapping], accepted: Optional[Mapping[str, AcceptedRed]] = None
          ) -> Tuple[bool, str]:
    """(accepted, why) for one gate's run result (`release_gates.run_gates`' row)."""
    e = (ACCEPTED if accepted is None else accepted).get(gate)
    if e is None:
        return False, "no accepted-RED entry"
    verdict = (result or {}).get("verdict")
    if verdict != "RED":
        return False, f"{verdict}, and {e.ruling} accepts a RED only"
    red = (result or {}).get("red_clauses")
    if red is None:
        return False, f"its RED clauses were not read, so {e.ruling} cannot be applied"
    red = set(red)
    outside = sorted(red - e.clauses)
    if not red:
        return False, f"no RED clause was read, so {e.ruling} cannot be applied"
    if outside:
        return False, (f"RED on {', '.join(outside)}, outside the clauses {e.ruling} accepts "
                       f"({', '.join(sorted(e.clauses))})")
    return True, f"RED on {', '.join(sorted(red))}, accepted under {e.ruling} (addendum {e.addendum})"


def entries_view(accepted: Optional[Mapping[str, AcceptedRed]] = None) -> Dict[str, dict]:
    """The list as a record carries it: gate -> {ruling, addendum, clauses}."""
    return {g: {"ruling": e.ruling, "addendum": e.addendum, "clauses": sorted(e.clauses)}
            for g, e in sorted((ACCEPTED if accepted is None else accepted).items())}
