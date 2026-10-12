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

VOID_CONFIG = os.path.join("config", "void_evidence.yaml")
SCREENING_REQUESTS = os.path.join("data", "tester", "screening_requests.jsonl")


def voided(root: str = ".") -> Set[str]:
    """Every strategy id a ruling has voided. A missing file voids nothing;
    an entry without its ruling is refused, never read as a void."""
    p = os.path.join(root, VOID_CONFIG)
    if not os.path.exists(p):
        return set()
    import yaml
    doc = yaml.safe_load(open(p, encoding="utf-8")) or {}
    out = set()
    for e in doc.get("voided") or []:
        if not (e.get("ruling") and e.get("ruled_on")):
            raise ValueError(f"{VOID_CONFIG}: {e!r} carries no ruling")
        out.update(str(s) for s in e.get("strategy_ids") or [])
    return out


_UNIVERSE: Dict[str, dict] = {}


def _universe(root: str) -> Dict[str, dict]:
    if _UNIVERSE.get(root) is not None:
        return _UNIVERSE[root]
    import yaml
    from adaptive_apex.prospecting.creation_universe_sync import merge_universes
    ld = lambda n: yaml.safe_load(open(os.path.join(root, "config", n), encoding="utf-8"))
    uni = merge_universes(merge_universes(ld("instrument_universe.yaml"),
                                          ld("instrument_universe_synced.yaml")),
                          ld("instrument_universe_discovered.yaml"))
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
    spec = _universe(root).get(instrument, {})
    return ss.resolve(instrument, spec,
                      register=ss.read_register(os.path.join(root, ss.REGISTER)),
                      research_only=spec.get("_class") == "research_only")


def file_request(*, instrument: str, status: str, strategy_id: str, on: str,
                 root: str = ".") -> bool:
    """One screening request per instrument (appended once; a second pass on
    the same instrument is named on the same request by the reader)."""
    p = os.path.join(root, SCREENING_REQUESTS)
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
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
    for line in open(p, encoding="utf-8"):
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def hold_reason(row: dict, *, root: str = ".", void: Optional[Set[str]] = None) -> Optional[str]:
    """Why a creation pass may not be admitted to the forward stage now."""
    sid = str(row.get("strategy_id") or "")
    if sid in (void if void is not None else voided(root)):
        return f"{sid}: VOID by ruling ({VOID_CONFIG}) — never admitted"
    scr = screening_of(str(row.get("instrument") or ""), root)
    if scr.testing_held:
        return f"{sid}: WAITING ON SCREENING ({scr.status}, {scr.source})"
    if not scr.testing_allowed:
        return f"{sid}: screened {scr.status} — never tested"
    return None
