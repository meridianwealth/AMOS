"""What the forward stage must NOT run: ruled-void evidence, and unscreened passes.

F03 (CL-39 sub-ruling 2; CL-40's MXNZAR ruling; ledger addendum 665).

1. **VOID.** Hussain, *"void them"*, 2026-10-09: the MXNZAR.FOREX passes
   S-BG-7900 and S-BG-7903 (re-reads S-BG-17968 and S-BG-17971) *"are VOID as
   not evidence and leave the forward book"*. The ledger owed the act: *"no T1
   or loop_tester code path reads that store ... Appending an event would
   therefore stop nothing. The void needs a build that the forward book
   honours."* Measured 2026-10-12: both strategies still in
   `data/tester/registry.jsonl`, still read whole by `scripts/t0_parity_run.py`
   and `scripts/t1_paper_run.py`. The void list is ONE dated file,
   `config/void_evidence.yaml`, each entry carrying its ruling; the intake
   refuses to admit a voided id and both runners skip it.

2. **WAITING ON SCREENING.** Sub-ruling 2's testing column: a pass on an
   instrument screened NEEDS_LOOKTHROUGH, UNREVIEWED_ADMITTED or NO_RECORD is
   *"recorded as WAITING ON SCREENING and is not nominated. A screening request
   is filed to Hussain's task list (fix class I), so screening is spent first
   where an edge was found."* The intake holds such a pass (not admitted, not
   settled: it is re-asked every sweep and admitted the sweep the instrument
   reads PASS), and ONE request per instrument lands on
   `data/tester/screening_requests.jsonl`, which `reporting/owner_tasks.py`
   reads into the owner's task list beside the fix-class-I work orders.

The status says SCREENED, never compliant (G1-CERT). The eligibility registry
remains the deployment authority; nothing here admits anything to live.

DETERMINISM. No clock: every row carries the sweep's own date.
"""

from __future__ import annotations

import json
import os
from typing import Dict, Optional, Set
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: 3. **WAITS ON AVERAGED TRADING** (F12, CL-51 / CL-326, ruled in ledger
#: addendum 814; R-F12-B4 (a), self-resolved and provisional). A creation pass
#: whose judged object is the STATION — the family's averaged rule, a
#: fractional position — cannot be traded by the forward stage as built:
#: `scripts/t0_parity_run.py` hands every strategy `rs.GRIDS[family][1]` and
#: `t0_parity._rule_signals` reduces a position to `int(bool(pos))`. Admitting
#: it would forward-test a different object from the one creation passed. So
#: it is held — not admitted, not settled, re-asked every sweep — until the
#: forward stage trades an averaged position, which is its own fault row:
#: CL-348 (cluster F102-FORWARD-AVERAGED-TRADING).
#:
#: **Dated note, 2026-10-22 (F102, CL-348 built):** the forward stage now
#: trades the averaged position (`averaged_position`, `t1_paper.
#: step_paper_averaged`), so the blanket hold is RETIRED as this note said it
#: would be - a station pass is admitted carrying its judged object. What
#: remains of the hold is narrower and named: a station whose recorded member
#: set, bets or weighting the family grid can no longer reproduce
#: (`averaged_position.StationUnreproducible`) is still held under this name,
#: with the reason, because admitting it would trade another object.
AVERAGED_HOLD = "WAITS ON AVERAGED TRADING"
AVERAGED_HOLD_WHY = ("the pass judged the family's averaged rule (the "
                     "station); the forward stage trades one grid point as a "
                     "0/1 signal, so admitting it would test another object")

VOID_CONFIG = os.path.join("config", "void_evidence.yaml")
SCREENING_REQUESTS = os.path.join("data", "tester", "screening_requests.jsonl")


def voided(root: str = ".") -> Set[str]:
    """Every strategy id a ruling has voided. A missing file voids nothing;
    an entry without its ruling is refused, never read as a void."""
    return set(voided_on(root))


def voided_on(root: str = ".") -> Dict[str, str]:
    """{strategy_id: the day the ruling voided it} (the EARLIEST `ruled_on` when two
    entries name one id), from the same one parse `voided` reads, so a reader
    that must place a void in time (F168 / CL-892: the weekly trading headline
    measures past weeks) never parses the list a second time."""
    p = os.path.join(root, VOID_CONFIG)
    if not os.path.exists(p):
        return {}
    import yaml
    doc = yaml.safe_load(open(p, encoding="utf-8")) or {}
    out: Dict[str, str] = {}
    for e in doc.get("voided") or []:
        if not (e.get("ruling") and e.get("ruled_on")):
            raise ValueError(f"{VOID_CONFIG}: {e!r} carries no ruling")
        day = str(e["ruled_on"])[:10]
        for s in e.get("strategy_ids") or []:
            if str(s) not in out or day < out[str(s)]:
                out[str(s)] = day
    return out


_UNIVERSE: Dict[str, dict] = {}


def _universe(root: str) -> Dict[str, dict]:
    if _UNIVERSE.get(root) is not None:
        return _UNIVERSE[root]
    # R-CL244-5 (2026-10-17): the one merge, from the one path owner — the
    # machine-written files live under data/, the hand file under config/.
    from adaptive_apex.prospecting.universe_files import load_universe
    uni = load_universe(root)
    by_sym: Dict[str, dict] = {}
    for cls, members in (uni.get("classes") or uni).items():
        if isinstance(members, list):
            for m in members:
                if isinstance(m, dict) and m.get("symbol"):
                    by_sym.setdefault(str(m["symbol"]), dict(m, _class=cls))
    _UNIVERSE[root] = by_sym
    return by_sym


def screening_of(instrument: str, root: str = "."):
    from adaptive_apex.research import screening_stage as ss
    uni = _universe(root)
    spec = uni.get(instrument, {})
    return ss.resolve(instrument, spec,
                      register=ss.read_register(os.path.join(root, ss.REGISTER)),
                      research_only=spec.get("_class") == "research_only",
                      listings=uni.keys())                  # CL-1441


def file_request(*, instrument: str, status: str, strategy_id: str, on: str,
                 root: str = ".") -> bool:
    """One screening request per instrument (appended once; a second pass on
    the same instrument is named on the same request by the reader)."""
    p = os.path.join(root, SCREENING_REQUESTS)
    if os.path.exists(p):
        for line in _jsonl_rows.lines(open(p, encoding="utf-8")):
            try:
                if json.loads(line).get("instrument") == instrument:
                    return False
            except ValueError:
                continue
    from adaptive_apex.governance.locked_append import append_line
    append_line(p, json.dumps({
        "requested_on": on, "instrument": instrument, "status": status,
        "strategy_id": strategy_id, "fix_class": "I",
        "ask": (f"Screen {instrument}: a creation pass ({strategy_id}) is "
                f"WAITING ON SCREENING (status {status}); it is not nominated "
                "to paper until the instrument is screened"),
        "basis": "CL-39 sub-ruling 2, addendum 665"}, sort_keys=True))
    return True


def requests(root: str = ".") -> list:
    p = os.path.join(root, SCREENING_REQUESTS)
    if not os.path.exists(p):
        return []
    out = []
    for line in _jsonl_rows.lines(open(p, encoding="utf-8")):
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _members(row: dict) -> list:
    """Every instrument a strategy trades: its `instruments` members, else
    its one `instrument` (a basket is screened member by member)."""
    got = [str(m) for m in (row.get("instruments") or []) if m]
    one = str(row.get("instrument") or "")
    return got or ([one] if one else [])


def screening_held(rows, *, root: str = ".") -> Dict[str, str]:
    """F03 / CL-847: the ruled testing column applied to strategies ALREADY
    admitted. {strategy_id: why} for every row one of whose instruments reads
    a status that does not allow testing.

    Sub-ruling 2 (addendum 665) rules the TESTING column for "T1 paper, T2,
    live", not for the intake alone: *"NEEDS_LOOKTHROUGH | yes | held until
    screened"*, *"FAIL | no | never"*. `hold_reason` applies it before
    `admit`; until this function nothing applied it after, so a register
    downgrade (a ratification, e.g. CL-844's prepared quarantine) held NEW
    passes only. A forward runner leaves a held id out BY NAME, as it leaves
    a void id (`forward_registry`), and resumes it the sweep the register
    reads PASS: nothing is settled, retired or written here.

    The register is read ONCE per call (`instrument_screening.standing`, the
    one fold, CL-846); an unreadable register RAISES, so a runner never
    proceeds on a screening record it could not read."""
    from adaptive_apex.research import screening_stage as ss
    register = ss.read_register(os.path.join(root, ss.REGISTER))
    uni = _universe(root)
    out: Dict[str, str] = {}
    for row in rows:
        sid = str(row.get("strategy_id") or "")
        for m in _members(row):
            spec = uni.get(m, {})
            scr = ss.resolve(m, spec, register=register,
                             research_only=spec.get("_class") == "research_only",
                             listings=uni.keys())           # CL-1441
            if scr.testing_allowed:
                continue
            word = (f"{WAITING_ON_SCREENING_WORD} ({scr.status}, {scr.source})"
                    if scr.testing_held else f"screened {scr.status} — never tested")
            out[sid] = f"{sid}: {m} {word}; held after admission (CL-847)"
            break
    return out


WAITING_ON_SCREENING_WORD = "WAITING ON SCREENING"


def hold_reason(row: dict, *, root: str = ".", void: Optional[Set[str]] = None) -> Optional[str]:
    """Why a creation pass may not be admitted to the forward stage now."""
    sid = str(row.get("strategy_id") or "")
    if sid in (void if void is not None else voided(root)):
        return f"{sid}: VOID by ruling ({VOID_CONFIG}) — never admitted"
    obj = row.get("judged_object")
    if isinstance(obj, dict) and obj.get("kind") == "station":
        # F102 (CL-348): held only where the object cannot be reproduced.
        from adaptive_apex.testing.averaged_position import (
            StationUnreproducible, station_spec)
        try:
            station_spec(str(row.get("family") or ""), obj)
        except StationUnreproducible as exc:
            return (f"{sid}: {AVERAGED_HOLD} — the judged station cannot be "
                    f"reproduced: {exc}")
    # 4. F15 / CL-481 (R-CL481-1, self-resolved, provisional): a
    # single-name hold verdict whose instrument entered the universe
    # AFTER its holdout began was chosen on that holdout. It stands as a
    # record and is held here, before screening, so no screening
    # request is filed for a pass that could not be nominated anyway.
    from adaptive_apex.research import hold_selection as _hsel
    _why = _hsel.nomination_hold(row, root=root)
    if _why:
        return f"{sid}: {_why}"
    scr = screening_of(str(row.get("instrument") or ""), root)
    if scr.testing_held:
        return f"{sid}: WAITING ON SCREENING ({scr.status}, {scr.source})"
    if not scr.testing_allowed:
        return f"{sid}: screened {scr.status} — never tested"
    return None
