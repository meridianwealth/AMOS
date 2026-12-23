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


# ---- F74 / CL-958, R-CL958-1 (e+): the readers of the seven step-4 result gates the class admits.
# Each reads its gate's print as it stands (no gate changed to be read) and is fail-closed: a line of
# a shape it does not know, or a verdict its own clauses contradict, reads UNREADABLE.
def _verdict_agrees(green: bool, red: Set[str]) -> Set[str]:
    """A RED with no clause read, or a GREEN with one, is a print the reader does not understand."""
    if green == bool(red):
        return {UNREADABLE}
    return red


def _cl767_print(out: str) -> Set[str]:
    """`scripts/mc_cl767.py`: per `seed N`, one `H1 B  H1b B  H2 B  plants: H3 RED B  H4 RED B` line,
    then `VERDICT: CONFIRM O1` or `VERDICT: NOT CONFIRMED: read the hypotheses above`. A False
    hypothesis is its own name; a False plant is `plant H3` / `plant H4`."""
    seeds = re.findall(r"^seed \S+\s*$", out, re.M)
    hs = re.findall(r"^\s*H1 (True|False)\s+H1b (True|False)\s+H2 (True|False)\s+plants: "
                    r"H3 RED (True|False)\s+H4 RED (True|False)\s*$", out, re.M)
    v = re.search(r"^VERDICT: (CONFIRM O1|NOT CONFIRMED: read the hypotheses above)\s*$", out, re.M)
    if not seeds or len(hs) != len(seeds) or v is None:
        return {UNREADABLE}
    red: Set[str] = set()
    for row in hs:
        for name, val in zip(("H1", "H1b", "H2", "plant H3", "plant H4"), row):
            if val != "True":
                red.add(name)
    return _verdict_agrees(v.group(1) == "CONFIRM O1", red)


def _cl762_print(out: str) -> Set[str]:
    """`scripts/mc_cl762_delay_sweep.py`: per seed, `seed N: I1 G|R (...) | I2 G|R chosen ... | I3 G|R`,
    then `VERDICT GREEN|RED`. A RED invariant is its own name."""
    rows = re.findall(r"^seed \S+: I1 (GREEN|RED) .*\| I2 (GREEN|RED) .*\| I3 (GREEN|RED)\s*$", out, re.M)
    seeds = re.findall(r"^seed \S+:", out, re.M)
    v = re.search(r"^VERDICT (GREEN|RED)\s*$", out, re.M)
    if not rows or len(rows) != len(seeds) or v is None:
        return {UNREADABLE}
    red = {n for row in rows for n, s in zip(("I1", "I2", "I3"), row) if s != "GREEN"}
    return _verdict_agrees(v.group(1) == "GREEN", red)


#: `scripts/mc_cl742_disk_watch_redo.py`'s break invariants, the ones `holds` is computed over
_CL742_BREAK = ("I1", "I2", "I1F", "I5", "I7", "I8")


def _cl742_print(out: str) -> Set[str]:
    """`scripts/mc_cl742_disk_watch_redo.py` (options mode, as the release runs it): one `O4 I1=f/n ...
    lead {...}` line and `VERDICT (a) G|R: O4 holds the break invariants B; worse than O2 on I3o/I4o B;
    ...`. Each break invariant O4 fails is `O4 <inv>`; `worse` True is `worse than O2`. A printed
    `holds` that disagrees with the O4 line reads UNREADABLE."""
    o4 = re.search(r"^O4 (.*) lead ", out, re.M)
    v = re.search(r"^VERDICT \(a\) (GREEN|RED): O4 holds the break invariants (True|False); worse than O2 "
                  r"on I3o/I4o (True|False); options passing I3o and I4o: .+$", out, re.M)
    if o4 is None or v is None:
        return {UNREADABLE}
    cells = dict(re.findall(r"(\w+)=(\d+)/\d+", o4.group(1)))
    if not all(c in cells for c in _CL742_BREAK):
        return {UNREADABLE}
    red = {f"O4 {c}" for c in _CL742_BREAK if int(cells[c])}
    if (v.group(2) == "True") == bool(red):
        return {UNREADABLE}
    if v.group(3) == "True":
        red.add("worse than O2")
    return _verdict_agrees(v.group(1) == "GREEN", red)


def _cl743_print(out: str) -> Set[str]:
    """`scripts/mc_cl743_final_read.py` (run 1, as the release runs it): its last line is `GREEN` or
    `RED: <seg>; <seg>`, each segment `rule 1: a read is honest for A, B` (one clause per policy,
    `rule 1 <policy>`) or `rule 2: reproduction fails on seed N` (`rule 2`)."""
    last = re.findall(r"^(GREEN|RED: .+?)\s*$", out, re.M)
    if not last:
        return {UNREADABLE}
    if last[-1] == "GREEN":
        return set()
    red: Set[str] = set()
    for seg in last[-1][len("RED: "):].split("; "):
        if seg.startswith("rule 1: a read is honest for "):
            items = [x.strip() for x in seg[len("rule 1: a read is honest for "):].split(",")]
            if not all(items):
                return {UNREADABLE}
            red |= {f"rule 1 {x}" for x in items}
        elif re.fullmatch(r"rule 2: reproduction fails on seed -?\d+", seg):
            red.add("rule 2")
        else:
            return {UNREADABLE}
    return red or {UNREADABLE}


def _json_body(out: str) -> Optional[dict]:
    try:
        rep = json.loads(out[out.index("{"):out.rindex("}") + 1])
    except ValueError:
        return None
    return rep if isinstance(rep, dict) else None


def _cl917_print(out: str) -> Set[str]:
    """`scripts/mc_cl917_reused_symbols.py` and `_v2.py`: one JSON object whose `runs` each carry the
    booleans S1..S4, S5_plant_red, GATE_SOUND (= S5_plant_red) and PASS (= GATE_SOUND and S1..S4),
    then a last line `PASS` or `FAIL`. Every False boolean of a run other than the two derived ones is
    its own clause, a key the reader has never seen included; a derived one that disagrees with what
    it is derived from reads UNREADABLE."""
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    rep = _json_body(out)
    if not lines or lines[-1] not in ("PASS", "FAIL") or rep is None:
        return {UNREADABLE}
    runs = rep.get("runs")
    if not isinstance(runs, list) or not runs:
        return {UNREADABLE}
    red: Set[str] = set()
    for r in runs:
        need = ("S1", "S2", "S3", "S4", "S5_plant_red", "GATE_SOUND", "PASS")
        if not isinstance(r, dict) or not all(isinstance(r.get(k), bool) for k in need):
            return {UNREADABLE}
        if r["GATE_SOUND"] != r["S5_plant_red"] or \
                r["PASS"] != (r["GATE_SOUND"] and r["S1"] and r["S2"] and r["S3"] and r["S4"]):
            return {UNREADABLE}
        red |= {k for k, v in r.items() if isinstance(v, bool) and v is not True
                and k not in ("GATE_SOUND", "PASS")}
    if (lines[-1] == "PASS") != all(r["PASS"] for r in runs):
        return {UNREADABLE}
    return _verdict_agrees(lines[-1] == "PASS", red)


def _cl697_print(out: str) -> Set[str]:
    """`scripts/mc_cl697_fold_refit.py`: one JSON object carrying `G1_wfr_in_band`, `G2_h_in_band` and
    `verdict`. Each `G<n>_...` key that is not True is `G<n>`."""
    rep = _json_body(out)
    if rep is None or rep.get("verdict") not in ("GREEN", "RED"):
        return {UNREADABLE}
    gs = {k: v for k, v in rep.items() if re.match(r"G\d+_", k)}
    if not {"G1_wfr_in_band", "G2_h_in_band"} <= set(gs):
        return {UNREADABLE}
    red = {k.split("_", 1)[0] for k, v in gs.items() if v is not True}
    return _verdict_agrees(rep["verdict"] == "GREEN", red)


#: `scripts/mc_size_verdict.py`'s WHY lines, by the clause each names (F123 / CL-467, R-CL467-1)
_SIZE_VERDICT_CLAUSES = (("arm3 n=200 window_within_one_step", "arm3 n=200 within-one-step"),
                         ("arm3 n=30 window_inside_truth", "arm3 n=30 inside-truth"),
                         ("arm1 ", "arm1"), ("arm2 ", "arm2"), ("arm6 ", "arm6"))


def _size_verdict_print(out: str) -> Set[str]:
    """`scripts/mc_size_verdict.py` (F123 / CL-467, R-CL467-1, addendum 1011): `MC GREEN — ...` is no
    clause; `MC RED — ..., k arm(s):` is followed by k lines `  - <why>`, each read by the clause its
    words open with (arm 3 at n=200 is `arm3 n=200 within-one-step`, at n=30 `arm3 n=30 inside-truth`;
    arms 1, 2 and 6 by their arm). A WHY line it does not recognise, a count that disagrees with the
    lines printed, or no verdict line is a clause no entry accepts."""
    if re.search(r"^MC GREEN ", out, re.M):
        return set()
    m = re.search(r"^MC RED .*?(\d+) arm\(s\):\s*$", out, re.M)
    if m is None:
        return {UNREADABLE}
    lines = [l[4:] for l in out[m.end():].splitlines() if l.startswith("  - ")]
    if not lines or len(lines) != int(m.group(1)):
        return {UNREADABLE}
    red: Set[str] = set()
    for l in lines:
        hit = next((c for pre, c in _SIZE_VERDICT_CLAUSES if l.startswith(pre)), None)
        red.add(hit if hit is not None else UNREADABLE)
    return red


def _rcl1015_print(out: str) -> Set[str]:
    """`scripts/mc_rcl1015_1_record_check.py` (F233 / CL-1015, R-CL1015-1): per seed a line
    `seed N: D1 PASS, D2 FAIL, ...` and up to ten indented reasons `D3 n=.. flake=.. q=.. fg=.. KIND`. A FAILing
    Dk is its own clause, except that D3 reads `D3 at q=0` when every D3 reason that seed prints is a q = 0 cell
    (where R is today's hint exactly). A D3 FAIL with no D3 reason printed reads `D3` (fail-closed); no seed line
    reads UNREADABLE."""
    red: Set[str] = set()
    seeds = 0
    d3_qs: List[List[str]] = []          # one list per seed whose D3 FAILs: the q of each D3 reason it prints
    in_d3 = False
    for line in out.splitlines():
        m = re.match(r"seed -?\d+: ((?:D\d (?:PASS|FAIL)(?:, )?)+)\s*$", line)
        if m:
            seeds += 1
            fails = {k for k, v in re.findall(r"(D\d) (PASS|FAIL)", m.group(1)) if v == "FAIL"}
            red |= fails - {"D3"}
            in_d3 = "D3" in fails
            if in_d3:
                d3_qs.append([])
            continue
        m = re.match(r"\s+D3 .* q=(\S+) ", line)
        if m and in_d3:
            d3_qs[-1].append(m.group(1))
    if not seeds:
        return {UNREADABLE}
    if d3_qs:
        at_q0 = all(qs and all(q == "0.0" for q in qs) for qs in d3_qs)
        red.add("D3 at q=0" if at_q0 else "D3")
    if "VERDICT: RED" in out and not red:
        return {UNREADABLE}
    return red


def _f203_print(out: str) -> Set[str]:
    """`scripts/mc_f203_arch_readings.py` (F203 / CL-790, CL-794): one line `criteria {'E1': .., ...}`, a
    Python dict of every criterion and both plants, each True when it holds. Every False key is its own
    clause (a plant key is True when the plant read RED as required, so a False there is a plant that stopped
    firing). No criteria line, or one that does not parse to a dict of booleans, reads UNREADABLE."""
    import ast
    for line in out.splitlines():
        if line.startswith("criteria "):
            try:
                crit = ast.literal_eval(line[len("criteria "):].strip())
            except (ValueError, SyntaxError):
                return {UNREADABLE}
            if not isinstance(crit, dict) or not crit or not all(
                    isinstance(v, bool) for v in crit.values()):
                return {UNREADABLE}
            return {k for k, v in crit.items() if not v}
    return {UNREADABLE}


_RCL995_1_G = re.compile(r"^G1 (True|False)\s+G2 (True|False)\b.*?\bG3 (True|False)\s+G4 (True|False)\s*$", re.M)


def _rcl995_1_print(out: str) -> Set[str]:
    """`scripts/mc_r_cl995_1_misshape_excusal.py` (CL-1151, F35, session A2): one `G1 B  G2 B (...)  G3 B  G4 B`
    line, then `RED` or `GREEN`. A False criterion is its own name."""
    m = _RCL995_1_G.search(out)
    v = re.search(r"^(RED|GREEN)\s*$", out, re.M)
    if m is None or v is None:
        return {UNREADABLE}
    return {f"G{i}" for i, val in enumerate(m.groups(), start=1) if val != "True"}


_RCL1082_1_P = re.compile(r"^(P\d): items \[[^\]]*\] reported (True|False) \(want (True|False)\)\s*$", re.M)
_RCL1082_1_LIVE = re.compile(r"^live: must (.+?) present, mustnot (.+?) reported; membership unchanged by the finder "
                             r"(True|False)\s*$", re.M)


def _rcl1082_1_print(out: str) -> Set[str]:
    """`scripts/mc_r_cl1082_1_answered_later.py` (CL-1152, F35, session A2): one `Pn: items [...] reported B
    (want B)` line per plant, one `live: must X present, mustnot Y reported; membership unchanged by the finder B`
    line, then `RED` or the GREEN sentence. A plant whose reported differs from want is its own name (`P3`); any
    live miss is `live`."""
    ps = _RCL1082_1_P.findall(out)
    lv = _RCL1082_1_LIVE.search(out)
    v = re.search(r"^(RED|GREEN: .*)\s*$", out, re.M)
    if len(ps) != 5 or lv is None or v is None:
        return {UNREADABLE}
    red = {p for p, got, want in ps if got != want}
    if lv.group(1) != "all" or lv.group(2) != "none" or lv.group(3) != "True":
        red.add("live")
    return red


def _rcl1007_1_print(out: str) -> Set[str]:
    """`scripts/mc_r_cl1007_1_cue_and_dispositions.py` (CL-1451, F35, session A2): one criteria line beginning
    `C1 B`, each clause `Cn B` with its note after, then `RED` or the GREEN sentence. A False clause is its own name."""
    lines = [ln for ln in out.splitlines() if ln.startswith("C1 ")]
    v = re.search(r"^(RED|GREEN: .*)\s*$", out, re.M)
    if not lines or v is None:
        return {UNREADABLE}
    pairs = re.findall(r"\b(C\d'?) (True|False)\b", lines[-1])
    if not pairs:
        return {UNREADABLE}
    return {c for c, val in pairs if val != "True"}


def _rcl616_7_tracker_json(out: str) -> Set[str]:
    """`scripts/mc_rcl616_7_tracker.py` and `_v2.py` (F149 / CL-1153, session A13): one JSON object whose criteria
    K1..K6 are each an object carrying `"pass"`, and a top-level `"verdict"`. A criterion with `"pass": false` is
    its own name; a `"pass"` that is not a bool, no criterion at all, or a verdict that disagrees is unreadable."""
    rep = _json_body(out)
    if rep is None:
        return {UNREADABLE}
    crit: Dict[str, object] = {}

    def walk(o: object) -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                if re.fullmatch(r"K\d+", str(k)) and isinstance(v, dict) and "pass" in v:
                    crit[str(k)] = v["pass"]
                else:
                    walk(v)
    walk(rep)
    if not crit or any(not isinstance(v, bool) for v in crit.values()) or rep.get("verdict") not in ("RED", "GREEN"):
        return {UNREADABLE}
    return _verdict_agrees(rep["verdict"] == "GREEN", {k for k, v in crit.items() if v is False})


#: `scripts/mc_f85_four_steps.py`'s EXIT_KEYS, as its pre-registration 092d78a0 names them: the criteria that set
#: its exit. P-C3 and Q-C2 are "(reading)" criteria, recorded whichever way they fall, and never a clause here
_F85_EXIT = {"P": ("P-C1", "P-C2", "P-RED", "P-GREEN"), "Q": ("Q-C1", "Q-C3", "Q-RED", "Q-GREEN")}


def _f85_four_steps_json(out: str) -> Set[str]:
    """`scripts/mc_f85_four_steps.py` (F85, session A14, gate ee70a192): one JSON object with `exit`, `reproduces`
    and `runs` {seed: {"P": {"criteria": {...}}, "Q": {"criteria": {...}}}}. Each exit criterion False on any seed
    is its own name; `reproduces` False is `reproduction`. No seed, a missing exit criterion, a non-bool, or an
    `exit` that disagrees with the clauses read is unreadable (fail-closed)."""
    rep = _json_body(out)
    if rep is None or not isinstance(rep.get("runs"), dict) or not rep["runs"]:
        return {UNREADABLE}
    if not isinstance(rep.get("reproduces"), bool) or rep.get("exit") not in (0, 1):
        return {UNREADABLE}
    red: Set[str] = set() if rep["reproduces"] else {"reproduction"}
    for run in rep["runs"].values():
        for part, keys in _F85_EXIT.items():
            crit = ((run or {}).get(part) or {}).get("criteria") if isinstance(run, dict) else None
            if not isinstance(crit, dict) or any(not isinstance(crit.get(k), bool) for k in keys):
                return {UNREADABLE}
            red |= {k for k in keys if crit[k] is False}
    return _verdict_agrees(rep["exit"] == 0, red)


# ---- F118 / CL-1094 (session A4, 2026-12-21): the readers of five more step-4 result gates R-CL958-1's class
# admits (research/R-CL1094-never-green-gates.md). Each reads its gate's print as it stands and is fail-closed.
def _cl1006_print(out: str) -> Set[str]:
    """`scripts/mc_cl1006_calibration_bytes.py`: six `  OK   <name>` / `  FAIL <name>` lines, then
    `CL1006 GATE GREEN|RED: N of 6 invariants hold; ...`. A FAIL line is its own name. Not exactly six
    invariant lines, or an N that disagrees with them, is unreadable."""
    lines = re.findall(r"^  (OK|FAIL) {1,3}(I\d\w*)\s*$", out, re.M)
    v = re.search(r"^CL1006 GATE (GREEN|RED): (\d) of 6 invariants hold;", out, re.M)
    if len(lines) != 6 or v is None or int(v.group(2)) != sum(s == "OK" for s, _ in lines):
        return {UNREADABLE}
    return _verdict_agrees(v.group(1) == "GREEN", {n for s, n in lines if s == "FAIL"})


def _cl910_seed_json(out: str, seeds: int = 2) -> Set[str]:
    """`scripts/mc_cl910_fresh_step4.py` and `scripts/mc_cl910_registration_options.py` without a plant: one
    JSON line per seed, `{"seed": N, "plant": null, "invariants": {...}, ...}`, then `PASS` or `FAIL`. An
    invariant that is not `true` (null included, as the gate counts it) is its own name. A planted run, a seed
    count other than the gate's two fixed seeds, or a non-dict invariants block is unreadable."""
    rows = []
    for line in out.splitlines():
        if line.startswith('{"seed"'):
            try:
                rows.append(json.loads(line))
            except ValueError:
                return {UNREADABLE}
    last = re.findall(r"^(PASS|FAIL)\s*$", out, re.M)
    if len(rows) != seeds or not last or any(r.get("plant") is not None or not isinstance(r.get("invariants"), dict)
                                             or not r["invariants"] for r in rows):
        return {UNREADABLE}
    red = {k for r in rows for k, val in r["invariants"].items() if val is not True}
    return _verdict_agrees(last[-1] == "PASS", red)


def _cl955_print(out: str) -> Set[str]:
    """`scripts/mc_cl955_turnover_basis.py`: `VERDICT GREEN|RED|VOID {criteria} plants [b, b, b]`. A False
    criterion is its own name; a plant that did not fire is `plant N` (1-based). VOID, or a criteria block that is
    not all bools, is unreadable."""
    m = re.findall(r"^VERDICT (GREEN|RED|VOID) (\{.*\}) plants (\[.*\])\s*$", out, re.M)
    if len(m) != 1 or m[0][0] == "VOID":
        return {UNREADABLE}
    try:
        crit, plants = ast.literal_eval(m[0][1]), ast.literal_eval(m[0][2])
    except (ValueError, SyntaxError):
        return {UNREADABLE}
    if not isinstance(crit, dict) or not crit or not all(isinstance(x, bool) for x in crit.values()) \
            or not isinstance(plants, list) or not plants:
        return {UNREADABLE}
    red = {k for k, x in crit.items() if x is False} | {f"plant {i}" for i, p in enumerate(plants, 1) if p is not True}
    return _verdict_agrees(m[0][0] == "GREEN", red)


def _cl973_1_json(out: str) -> Set[str]:
    """`scripts/mc_cl973_1_extent.py`: the run's JSON record, then `PASS|RED: record <path>`. J1-J3 `holds`
    False is its own name; a plant whose `fails_as_required` is not True is `plant <NAME>`. An early refusal
    (`RED: ...` with no record), a missing J, or a verdict the clauses contradict is unreadable."""
    rep = _json_body(out)
    if rep is None or not all(isinstance((rep.get(j) or {}).get("holds"), bool) for j in ("J1", "J2", "J3")) \
            or not isinstance(rep.get("plants"), dict) or not rep["plants"] or rep.get("verdict") not in ("PASS", "RED"):
        return {UNREADABLE}
    red = {j for j in ("J1", "J2", "J3") if rep[j]["holds"] is False}
    red |= {f"plant {k}" for k, p in rep["plants"].items() if not (isinstance(p, dict) and p.get("fails_as_required") is True)}
    return _verdict_agrees(rep["verdict"] == "PASS", red)


READERS: Dict[str, Callable[[str], Set[str]]] = {
    "cl1006_print": _cl1006_print,
    "cl910_seed_json": _cl910_seed_json,
    "cl955_print": _cl955_print,
    "cl973_1_json": _cl973_1_json,
    "f85_four_steps_json": _f85_four_steps_json,
    "rcl616_7_tracker_json": _rcl616_7_tracker_json,
    "rcl1007_1_print": _rcl1007_1_print,
    "rcl995_1_print": _rcl995_1_print,
    "rcl1082_1_print": _rcl1082_1_print,
    "f203_print": _f203_print,
    "size_verdict_print": _size_verdict_print,
    "cl697_print": _cl697_print,
    "cl742_print": _cl742_print,
    "cl743_print": _cl743_print,
    "cl762_print": _cl762_print,
    "cl767_print": _cl767_print,
    "cl917_print": _cl917_print,
    "rcl1015_print": _rcl1015_print,
    "cl721_print": _cl721_print,
    "f183_print": _f183_print,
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
    # (scripts/mc_f59_regime_proposals.py left this list on 2026-12-03, F130 / CL-516, session A4: R-CL516-1
    # RATIFIED in addendum 1542 item 8 re-registered the gate (build 4abfcd5d, GREEN on the live labeller)
    # and moved R-CL203-2's entry (addendum 1058) and its reader _f59_print out with it; a RED F59 run
    # now FAILS as any unlisted gate does)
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
    # R-CL467-1, CL-467 RULED in addendum 1011: arm 2's exact zero repaired (built 0df636be, F123, session
    # A2); arm 3's 0.95 within-one-step bar at n=200 STANDS, its 0.881 the measured conservatism of B',
    # and that one clause is accepted RED. Arms 1, 2, 6 and arm 3 at n=30 still FAIL
    "scripts/mc_size_verdict.py": AcceptedRed("R-CL467-1", 1011, "2026-12-02",
                                              frozenset({"arm3 n=200 within-one-step"}), "size_verdict_print"),
    # R-CL1015-1, CL-1015 RULED by Hussain in addendum 1527 ("recommendation taken"; F233, session A5): option R
    # kept as built at c5d305d9. Its pre-registered gate reads RED on D2 (R does not reach always-narrowing S on
    # short or quiet windows: the ruled trade) and on D3 in the q = 0 cells only, where R is today's hint exactly.
    # D1, D4, or a D3 reason at q > 0 still FAILS
    "scripts/mc_rcl1015_1_record_check.py": AcceptedRed("R-CL1015-1", 1527, "2026-12-02",
                                                        frozenset({"D2", "D3 at q=0"}), "rcl1015_print"),
    # R-CL790-1, CL-790 RATIFIED in addendum 1542 item 2 (F203, session A2, 2026-12-03; PROVISIONAL as an entry,
    # self-resolved under addendum 718 and routed to amos-assistant with its break-test). E1 pre-registered
    # "exactly 25 cells above D5 on the shipped resolver": a measurement of the gap the ruled build CLOSED,
    # and since that build it reads 0, which is the build's own proof, not a fault. E2, E3, B1-B3, X1 or
    # either plant going RED still FAILS
    "scripts/mc_f203_arch_readings.py": AcceptedRed("R-CL790-1", 1542, "2026-12-03",
                                                    frozenset({"E1"}), "f203_print"),
    # R-CL1153-1, F149 / CL-1153 (session A13, 2026-12-14): PROVISIONAL, self-resolved under addendum 718 on the
    # READY note research/R-CL1153-1274-f149-held-asks.md (option A'). R-CL616-7 is RULED (addendum 1630, the
    # tracker kept and "mode changed to block"), its build standing on v3's GREEN; v1 and v2 are its superseded
    # step-4 results, replaying a hash-pinned store prefix, and read exactly these clauses RED. CL-616 stays OPEN
    # on its other sub-asks, so R-CL958-1's class cannot carry them. Any other criterion RED still FAILS
    # *(Dated note, 2026-12-23, F118 / CL-1218, session A4:)* the two entries this comment introduced
    # (mc_rcl616_7_tracker.py {K5} and mc_rcl616_7_tracker_v2.py {K1, K4, K5}, R-CL616-7, addendum 1630) are
    # REMOVED: R-CL1153-1 was RULED by Hussain in addendum 1863 as option D, "retire the old checks", with A' only
    # "meanwhile", and both gates are now on `gate_retirement.RETIRED`, which takes them out of every selection.
    # One list may not accept what another retires (`gate_retirement.refusals`). The reader stays in READERS.
    # R-CL797-1, F85 / CL-797 RULED by Hussain in addendum 1612 ("recommendation taken for 1"; entry by session A14,
    # 2026-12-21, curing F219's close red F219-20261120T140358Z-330). The ruled recommendation stands on this gate's
    # Part Q result (research/R-F85-four-steps-CL286-3-CL797-1.md section 4.4, results c11bc198): Q-GREEN fails on
    # both seeds (a delayed record placed by 15 min still reads a FLAT day as shaped at 0.08 to 0.16), so absence 1
    # is a REALTIME record. Recorded, not repaired (R3). CL-797 stays OPEN by that ruling, so R-CL958-1's class
    # cannot carry it. Part P is R-CL286-3's, NOT ruled: any P clause, Q-C1, Q-C3, Q-RED or a failed reproduction
    # still FAILS
    "scripts/mc_f85_four_steps.py": AcceptedRed("R-CL797-1", 1612, "2026-12-21",
                                                frozenset({"Q-GREEN"}), "f85_four_steps_json"),
    # mc_cl415_sibling_identity (R-CL415-1, addendum 962, declared 2026-10-28) REMOVED 2026-10-29 by
    # session prod-07, by addendum 979's rule: GREEN again, alone on 77ae5af5's code (2113.5 s); the
    # L1 false alarm it accepted (AHCHY.US) is gone from the live leg, a state change, f1b5f554 the
    # only code commit. A RED on L1 again is re-listed by citing R-CL415-1.
}


# ------------------------------------------------------------------ the class entries (R-CL958-1 (e+))
#: F74 / CL-958, session A6, 2026-12-02: PROVISIONAL R-CL958-1 under Hussain's 2026-12-01 standing rule
#: (ledger 0766b79b: a ruling never parks a build; only the live act waits). The ask
#: (research/R-CL958-1-step4-gates-as-release-gates-four-steps.md section 5.1): a step-4 result gate whose
#: row is RULED or CLOSED may be entered here by engineering, its clauses exactly those its RECORDED
#: results run read RED, citing the row's settling addendum; blob-pinned replays and gates on OPEN rows
#: are never eligible. The live act is putting them in force, and that waits on the ruling:
#: `CLASS_RULING_ADDENDUM` is None until the committed ledger records R-CL958-1 RULED, and while it is
#: None no class entry is in ACCEPTED, so the release and the close read exactly as before.
CLASS_RULING = "R-CL958-1"
CLASS_DECLARED = "2026-12-02"
#: the addendum that records R-CL958-1 RULED; set it (one literal) only when that addendum is committed
#: F120, session A6, 2026-12-03: RATIFIED by Hussain in ledger addendum 1542 (item 16, "the 20 that have
#: gon through th four stp methods are all ratified"), so the class entries are in force from here.
CLASS_RULING_ADDENDUM: Optional[int] = 1542
#: the row states a class entry may stand on (an OPEN row's gate is never eligible)
CLASS_SETTLED = frozenset({"FIXED", "CLOSED", "RULED", "RATIFIED"})


@dataclass(frozen=True)
class ClassEntry:
    row: str                       #: the register row the gate's four steps belong to
    settled: str                   #: its state, one of CLASS_SETTLED, read in the vault register 2026-12-02
    row_addendum: int              #: the ledger addendum recording that state
    record: str                    #: the recorded results run (repo path) the clauses are read from
    clauses: FrozenSet[str]        #: exactly the clauses that recorded run reads RED
    reader: str                    #: the reader of this gate's output, in `READERS`


CLASS_ENTRIES: Dict[str, ClassEntry] = {
    # CL-742 FIXED, addendum 1280: O4's one break invariant RED is I5 (2 of 30 worlds), worse False
    "scripts/mc_cl742_disk_watch_redo.py": ClassEntry(
        "CL-742", "FIXED", 1280, "artifacts/mc_cl742_disk_watch_redo/gate_options_20261113_717_182_20261117.json",
        frozenset({"O4 I5"}), "cl742_print"),
    # CL-762 FIXED, addendum 1335: the recorded run read I2 alone (I1 0 of 1500 dials None). Since 3cb57456
    # (curve only, 2026-11-19) every dial is None by design and today's run reads I1 too: outside the set,
    # so it still FAILS and names I1 for its owner. That is the rule working, not a gap in the entry.
    "scripts/mc_cl762_delay_sweep.py": ClassEntry(
        "CL-762", "FIXED", 1335, "artifacts/mc_cl762_delay_sweep.json", frozenset({"I2"}), "cl762_print"),
    # CL-767 FIXED, addendum 1315: H1b and H2 False on all four seeds, both plants RED
    "scripts/mc_cl767.py": ClassEntry(
        "CL-767", "FIXED", 1315, "research/R-CL767-gate/mc_cl767_run1_b4963cf0.log",
        frozenset({"H1b", "H2"}), "cl767_print"),
    # CL-743 CLOSED, addendum 1329 (R-CL743-1 RULED (A)): rule 1 on eight policies, one clause each
    "scripts/mc_cl743_final_read.py": ClassEntry(
        "CL-743", "CLOSED", 1329, "artifacts/mc_cl743_final_read/run_2026-11-19.json",
        frozenset(f"rule 1 {p}" for p in (
            "build_method P-O3", "build_method P-O4", "build_method P-RB", "handoff_check P-RB",
            "log_fault P-O3", "log_fault P-O4", "log_fault P-RB", "record_ruling P-RB")), "cl743_print"),
    # CL-917 R-CL917-1 RATIFIED, addendum 1396: the plant S5 (option C) does not read RED; S1..S4 hold
    "scripts/mc_cl917_reused_symbols.py": ClassEntry(
        "CL-917", "RATIFIED", 1396, "artifacts/mc_cl917_reused_symbols_fixed.json",
        frozenset({"S5_plant_red"}), "cl917_print"),
    "scripts/mc_cl917_reused_symbols_v2.py": ClassEntry(
        "CL-917", "RATIFIED", 1396, "artifacts/mc_cl917_reused_symbols_v2_fixed.json",
        frozenset({"S5_plant_red"}), "cl917_print"),
    # CL-697 RULED ("yes with two conditions"), built as ruled in addendum 1249 with this gate: G1 and G2
    # out of band. Today's run reads G2 alone (null reached_judge 1673 -> 1225, a code move between
    # 8e499361 and a9014685^, not a9014685): inside the set, so accepted; the move is reported, not hidden.
    "scripts/mc_cl697_fold_refit.py": ClassEntry(
        "CL-697", "RULED", 1249, "artifacts/mc_cl697_fold_refit.json", frozenset({"G1", "G2"}), "cl697_print"),
    # CL-1151 (F35, session A2, 2026-12-11): CL-995 FIXED, addendum 1646 (A'' built on run 2's GREEN). Run 1, the
    # pre-registered step-4 result whose oracle could not see a bare pipe, read RED on G1 alone (fc785e70)
    "scripts/mc_r_cl995_1_misshape_excusal.py": ClassEntry(
        "CL-995", "FIXED", 1646, "research/f35_runs/mc_r_cl995_1_run.txt", frozenset({"G1"}), "rcl995_1_print"),
    # CL-1152 (F35, session A2, 2026-12-11): CL-1082 FIXED, addendum 1754 (C' built on run 2's GREEN). Run 1 read RED
    # on P3 alone (f8626d70): its own finder missed the id-less partial in the next `;` segment
    "scripts/mc_r_cl1082_1_answered_later.py": ClassEntry(
        "CL-1082", "FIXED", 1754, "research/f35_runs/mc_r_cl1082_1_run.txt", frozenset({"P3"}), "rcl1082_1_print"),
    # CL-1451 (F35, session A2, 2026-12-11): CL-1007 FIXED, addendum 1646 (D' built on run 2's GREEN). Run 1 read RED
    # on C4 alone (1c092a01, its malformed plant); pinned to its pre-registration ledger (R-CL1451-1 A') it reads C4 again
    "scripts/mc_r_cl1007_1_cue_and_dispositions.py": ClassEntry(
        "CL-1007", "FIXED", 1646, "research/f35_runs/mc_r_cl1007_1_run.txt", frozenset({"C4"}), "rcl1007_1_print"),
    # F118 / CL-1094 (session A4, 2026-12-21; research/R-CL1094-never-green-gates.md): five of CL-1094's 27
    # never-GREEN gates are step-4 result gates on settled rows; each read today exactly its record's clauses.
    # CL-1006 FIXED, addendum 1484 (built b7a0daec; R-CL1006-1 RATIFIED in addendum 1542 item 15): I2 and I6 FAIL
    "scripts/mc_cl1006_calibration_bytes.py": ClassEntry(
        "CL-1006", "FIXED", 1484, "artifacts/cl1006_calibration_bytes_2026-11-30/result.json",
        frozenset({"I2_CS_fail_on_every_rule_move", "I6_revision_moves_figure_by_observed_order"}), "cl1006_print"),
    # CL-910 FIXED, addendum 1441 (R-CL99-1..5 RULED under 1422): J3 at 0.0988 against 0.10 on seed 1910
    "scripts/mc_cl910_fresh_step4.py": ClassEntry(
        "CL-910", "FIXED", 1441, "artifacts/cl910_fresh/gate_fixed_seeds.json",
        frozenset({"J3_c6_label_carries_information"}), "cl910_seed_json"),
    # CL-910 FIXED, addendum 1441: the first note's step 4, I1 and I7 FAIL on both seeds (it led to the fresh four steps)
    "scripts/mc_cl910_registration_options.py": ClassEntry(
        "CL-910", "FIXED", 1441, "artifacts/cl910_options/gate_fixed_seeds.json",
        frozenset({"I1_5b_kN_closes_the_book", "I7_bonferroni_z_rejects_true_edges"}), "cl910_seed_json"),
    # CL-955 FIXED, addendum 1617 (R-CL955-1 RULED in 1609): C1 and C2 FAIL, every plant fired
    "scripts/mc_cl955_turnover_basis.py": ClassEntry(
        "CL-955", "FIXED", 1617, "artifacts/mc_cl955_turnover_basis.json", frozenset({"C1", "C2"}), "cl955_print"),
    # CL-973 FIXED, addendum 1447 (built f782c9ab; R-CL973-1 RULED (a) in addendum 1585): J2 FAILS (E1 ratio 1.43
    # against 2.0), plants all fail as required
    "scripts/mc_cl973_1_extent.py": ClassEntry(
        "CL-973", "FIXED", 1447, "research/cl973_1/gate_run_2902255142.json", frozenset({"J2"}), "cl973_1_json"),
}


def class_entries(ruling_addendum: Optional[int] = None) -> Dict[str, AcceptedRed]:
    """The class entries as AcceptedRed, under R-CL958-1 recorded in `ruling_addendum` (default
    `CLASS_RULING_ADDENDUM`); empty while that is None. An entry on a row not in CLASS_SETTLED is
    never returned."""
    n = CLASS_RULING_ADDENDUM if ruling_addendum is None else ruling_addendum
    if n is None:
        return {}
    return {g: AcceptedRed(CLASS_RULING, n, CLASS_DECLARED, e.clauses, e.reader)
            for g, e in CLASS_ENTRIES.items() if e.settled in CLASS_SETTLED and g not in _HAND}


#: the entries written by hand above, each under its own ruling. A class entry never replaces one. Read
#: BEFORE the class entries join ACCEPTED: filtering on ACCEPTED itself emptied every later call once the
#: literal was set (F120, 2026-12-03).
_HAND = frozenset(ACCEPTED)
ACCEPTED.update(class_entries())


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
