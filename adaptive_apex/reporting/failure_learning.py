"""C9 (charter build order, 2026-09-19; B-060 item 2): what each loop DID
with its failures, from the loops' OWN records — never a hand-typed row.

THE GAP, NAMED (R3). Failure records exist in five stores and response
mechanisms exist with records of their own (the hunt allocator's depleted
arms and focus, the fabric's shadow promotions and frontier, the judge's
family-fade block, the forward router's lesson routes and `resolved`
flags, the health estate's work orders and H33 escalation, the tier
budget's phase boundary). Nothing joined a failure to the response its
mechanism made and to a measured effect; the two keys that answered "what
changed" (`remedy`, `effects`) are curated literals in the emitter.

WHAT THIS PROJECTION DOES. One line per mechanism: `failed` (the failure
count read from the store), `response` (the mechanism's OWN record of what
it did), `effect` (measured from a store field, or named as waiting), and a
STATUS that is a word, not a grade:

  learned        a response is on record AND its effect is measured
  recorded_only  the failure is recorded; no response or no closure on record
  waiting        the mechanism's next act has a named date or precondition

An absent store yields NO line — its key goes under `absent`. Nothing here
writes, and nothing reads a clock: the only dates are the stores' own.
"""
from __future__ import annotations

import json
import os
from collections import Counter
from typing import Dict, List, Optional

from adaptive_apex.prospecting.phase_calendar import phase_of, phase_started_on
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

STATUSES = ("learned", "recorded_only", "waiting")
#: Looks below which a zero-find arm is not yet called fruitless (a priori:
#: the exploration term alone spends ~1,000 looks before depletion tells).
FRUITLESS_LOOKS = 1000


def _jsonl(path: str) -> Optional[List[dict]]:
    if not os.path.exists(path):
        return None
    out: List[dict] = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(r, dict):
                    out.append(r)
    except OSError:
        return None
    return out


def _json(path: str):
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


def _line(loop, crew, key, failed, response, effect, status, src, on=None):
    assert status in STATUSES
    return {"loop": loop, "crew": crew, "key": key, "failed": failed,
            "response": response, "effect": effect, "status": status,
            "src": src, "on": on}


# --------------------------------------------------------------- the lines
def allocator_line(plans: Optional[List[dict]]) -> Optional[dict]:
    """The hunt allocator: fruitless arms depleted and out of focus; the
    effect is finds per look on the focus arms against the shadow slice."""
    plans = [p for p in (plans or []) if p.get("kind") == "plan"]
    if not plans:
        return None
    p = plans[-1]
    arms = p.get("arms") or {}
    focus = [a for a in (p.get("focus") or []) if a in arms]
    shadow = [a for a in ((p.get("shadow") or {}).get("arms") or []) if a in arms]
    fruitless = sorted(
        [a for a, v in arms.items()
         if int((v or {}).get("finds") or 0) == 0
         and int((v or {}).get("looks") or 0) >= FRUITLESS_LOOKS],
        key=lambda a: -int(arms[a].get("looks") or 0))
    ff = sum(int(arms[a].get("finds") or 0) for a in focus)
    fl = sum(int(arms[a].get("looks") or 0) for a in focus)
    sf = sum(int(arms[a].get("finds") or 0) for a in shadow)
    sl = sum(int(arms[a].get("looks") or 0) for a in shadow)
    top = fruitless[0] if fruitless else None
    failed = (f"{len(fruitless)} arm(s) with {FRUITLESS_LOOKS}+ looks and no find"
              + (f" (most looked: {top}, {int(arms[top]['looks']):,} looks, "
                 f"index {float(arms[top].get('index') or 0):.4f})" if top else ""))
    in_focus = [a for a in fruitless if a in focus]
    response = (f"their index is depleted by fruitless looks (SW-UCB, the plan's "
                f"own index_basis) and {'none' if not in_focus else len(in_focus)} "
                f"of them sit in focus; focus = {', '.join(focus) or 'none'}; a "
                f"{(p.get('shadow') or {}).get('slice', '?')} shadow slice keeps "
                f"exploring the rest (P-R5)")
    if ff > 0 or sf > 0:
        effect = (f"finds per look: focus {ff}/{fl:,} vs shadow {sf}/{sl:,} on plan "
                  f"{p.get('run_on')} — the redirected budget is where the finds are"
                  if (fl and (ff / fl) > (sf / sl if sl else 0)) else
                  f"finds per look: focus {ff}/{fl:,} vs shadow {sf}/{sl:,} — the "
                  "shadow is not beaten")
        status = "learned"
    else:
        effect = (f"no find on either arm yet ({fl:,} focus looks, {sl:,} shadow "
                  "looks) — the redirection cannot be scored")
        status = "waiting"
    return _line("creation", "MA", "allocator", failed, response, effect, status,
                 "data/loop_state/bg_hunt_allocation.jsonl", p.get("run_on"))


def shadow_line(fabric: Optional[List[dict]]) -> Optional[dict]:
    if fabric is None:
        return None
    ch = [r for r in fabric if r.get("event") == "SHADOW_CHALLENGE"]
    pr = [r for r in fabric if r.get("event") == "SHADOW_PROMOTION"]
    if not ch:
        return _line("prospecting", "LO", "shadow",
                     "no shadow challenge has run",
                     "the standing shadow challenge (P-R5) has no row yet",
                     "waiting on the first challenge", "waiting",
                     "data/prospecting/fabric_ledger.jsonl")
    last = pr[-1] if pr else None
    # F183 / CL-718: from the first challenge decided by comparator d the
    # share is the d era's, with the (a) era beside it, never pooled (the
    # same split H32 reads, learning_health.shadow_eras).
    from adaptive_apex.health.learning_health import shadow_eras
    era = shadow_eras(fabric)
    if era["d"] is not None:
        d_ch, d_pr = era["d"]
        a_ch, a_pr = era["a"]
        win = 1.0 - d_pr / d_ch
        failed = (f"the learned index lost {d_pr} of {d_ch} shadow challenges "
                  f"under comparator d since {str(era['since'])[:10]}")
        effect = (f"incumbent win share {win:.0%} over {d_ch} challenges under "
                  f"comparator d (measured); (a) era before it: "
                  + (f"{1.0 - a_pr / a_ch:.0%} over {a_ch}" if a_ch
                     else "no challenge"))
        response = ("each loss promoted the shadow patch over the one it displaced"
                    + (f" (last: {last.get('patch_id')} over "
                       f"{last.get('displaced_patch_id')} on "
                       f"{str(last.get('occurred_at'))[:10]})" if last else
                       " (no promotion yet)"))
        return _line("prospecting", "LO", "shadow", failed, response, effect,
                     "learned", "data/prospecting/fabric_ledger.jsonl",
                     str((pr or ch)[-1].get("occurred_at"))[:10])
    win = 1.0 - len(pr) / len(ch)
    failed = f"the learned index lost {len(pr)} of {len(ch)} shadow challenges"
    response = ("each loss promoted the shadow patch over the one it displaced"
                + (f" (last: {last.get('patch_id')} over {last.get('displaced_patch_id')}"
                   f" on {str(last.get('occurred_at'))[:10]})" if last else
                   " (no promotion yet: every challenge was won)"))
    effect = f"incumbent win share {win:.0%} over {len(ch)} challenges (measured)"
    return _line("prospecting", "LO", "shadow", failed, response, effect, "learned",
                 "data/prospecting/fabric_ledger.jsonl",
                 str((pr or ch)[-1].get("occurred_at"))[:10])


def frontier_line(fr) -> Optional[dict]:
    if not isinstance(fr, dict):
        return None
    n = int(fr.get("entry_count") or len(fr.get("entries") or []))
    credits = fr.get("credits_routed")
    return _line("prospecting", "LO", "frontier",
                 f"{n} patch(es) passed over by the allocation",
                 "every non-focus patch is kept on the frontier with its last index "
                 "and last look (nothing drops silently)",
                 ("no matured return has been routed back to a frontier decision yet "
                  "(router_credits.jsonl absent — the return router waits on matured "
                  "paper records)") if not credits else f"credits routed: {credits}",
                 "waiting" if not credits else "learned",
                 "data/prospecting/frontier.json", fr.get("as_of"))


def judge_line(fails: Optional[List[dict]]) -> Optional[dict]:
    if fails is None:
        return None
    n = len(fails)
    with_fade = [f.get("family_fade") for f in fails if isinstance(f.get("family_fade"), dict)]
    scored = sum(1 for x in with_fade if int(x.get("scored") or 0) > 0)
    whole = sum(1 for x in with_fade if x.get("whole_family_fade") is True)
    fwd = sum(1 for f in fails
              if (f.get("regime_weights_forward") or {}).get("weights"))
    doors: Counter = Counter()
    for f in fails[-3000:]:
        d = f.get("g1_doors") or {}
        if isinstance(d, dict):
            for k, v in d.items():
                if v == "FAILED":
                    doors[k] += 1
    top = ", ".join(f"{k} {v:,}" for k, v in doors.most_common(3))
    failed = f"{n:,} judged failures (top doors, last 3,000: {top or 'none'})"
    response = (f"each failure row carries the family-fade block ({len(with_fade):,} "
                f"rows; {scored} with a scored member, {whole} whole-family fade) and "
                f"forward regime weights ({fwd} rows with forward data) — report only; "
                "the route to convention re-validation is the forward router's")
    if whole or fwd:
        effect = f"{whole} family fade(s) named; {fwd} forward re-weightings"
        status = "learned"
    else:
        effect = ("no family has enough scored members to fade and no judged "
                  "strategy has forward data — nothing re-validated yet")
        status = "recorded_only"
    return _line("creation", "MA", "judge", failed, response, effect, status,
                 "data/loop_state/bg_failures.jsonl",
                 str(fails[-1].get("run_on"))[:10] if fails else None)


def data_gate_line(gate) -> Optional[dict]:
    if not isinstance(gate, dict) or not isinstance(gate.get("records"), dict):
        return None
    rec = gate["records"]
    not_ready = {k: v for k, v in rec.items() if not v.get("ready")}
    hard: Counter = Counter(h for v in not_ready.values() for h in (v.get("hard_fails") or []))
    # the live store carries `untestable_cells` as a LIST of cells (found at
    # first contact, 2026-09-19); a count is accepted too
    def _n(x):
        return len(x) if isinstance(x, (list, tuple, dict)) else int(x or 0)
    cells = sum(_n(v.get("untestable_cells")) for v in not_ready.values())
    chosen = sum(1 for v in not_ready.values()
                 if v.get("route_chosen") or v.get("decision"))
    failed = (f"{len(not_ready)} of {len(rec)} instruments not ready "
              f"({', '.join(f'{k} {n}' for k, n in hard.most_common(3)) or 'no hard fail named'})")
    response = (f"{cells} untestable cell(s) counted; four remedy routes LISTED on each "
                f"record; a route chosen on {chosen} record(s)")
    # F03 / CL-970: say what the gate DOES. An instrument-level refusal of
    # `data_gate.decide` (the record's `decision.refused_by`) stops the
    # instrument; `data_gate.evaluate`'s not-ready verdict is RECORDED and
    # refuses no cell (`scripts/loop_background.py`: "it changes no verdict
    # here"). ~~"the budget goes elsewhere by construction (the gate refuses
    # the cell)"~~ described a mechanism that does not run.
    def _refused(v):
        d = v.get("decision")
        return isinstance(d, dict) and bool(d.get("refused_by"))
    refused = sum(1 for v in not_ready.values() if _refused(v))
    recorded = len(not_ready) - refused
    effect = (f"{refused} instrument(s) refused by the gate's instrument-level decision; "
              f"{recorded} not-ready verdict(s) recorded only: the gate refuses no cell, "
              "so those cells are still judged")
    if chosen:
        effect += f"; {chosen} route(s) chosen on the record"
    else:
        effect += "; no record says which route was taken"
    return _line("creation", "MA", "data_gate", failed, response, effect,
                 "recorded_only" if not chosen else "learned",
                 "data/loop_state/bg_data_gate.json", gate.get("run_on"))


def lessons_line(rows: Optional[List[dict]],
                 resolved_ids: Optional[set] = None) -> Optional[dict]:
    """F5 (2026-09-20): `resolved` is the count of REAL lessons with a row on
    the resolution store (testing/lesson_resolution - the tester loop
    appends one per lesson whose cause's rule holds on a later record).
    Before F5 this read `r.get("resolved")` on the lesson rows - a field the
    ledger never carried (the addendum-339 H33 class: schema assumed, not
    sampled) - so it could only ever read 0. A row's own `resolved` flag is
    still honoured if a writer ever sets one."""
    if rows is None:
        return None
    real = [r for r in rows if r.get("kind") == "REAL"]
    causes = Counter(str(r.get("cause")) for r in real)
    routed = sum(1 for r in real if r.get("response_route"))
    ids = resolved_ids or set()
    resolved = sum(1 for r in real if r.get("resolved") or str(r.get("lesson_id")) in ids)
    failed = (f"{len(real):,} lessons filed ("
              + ", ".join(f"{c} {n}" for c, n in causes.most_common(3)) + ")")
    response = (f"the router named a response route on {routed}; resolutions on record "
                f"for {resolved}"
                + ("" if resolved_ids is not None else
                   " (no resolution store yet - the tester loop writes it at its next cycle)"))
    if resolved:
        status = "learned"
        effect = (f"{resolved} lesson(s) closed with a resolution on record "
                  f"(data/forward/lesson_resolutions.jsonl); {len(real) - resolved} open")
    else:
        status, effect = "recorded_only", ("nothing closes: no lesson's cause rule holds on a "
                                           "later record yet (testing/lesson_resolution)")
    return _line("testing", "PR", "lessons", failed, response, effect, status,
                 "data/forward/lessons.jsonl",
                 max((str(r.get("date")) for r in real), default=None))


def health_line(findings: Optional[List[dict]], orders: Optional[List[dict]]) -> Optional[dict]:
    if findings is None and orders is None:
        return None
    findings = findings or []
    orders = orders or []
    cls = Counter(str(f.get("gap_class") or f.get("lens") or "?") for f in findings)
    st = Counter(str(o.get("status") or o.get("state") or "?") for o in orders)
    closed = sum(n for s, n in st.items() if "CLOSED" in s.upper() or "VERIFIED" in s.upper())
    try:
        from adaptive_apex.health.learning_health import PROCESS_ROOTS
        rooted = [c for c in cls if c in PROCESS_ROOTS]
    except Exception:
        rooted = []
    failed = (f"{len(findings):,} findings ("
              + ", ".join(f"{c} {n}" for c, n in cls.most_common(3)) + ")")
    response = (f"{len(orders):,} work orders ("
                + ", ".join(f"{s} {n}" for s, n in st.most_common(3))
                + f"); H33 process root named for {len(rooted)} live class(es)")
    if closed:
        status, effect = "learned", f"{closed} order(s) closed on the record"
    else:
        status, effect = "recorded_only", ("no order is closed; no live finding class "
                                           "maps to an H33 process root")
    return _line("health", "HE", "findings", failed, response, effect, status,
                 "data/health/work_orders.jsonl",
                 max((str(f.get("run_on")) for f in findings), default=None))


def tier_budget_line(plans: Optional[List[dict]]) -> Optional[dict]:
    plans = [p for p in (plans or []) if p.get("kind") == "plan"]
    if not plans:
        return None
    p = plans[-1]
    on = str(p.get("run_on") or "")[:10]
    phase = p.get("phase") or (phase_of(on) if on else "?")
    # the boundary after this plan's phase: the first day of the next quarter
    try:
        y, m = int(on[:4]), int(on[5:7])
        nm = ((m - 1) // 3) * 3 + 4
        nxt = f"{y + (1 if nm > 12 else 0)}-{(nm - 1) % 12 + 1:02d}-01"
    except ValueError:
        nxt = "the next quarter"
    return _line("creation", "MA", "tier_budget",
                 f"survival counts accrue against the R-CL-14 split {p.get('tier_split')} in phase {phase}",
                 "the split is re-ruled from survival counts only at a phase boundary "
                 "(the C3 discipline check grades any mid-phase change as chasing)",
                 f"first re-rule this ledger can see: {nxt} (phase started {phase_started_on(on) if on else '?'})",
                 "waiting", "data/loop_state/bg_hunt_allocation.jsonl", on)


# ----------------------------------------------------------------- project
def lines(root: str = ".") -> dict:
    plans = _jsonl(os.path.join(root, "data/loop_state/bg_hunt_allocation.jsonl"))
    fabric = _jsonl(os.path.join(root, "data/prospecting/fabric_ledger.jsonl"))
    frontier = _json(os.path.join(root, "data/prospecting/frontier.json"))
    fails = _jsonl(os.path.join(root, "data/loop_state/bg_failures.jsonl"))
    gate = _json(os.path.join(root, "data/loop_state/bg_data_gate.json"))
    lessons = _jsonl(os.path.join(root, "data/forward/lessons.jsonl"))
    # F5: the resolution store (None when absent - stated, never 'none resolved')
    from adaptive_apex.testing.lesson_resolution import resolved_ids as _rids
    resolutions = _rids(root)
    findings = _jsonl(os.path.join(root, "data/health/findings.jsonl"))
    orders = _jsonl(os.path.join(root, "data/health/work_orders.jsonl"))
    built = [("allocator", allocator_line(plans)),
             ("tier_budget", tier_budget_line(plans)),
             ("judge", judge_line(fails)),
             ("data_gate", data_gate_line(gate)),
             ("shadow", shadow_line(fabric)),
             ("frontier", frontier_line(frontier)),
             ("lessons", lessons_line(lessons, resolutions)),
             ("findings", health_line(findings, orders))]
    out = [ln for _, ln in built if ln]
    absent = [k for k, ln in built if not ln]
    counts = {s: sum(1 for ln in out if ln["status"] == s) for s in STATUSES}
    ons = [ln["on"] for ln in out if ln.get("on")]
    return {"on": max(ons) if ons else None, "lines": out, "absent": absent,
            "counts": counts,
            "note": ("one line per mechanism from its own record: failed -> response "
                     "-> effect; learned only where the effect is measured; an absent "
                     "store is listed, never drawn")}


def project(root: str = ".") -> dict:
    obj = lines(root)
    if not obj["lines"]:
        obj["note"] = ("absent - none of the eight stores is readable under this "
                       "root; no learning is invented")
    return obj
