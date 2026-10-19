"""Order retirement — how a health work order comes to be CLOSED, and how a
closed condition comes back (F86: CL-291, CL-293, CL-294, CL-296).

THE GAP, NAMED BEFORE THE BUILD (R3). Measured 2026-10-16 (addendum 766) and
re-measured 2026-10-19 on HEAD e49d264:

  * CL-291 — of 161 live orders, 0 carry a key to the register row or fault
    that would fix them, so a row's DONE cannot retire an order and a DONE
    whose condition still fires is never named. What ran in the gap's
    absence: `fix_loop.checker_step` closed a row on three GREEN run days,
    "no proof on record", whatever the register said.
  * CL-293 — the close pass iterated fix-loop ROWS only, and a row opens only
    on a FIRING night; 17 OPEN orders went quiet before the loop began
    (2026-10-06) and could never close.
  * CL-294 — `work_orders.group_by_origin` minted `WO-{finding run_on}-{n}`
    with `n` restarting at 1 per call, so a later run re-minted an existing
    id onto a different condition; 10 live fix-loop rows now carry a
    `meta.order_id` that names another condition, and on 2026-10-18 the row
    `FX-F-MECH-GROUNDED-HC.row.future` closed `WO-2026-10-10-0003`, which is
    `H32.fabric.stage3_filling`'s order — FIRING the next night with no live
    order.
  * CL-296 — the inlet cut orders only from findings whose stable id was not
    yet on record, so a condition that returned after any close never became
    work: 4 of 19 CLOSED conditions had fired after their close by
    2026-10-19 and none had an order.

WHAT THIS MODULE DOES, AND WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE

  1. THE KEY IS DECLARED, NEVER INFERRED (R-F86-1). `id_registry.
     CONDITION_FAULTS` maps a `fix_loop.condition_key` to the CL ids that
     describe it, written by the session that logs or folds the fault. A
     name match (33 of 40 textual hits on 2026-10-16 were the string CAP.G8
     inside CL-108's prose) is printed by `tools/order_keys.py` as a
     CANDIDATE for a person and is never joined (Bird et al. 2009: links
     inferred from text are a biased sample; refusing to infer is the
     honest floor, coverage is forward-only).
  2. DONE IS TWO FACTS (R-F86-3): the CL's register row reads
     BUILT-AND-VERIFIED in `done_index` (a commit touching a named file,
     content surviving) AND the CL's own Status does not DECLARE OPEN. One
     row can fold several CLs and leave one open (CL-29 under
     CR-SELECTION-SHADOW).
  3. THE DETECTOR DECIDES, through the real `fix_loop.detector_days` and
     `is_quiet`. A run day equal to `done_on` counts as BEFORE the fix
     (R-F86-4: the nightly runs at 02:35, the commit lands later that day).
     Classes, in precedence: UNKEYED, FALSE_DONE (a fire after done_on),
     RETIRE_WITH_PROOF (quiet, every quiet day after done_on),
     DONE_UNCONFIRMED (done, neither), QUIET_UNMARKED (not done, quiet),
     OPEN_WORK.
  4. FALSE_DONE SUPPRESSES THE QUIET CLOSE (R-F86-7). The register says
     fixed on a date and the detector fired after it: two owners in
     contradiction (R4 clause a). The queue carries it, AMBER on
     `HC.fixloop.retirement`, until the register is repaired — re-dated
     (RETIRE follows) or the CL reopened (I54's close follows). Zimmermann,
     Nagappan, Guo & Murphy 2012 name the shape: fixes "verified in the
     wrong branch", "the fix was made without being able to fully verify
     it" — a close is not a verification.
  5. RETIRE_WITH_PROOF closes the order with the CL, row and commit in
     `closed_by`, and the fix-loop row's `closed` event carries the same
     `proof`, so the fold reads CLOSED rather than CLOSED_WITHOUT_PROOF: the
     register track is a proof route beside the agent's `proved`.
  6. THE ORPHAN (R-F86-2, CL-293): I54's own rule, offered to an OPEN order
     with no LIVE row — absent, or closed for an earlier instance. Nothing
     about the rule changes: three measured GREEN run days, a SKIPPED night
     is not quiet. This is not an inactivity close (Khatoonabadi et al.
     2023 on the Stale bot: closing on silence costs contributors); it is a
     close on three positive measurements, and the register-side staleness
     is named (QUIET_UNMARKED), never swallowed.
  7. THE ID (R-F86-5, CL-294): `WO-{filing night}-{sha1(condition)[:8]}`.
     Unique per (night, condition) with no counter to restart (Codd 1970: a
     key identifies one tuple, and every reader here — `latest_orders`, the
     fix loop, the closure chain — assumed it did). The filing night, not
     the finding's first-seen date: a re-raised condition is cut from its
     OLD finding row, whose `run_on` would reproduce the CLOSED order's id.
  8. THE ROW CLOSES BY CONDITION (R-F86-6, CL-294's live effect): a row's
     identity is its condition (`fix_loop.row_id`), so the close resolves
     the live order(s) by that identity and never by the `meta.order_id`
     it was opened from.
  9. THE RE-RAISE (R-F86-8, CL-296): a CLOSED condition found again is
     re-raised by `receipt_findings.mechanical_findings` ITSELF over the
     receipts AFTER `closed_on` — RED/ERROR at once, AMBER on
     AMBER_PERSISTENCE_DAYS distinct run days, the authority gate's
     effective word where the nightly has one — never by a second statistic
     (Western Electric 1956 / NIST: run rules read the points after the
     change; pre-close points are not borrowed). A CAPABILITY finding, whose
     own inlet files at once, re-raises when it is found again after the
     close. The new order carries `reraised_from`. `closed_on` is a field on
     every CLOSED row from this build; older rows are read through
     `closed_by` ("fix loop YYYY-MM-DD"); a close with no date cannot be
     re-raised on AMBER and is NAMED (R4 clause c).

WHAT IS NOT CHANGED: QUIET_DAYS, `is_quiet`, `detector_days`, the open pass,
`admit_one_per_condition`, the closure chain, and the register — no tool
writes it (HC-39d). I54's close stands for every UNKEYED and QUIET_UNMARKED
order; whether a QUIET_UNMARKED order should instead stay open is R-F86-A,
Hussain's, raised in addendum 766 and carried here as provisional.

DETERMINISM: `run_on` threaded; git is read through `done_index` only when a
key exists; no clock.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .fix_loop import QUIET_DAYS, condition_key, is_quiet

UNKEYED = "UNKEYED"
FALSE_DONE = "FALSE_DONE"
RETIRE_WITH_PROOF = "RETIRE_WITH_PROOF"
DONE_UNCONFIRMED = "DONE_UNCONFIRMED"
QUIET_UNMARKED = "QUIET_UNMARKED"
OPEN_WORK = "OPEN_WORK"
CLASSES = (UNKEYED, FALSE_DONE, RETIRE_WITH_PROOF, DONE_UNCONFIRMED, QUIET_UNMARKED, OPEN_WORK)

QUESTION = "HC.fixloop.retirement"

_CLOSED_BY_DATE = re.compile(r"fix loop (\d{4}-\d{2}-\d{2})")


@dataclass(frozen=True)
class ClDone:
    """What the register says about one CL: DONE only on both facts (R-F86-3)."""
    done: bool
    done_on: Optional[str]
    row: Optional[str]
    commit: Optional[str]
    why: str


@dataclass
class RegisterView:
    """The register as the checker reads it tonight: declared keys and, for
    every keyed CL, its verdict. `source` says where it came from — the live
    vault, a planted view, or why it is empty — so a tally of UNKEYED
    orders never reads as a reading of the register when nothing was read."""
    keys: Dict[str, Tuple[str, ...]]
    cl_done: Dict[str, ClDone]
    source: str = "planted"

    def cls_for(self, condition: str) -> Tuple[str, ...]:
        return tuple(self.keys.get(condition) or ())


EMPTY_VIEW = RegisterView(keys={}, cl_done={}, source="no keys declared (CONDITION_FAULTS is empty)")


# --------------------------------------------------------------------------
# the register, read
# --------------------------------------------------------------------------

def load_register_view(vault=None, ledger: Optional[str] = None) -> RegisterView:
    """Read `CONDITION_FAULTS`, and for each keyed CL its row's `done_index`
    verdict and its own declared Status. Git is read only for keyed rows;
    with no key declared nothing is read and the view says so."""
    from adaptive_apex.governance.id_registry import (
        CL_DISPOSITION, CONDITION_FAULTS, FOLDED_DONE, FOLDED_HERE, FOLDED_STRUCK, build_index,
        vault_present)
    keys = {k: tuple(v) for k, v in CONDITION_FAULTS.items()}
    if not keys:
        return EMPTY_VIEW
    if not vault_present(vault):
        return RegisterView(keys, {}, "vault absent: every keyed CL reads not DONE")
    from adaptive_apex.governance.citation_check import ledger_text
    from adaptive_apex.governance.done_index import (
        BUILT_AND_VERIFIED, _clear_caches, declared_state, verify_item)
    _clear_caches()
    text = ledger if ledger is not None else ledger_text()
    index = build_index(vault)
    by_q = {i.qualified: i for i in index.issuances}
    out: Dict[str, ClDone] = {}
    for cls in keys.values():
        for cl in cls:
            if cl in out:
                continue
            local = cl.replace("CL-", "")
            cl_iss = by_q.get(cl)
            try:
                status = (cl_iss.cell("Status") if cl_iss is not None and cl_iss.cells else "") or ""
            except Exception:                      # noqa: BLE001 — a mis-shaped row (CL-107) declares nothing
                status = ""
            declared = declared_state(status)
            rows = CL_DISPOSITION.get(local)
            if rows is None or rows in (FOLDED_HERE, FOLDED_STRUCK, FOLDED_DONE):
                out[cl] = ClDone(False, None, rows, None,
                                 "no register row to verify" if rows is None else
                                 f"disposition {rows}: no row to verify against git")
                continue
            verdicts = []
            for row in rows.split():
                r_iss = by_q.get(row)
                if r_iss is None or not r_iss.cells:
                    verdicts.append(None)
                    continue
                verdicts.append(verify_item(r_iss, text))
            if any(v is None for v in verdicts):
                out[cl] = ClDone(False, None, rows, None, f"row {rows} not found in the register")
                continue
            built = all(v.state == BUILT_AND_VERIFIED for v in verdicts)
            if not built:
                out[cl] = ClDone(False, None, rows, None,
                                 "; ".join(f"{v.item} {v.state}" for v in verdicts))
                continue
            if declared == "OPEN" or not declared:
                out[cl] = ClDone(False, None, rows, verdicts[-1].commit,
                                 f"row {rows} is BUILT-AND-VERIFIED but the CL's own Status declares "
                                 f"{declared or 'nothing'} (R-F86-3)")
                continue
            dated = [v.claimed_on for v in verdicts if v.claimed_on]
            out[cl] = ClDone(True, max(dated) if dated else None, rows, verdicts[-1].commit,
                             f"row {rows} BUILT-AND-VERIFIED ({verdicts[-1].basis}); CL declares {declared}")
    return RegisterView(keys, out, "live vault")


# --------------------------------------------------------------------------
# the classes
# --------------------------------------------------------------------------

def classify(condition: str, days: Dict[str, str], view: RegisterView) -> Tuple[str, dict]:
    """One order's class from its condition's detector days and the register
    view. A pure read: same inputs, same answer."""
    cls = view.cls_for(condition)
    quiet = is_quiet(days)
    if not cls:
        return UNKEYED, {"cls": ()}
    dones = [view.cl_done.get(c) or ClDone(False, None, None, None, "not in the view") for c in cls]
    if all(d.done for d in dones):
        done_on = max((d.done_on or "") for d in dones)
        if not done_on:
            return DONE_UNCONFIRMED, {"cls": cls, "done_on": None,
                                      "why": "DONE with no date: nothing to compare the detector against"}
        fired = sorted(k for k, v in days.items() if k > done_on and v == "FIRING")   # R-F86-4
        if fired:
            return FALSE_DONE, {"cls": cls, "done_on": done_on, "fired": fired}
        last = sorted(days)[-QUIET_DAYS:]
        if quiet and all(k > done_on for k in last):
            return RETIRE_WITH_PROOF, {"cls": cls, "done_on": done_on,
                                       "rows": tuple(d.row for d in dones),
                                       "commits": tuple(d.commit for d in dones)}
        return DONE_UNCONFIRMED, {"cls": cls, "done_on": done_on,
                                  "why": "quiet days not all after done_on, or the last days UNMEASURED"}
    return (QUIET_UNMARKED if quiet else OPEN_WORK), {
        "cls": cls, "not_done": tuple(f"{c}: {d.why}" for c, d in zip(cls, dones) if not d.done)}


def proof_text(info: dict) -> str:
    return (f"register: {', '.join(info['cls'])} DONE {info['done_on']} on row(s) "
            f"{', '.join(r or '?' for r in info['rows'])}, commit(s) "
            f"{', '.join(c or '?' for c in info['commits'])}")


# --------------------------------------------------------------------------
# the id (CL-294)
# --------------------------------------------------------------------------

def order_id_for(filed_on: str, finding_ids: Sequence[str]) -> str:
    """`WO-{filing night}-{sha1 of the condition}[:8]`. The date stays for a
    reader; the suffix is the condition itself, so no counter can restart
    and no two conditions share an id. The regex every reader already uses,
    `WO-(\\d{4}-\\d{2}-\\d{2})`, still matches."""
    cond = "|".join(sorted(condition_key(str(f)) for f in finding_ids))
    return f"WO-{filed_on}-{hashlib.sha1(cond.encode('utf-8')).hexdigest()[:8]}"


# --------------------------------------------------------------------------
# the close date, and the re-raise (CL-296)
# --------------------------------------------------------------------------

def closed_on_of(order: dict, chain_row: Optional[dict] = None) -> Optional[str]:
    """The night an order closed: the `closed_on` field (every close from
    this build), else the date inside `closed_by` ("fix loop YYYY-MM-DD"),
    else the closure chain's own CLOSED history row, else None — named,
    never guessed."""
    if order.get("closed_on"):
        return str(order["closed_on"])
    m = _CLOSED_BY_DATE.search(str(order.get("closed_by") or ""))
    if m:
        return m.group(1)
    for h in reversed(list((chain_row or {}).get("history") or [])):
        if h.get("to") == "CLOSED" and h.get("run_on"):
            return str(h["run_on"])
    return None


def _orders_of(condition: str, orders: Dict[str, dict]) -> List[dict]:
    out = []
    for o in orders.values():
        fids = o.get("finding_ids") or []
        if fids and condition_key(sorted(fids)[0]) == condition:
            out.append(o)
    return out


def reraise_candidates(found: Sequence, known: Iterable[str], orders: Dict[str, dict],
                       history: Sequence, tonight: Sequence, run_on: str,
                       effective: Optional[Dict[str, dict]] = None,
                       chain: Optional[Dict[str, dict]] = None) -> List[Tuple[object, str, str]]:
    """Which of tonight's KNOWN findings are owed a new order: their
    condition has no live order, its newest order is CLOSED, and the
    condition has returned since — by the mechanical inlet's own rule over
    post-close receipts, or by reappearance for a CAPABILITY finding.

    Returns (finding, the closed order's id, why) per re-raise."""
    from .work_orders import LIVE_STATUSES
    from .receipt_findings import finding_id_for, mechanical_findings
    known = set(known)
    chain = chain or {}
    out: List[Tuple[object, str, str]] = []
    for f in found:
        if f.finding_id not in known:
            continue
        cond = condition_key(f.finding_id)
        mine = _orders_of(cond, orders)
        if any(o.get("status") in LIVE_STATUSES for o in mine):
            continue                                   # a live order absorbs it (F55)
        closed = [o for o in mine if o.get("status") == "CLOSED"]
        if not closed:
            continue                                   # never had an order of its own; not this fold's
        prev = sorted(closed, key=lambda o: (closed_on_of(o, chain.get(o["order_id"])) or "", o["order_id"]))[-1]
        closed_on = closed_on_of(prev, chain.get(prev["order_id"]))
        if getattr(f, "lens", None) == "CAPABILITY":
            if closed_on is None or str(f.run_on) > closed_on or run_on > closed_on:
                out.append((f, prev["order_id"],
                            f"CAPABILITY finding found again on {run_on} after the close on {closed_on or 'an undated close'}"))
            continue

        def _mine(r) -> bool:
            fid = getattr(r, "finding_id", None)
            if fid and condition_key(fid) == cond:
                return True
            return finding_id_for(r) == f.finding_id

        post = [r for r in history if _mine(r) and closed_on is not None and closed_on < r.run_on <= run_on]
        night = [r for r in tonight if _mine(r) and r.run_on == run_on]
        if not night:
            continue
        filed, _tally = mechanical_findings(night, post, effective=effective)
        if any(x.finding_id == f.finding_id for x in filed):
            out.append((f, prev["order_id"],
                        f"returned after the close on {closed_on or 'an undated close'}: "
                        f"{_tally.get('red_filed', 0)} RED, {_tally.get('amber_filed', 0)} AMBER filed over "
                        f"{len(post) + len(night)} post-close receipt(s)"
                        + ("" if closed_on else " (undated close: only an at-once outcome can re-raise)")))
    return out
