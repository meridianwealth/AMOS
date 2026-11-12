"""C5 / C6 (charter build order, 2026-09-19): the crews' health probes and
the crew narrative, projected from the crews' OWN ledgers.

Read side only (reporting/ is an observer prefix): nothing here writes,
and nothing here reads a clock — every stamp is the row's own field.

* ``probes(root)`` folds the nightly harness receipts PER CREW, per lens,
  for the ledger's newest ``run_on`` only, with the health estate's own
  fold rule (``component_score``: minimum across lenses — Breck et al.
  2017, the ML Test Score) applied a second time across the crew's
  components. A RED anywhere in a crew turns that lens ``dn``; a lens
  with only SKIPPED receipts is ``ng`` (not graded), never ``ok``. This is
  the mechanism B-013 lacked: a tick that CAN go red.
* ``posts(root)`` carries one post per crew — the newest row of that
  crew's ledger, its words from the row's own fields and its stamp
  VERBATIM from the row's own stamp field. Nothing ages it on the page;
  a stale loop shows a stale date, which is the signal the literal hid
  (B-027).

Research: charter ``research/R-C5C6-crew.md``.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

from adaptive_apex.health import CHECKERS
from adaptive_apex.health.ledger import (CheckReceipt, LedgerMisuse, component_score,
                                         receipt_from_row)
from adaptive_apex.health.question_bank import COMPONENTS
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: Crew -> the spec's loop label (question_bank.components[n].loop). The
#: page's CREW table is the same partition under its own names: Look /
#: prospecting, Make / creation, Prove / testing, Health / safeguards.
#: HE takes the CROSS-CUTTING components (shared truth layer, two-lane
#: cadence, the harness itself) — the fixture had no HE row at all.
CREW_LOOP: Dict[str, str] = {
    "LO": "PROSPECTING LOOP",
    "MA": "CREATION LOOP",
    "PR": "TESTING LOOP",
    "HE": "CROSS-CUTTING",
}

#: Band -> the page's probe state. Bands are component_score's: 0 = RED /
#: ERROR (or not graded, which is handled apart), 1-2 = AMBER, 3-4 = GREEN.
#: ``ng`` is a lens with no graded receipt on the crew that day.
STATE_OK, STATE_WATCH, STATE_DOWN, STATE_NOT_GRADED = "ok", "wa", "dn", "ng"

#: How much of a receipt's own sentence the probe words carry (a priori —
#: a tile title, not a report; the receipt itself is in the ledger).
DETAIL_CHARS = 140

HARNESS_LEDGER = "data/health/harness_ledger.jsonl"


def crew_components() -> Dict[str, List[int]]:
    """Component numbers per crew, from the spec's own loop field."""
    out: Dict[str, List[int]] = {k: [] for k in CREW_LOOP}
    by_loop = {v: k for k, v in CREW_LOOP.items()}
    for no, (_label, loop) in sorted(COMPONENTS.items()):
        crew = by_loop.get(loop)
        if crew is not None:
            out[crew].append(no)
    return out


def _read_rows(path: str) -> Optional[list]:
    """None = absent/unreadable store; [] = present but empty."""
    if not os.path.exists(path):
        return None
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        return None
    return out


def _tail_rows(path: str, n: int = 40, window: int = 400_000) -> Optional[list]:
    """The newest rows of a large ledger without reading it all. None =
    absent. Reads the last ``window`` bytes and drops the first (possibly
    partial) line when the file is longer than the window."""
    if not os.path.exists(path):
        return None
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            if size > window:
                fh.seek(size - window)
                fh.readline()
            raw = fh.read().decode("utf-8", errors="replace")
    except OSError:
        return None
    rows = []
    for line in _jsonl_rows.lines(raw.splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows[-n:]


def _read_json(path: str) -> Optional[dict]:
    try:
        with open(path, encoding="utf-8") as fh:
            obj = json.load(fh)
        return obj if isinstance(obj, dict) else None
    except (OSError, ValueError):
        return None


# --------------------------------------------------------------------------
# C5 — probes
# --------------------------------------------------------------------------

def _receipts(rows: list) -> List[CheckReceipt]:
    # F107 / CL-372: through the ledger's one reader. `CheckReceipt(**r)`
    # raised on any key a newer writer added, and this loop swallowed it, so
    # every such row vanished from the crew page in silence. A row carrying
    # every required field is now read whatever else it carries.
    out = []
    for r in rows:
        try:
            out.append(receipt_from_row(r)[0])
        except (LedgerMisuse, TypeError, ValueError):  # malformed: skipped, never invented
            continue
    return out


def fold_probes(receipts: List[CheckReceipt]) -> Optional[dict]:
    """Fold receipts per crew per lens for the NEWEST run_on only.

    Returns ``{"day", "crews": {crew: [[lens, state, words], ...]}}`` or
    None when there are no receipts at all. A crew with no receipt on the
    graded day carries one row: ``["all lenses", "ng", ...]``.
    """
    if not receipts:
        return None
    day = max(r.run_on for r in receipts)
    todays = [r for r in receipts if r.run_on == day]
    by_comp: Dict[int, List[CheckReceipt]] = {}
    for r in todays:
        by_comp.setdefault(r.component_no, []).append(r)
    comps = crew_components()
    crews: Dict[str, list] = {}
    components: Dict[str, list] = {}
    for crew, nos in comps.items():
        rows = []
        for lens in CHECKERS:
            bands: Dict[int, int] = {}
            skipped_only = 0
            for no in nos:
                rs = by_comp.get(no, [])
                if not any(r.checker == lens for r in rs):
                    continue
                band = component_score(rs, graded_checkers=(lens,))
                b = band["per_checker"].get(lens)
                if b is None:
                    skipped_only += 1
                else:
                    bands[no] = b
            if not bands and not skipped_only:
                continue          # the lens did not touch this crew that day
            total = len(bands) + skipped_only
            if not bands:
                rows.append([lens.lower(), STATE_NOT_GRADED,
                             f"{lens.lower()}: {skipped_only} of {len(nos)} "
                             f"components examined on {day}, every receipt "
                             "SKIPPED — not graded, which is not fine"])
                continue
            worst_no = min(bands, key=lambda k: (bands[k], k))
            worst = bands[worst_no]
            state = (STATE_OK if worst >= 3
                     else STATE_WATCH if worst >= 1 else STATE_DOWN)
            label = COMPONENTS[worst_no][0]
            if state == STATE_OK:
                words = (f"{lens.lower()}: {len(bands)} of {len(nos)} "
                         f"components GREEN on {day}"
                         + (f"; {skipped_only} skipped" if skipped_only else ""))
            else:
                bad = [r for r in by_comp[worst_no]
                       if r.checker == lens and r.outcome in ("RED", "ERROR", "AMBER")]
                bad.sort(key=lambda r: (0 if r.outcome in ("RED", "ERROR") else 1,
                                        r.question_id))
                sentence = (bad[0].detail if bad else "")[:DETAIL_CHARS]
                worst_word = bad[0].outcome if bad else "AMBER"
                words = (f"{lens.lower()}: {len(bands)} of {len(nos)} components "
                         f"graded on {day} ({total - len(bands)} skipped); worst "
                         f"{label} — {worst_word}: {sentence}")
            rows.append([lens.lower(), state, words])
        if not rows:
            rows.append(["all lenses", STATE_NOT_GRADED,
                         f"no receipt for any of this crew's {len(nos)} "
                         f"components on {day} — not graded"])
        crews[crew] = rows
        # C2: the crew's report cards — one row per spec component, the
        # estate's own word (component_score) on the graded day, the
        # failing lens named; a component with no receipt reads not graded.
        cards = []
        for no in nos:
            sc = component_score(by_comp.get(no, []))
            cards.append([no, COMPONENTS[no][0], sc["word"],
                          sc["failing_checker"],
                          len([r for r in by_comp.get(no, []) if r.outcome != "SKIPPED"])])
        components[crew] = cards
    return {"day": day, "crews": crews, "components": components,
            "note": ("folded per lens as the minimum across the crew's "
                     "components of the per-component minimum (the health "
                     "estate's own rule); the newest run day only")}


def probes(root: str) -> Optional[dict]:
    rows = _read_rows(os.path.join(root, HARNESS_LEDGER))
    if rows is None:
        return None
    return fold_probes(_receipts(rows))


# --------------------------------------------------------------------------
# C6 — posts
# --------------------------------------------------------------------------

FABRIC = "data/prospecting/fabric_ledger.jsonl"
BG_PASSES = "data/loop_state/bg_passes.jsonl"
BG_FAILURES = "data/loop_state/bg_failures.jsonl"
TESTER_PROGRESS = "data/tester/loop_progress.jsonl"
ASSURANCE_REPORT = "data/health/full_assurance_report.json"

FINDINGS_CHARS = 220


def _post_look(root: str) -> Optional[dict]:
    rows = _tail_rows(os.path.join(root, FABRIC), n=1)
    if not rows:
        return None
    r = rows[-1]
    findings = str(r.get("findings") or "").strip()
    tx = f"{r.get('event', '?')} · {findings[:FINDINGS_CHARS]}" if findings \
        else f"{r.get('event', '?')} — the row carries no findings sentence"
    return {"w": "LO", "t": str(r.get("occurred_at") or r.get("recorded_on") or "undated"),
            "tx": tx,
            "why": (f"the newest fabric-ledger row, entry {r.get('entry_id')}, "
                    f"stage {r.get('stage')}; the stamp is the row's own occurred_at"),
            "src": FABRIC}


def _post_make(root: str) -> Optional[dict]:
    cands = []
    for path in (BG_PASSES, BG_FAILURES):
        rows = _tail_rows(os.path.join(root, path), n=1)
        if rows:
            cands.append((str(rows[-1].get("run_on") or ""), path, rows[-1]))
    if not cands:
        return None
    stamp, path, r = max(cands, key=lambda c: c[0])
    doors = r.get("g1_doors") or {}
    failed = [d for d, s in doors.items() if s == "FAILED"]
    cannot = [d for d, s in doors.items() if s == "CANNOT_EVALUATE"]
    tx = (f"{r.get('strategy_id')} ({r.get('family')} on {r.get('instrument')} "
          f"{r.get('interval')}): G1 {r.get('g1_state')}"
          + (f"; doors failed: {', '.join(failed)}" if failed else "")
          + (f"; cannot evaluate: {', '.join(cannot)}" if cannot else "")
          + f"; final pass {'yes' if r.get('final_pass') else 'no'}")
    return {"w": "MA", "t": stamp or "undated", "tx": tx,
            "why": (f"the newest judged row, batch {r.get('batch_id')} in "
                    f"{os.path.basename(path)}; the stamp is the row's own run_on"),
            "src": path}


def _post_prove(root: str) -> Optional[dict]:
    rows = _tail_rows(os.path.join(root, TESTER_PROGRESS), n=1)
    if not rows:
        return None
    r = rows[-1]
    intake = r.get("intake") or {}
    n = lambda k: len(intake.get(k) or []) if isinstance(intake.get(k), list) else 0
    tx = (f"cycle {r.get('cycle_on')}: intake admitted {n('admitted')}, halted "
          f"{n('halted')}, duplicates {n('duplicates_surfaced')}; stations T0 rc "
          f"{r.get('t0_rc')} · T1 rc {r.get('t1_rc')} · T2 rc {r.get('t2_rc')} "
          "(rc 0 is a clean station run)")
    return {"w": "PR", "t": str(r.get("cycle_on") or "undated"), "tx": tx,
            "why": ("the newest tester progress row; the stamp is the row's own "
                    "cycle_on (a day — the ledger records no finer stamp)"),
            "src": TESTER_PROGRESS}


def _post_health(root: str) -> Optional[dict]:
    rep = _read_json(os.path.join(root, ASSURANCE_REPORT))
    if not rep:
        return None
    day = str(rep.get("run_on") or "undated")
    words = rep.get("checker_words") or {}
    line = ", ".join(f"{k.lower().replace('_', ' ')} {v}" for k, v in sorted(words.items()))
    worst = ""
    rows = _read_rows(os.path.join(root, HARNESS_LEDGER)) or []
    reds = [r for r in rows if r.get("run_on") == day and r.get("outcome") == "RED"]
    if reds:
        r = reds[-1]
        worst = (f"; newest RED: {r.get('component_label')} / {r.get('checker')} — "
                 f"{str(r.get('detail') or '')[:DETAIL_CHARS]}")
    return {"w": "HE", "t": day,
            "tx": f"nightly assurance {day}: {line or 'no checker words'}{worst}",
            "why": ("the full assurance report's own checker words and the "
                    "day's newest RED receipt from the harness ledger; the "
                    "stamp is the report's run_on"),
            "src": ASSURANCE_REPORT}


def posts(root: str) -> dict:
    """One post per crew from its own ledger; crews with no ledger are
    listed under ``absent`` so the page can say so, never fill in."""
    out, absent = [], []
    for crew, fn in (("LO", _post_look), ("MA", _post_make),
                     ("PR", _post_prove), ("HE", _post_health)):
        p = fn(root)
        if p is None:
            absent.append(crew)
        else:
            out.append(p)
    return {"posts": out, "absent": absent,
            "note": ("one post per crew, the newest row of that crew's own "
                     "ledger; the stamp is the row's, printed verbatim, never "
                     "a relative age")}
