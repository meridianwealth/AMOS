"""Index accuracy against matured truth (F20 / CL-1141): does a learner's index predict what happens next?

THE GAP, NAMED BEFORE THE BUILD (R3). `amos_health_checker_v10.yaml` component 8 asks for *"Index accuracy
vs matured truth (correlation), on its control chart."* Nothing computed it. The health page read the index
only for motion (`not_frozen`) and for focus against shadow (`improving`), so an index whose ranking says
nothing about, or the opposite of, what happens next read healthy.

WHAT THIS DOES, FOR THE HUNT ARMS (the one learner whose prediction and outcome can be joined today). Each
plan in `bg_hunt_allocation.jsonl` carries `progress_rows_at_start`, an offset into `bg_progress.jsonl`.
The next window runs from that offset to the next plan's, and is folded by the shipped `hunt_allocation`
readers. Three readings come out of it:

  1. FIND LEVEL, the index's own target. Finds realised in the matured windows. Below `MIN_EVENTS` (100,
     Collins, Ogundimu & Altman 2016, grade A) the reading is UNMEASURED with its count, never GREEN.
  2. WHAT THE INDEX IS MADE OF. The index is a UCB value: an exploit term plus an exploration bonus
     (`attention_index`; its basis string carries the bonus). `exploit_share` is the exploit part's share
     of the arms' summed index. Near zero, the index ranks arms by how little they were looked at and
     predicts nothing about finds. That is stated, not graded, because it is the design while finds are 0.
  3. A STAGE PROXY, on its control chart. Every charged look reaches some depth of the pipeline (screen 0,
     toll gate 1, pilot 2, holdout 3, judged 4, final pass 5), so the per-plan Spearman of arm index
     against realised mean depth has thousands of events. It is charted as an XmR individuals chart (the
     estate's `productive` arithmetic), and the newest point is read against its limits.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The spec asked for one correlation. This also says WHY a
correlation can be uninformative (the exploit share), and names the learners whose matured truth no store
keeps: the fabric attention index and pass_yield, whose outcomes live in `presence_records.json`, which is
overwritten in place with no date and no patch id. Their readings are UNMEASURED with that reason, never
GREEN.

LIMITS, STATED. Selection bias: realised depths are measured on the allocator's own looks, and the sign of
that bias depends on the design (Shin, Ramdas & Rinaldo 2019, grade A). The stage proxy is not the index's
target, so a low proxy correlation is evidence about the pipeline the index steers, not a proof the index is
wrong. Born in SHADOW (detector gate); the alarm rule is the chart's rule 1 only.
"""
from __future__ import annotations

import json
import os
import re
import statistics
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from .ledger import CheckReceipt

QUESTION_ID = "HC.learning.index_accuracy"
HUNT_PLANS = os.path.join("data", "loop_state", "bg_hunt_allocation.jsonl")
PROGRESS = os.path.join("data", "loop_state", "bg_progress.jsonl")
#: Collins, Ogundimu & Altman (2016): external validation needs at least 100 events
MIN_EVENTS = 100
#: an arm's window counts toward a plan's correlation only with at least this many charged looks (a priori:
#: below five a mean depth is one or two looks' worth of noise)
MIN_LOOKS = 5
#: at least this many arms for a plan's Spearman (a priori: a rank correlation of two points is +/-1)
MIN_ARMS = 3
_BONUS = re.compile(r"\+ exploration ([0-9.]+)")


def depth(outcome) -> int:
    """How far down the pipeline a charged look got, from its recorded outcome."""
    o = str(outcome)
    if "FINAL PASS" in o:
        return 5
    if o.startswith("judged"):
        return 4
    if o.startswith("holdout discipline"):
        return 3
    if o.startswith("pilot"):
        return 2
    if o.startswith("toll gate") or o.startswith("cost abstain"):
        return 1
    return 0


def _ranks(v: Sequence[float]) -> List[float]:
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2.0
        i = j + 1
    return r


def spearman(x: Sequence[float], y: Sequence[float]) -> Optional[float]:
    if len(x) < MIN_ARMS:
        return None
    rx, ry = _ranks(x), _ranks(y)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = sum((a - mx) ** 2 for a in rx) ** 0.5
    sy = sum((b - my) ** 2 for b in ry) ** 0.5
    return sxy / (sx * sy) if sx and sy else None


def _jsonl(path: str) -> List[dict]:
    out: List[dict] = []
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    obj = json.loads(line)
                except ValueError:
                    obj = {}
                out.append(obj if isinstance(obj, dict) else {})
    except OSError:
        return []
    return out


def plan_readings(plans: Sequence[Mapping], progress: Sequence[Mapping]) -> List[dict]:
    """One reading per plan that carries an offset: run_on, arms scored, finds, looks, the index-depth
    Spearman, and the exploit share. `progress` is the whole progress store, row-indexed."""
    from adaptive_apex.research.hunt_allocation import arm_of_cell_key, is_charged
    from adaptive_apex.research.cost_relook import is_relook_row
    keyed = [p for p in plans if p.get("kind") == "plan" and isinstance(p.get("progress_rows_at_start"), int)]
    out: List[dict] = []
    for i, p in enumerate(keyed):
        a = p["progress_rows_at_start"]
        b = keyed[i + 1]["progress_rows_at_start"] if i + 1 < len(keyed) else len(progress)
        if b <= a:
            continue
        acc: Dict[str, List[int]] = {}
        finds = looks = 0
        for r in progress[a:b]:
            arm = arm_of_cell_key(str(r.get("cell", "")))
            if arm is None or not is_charged(r) or is_relook_row(r):
                continue
            d = depth(r.get("outcome"))
            acc.setdefault(arm, []).append(d)
            looks += 1
            finds += d == 5
        xs, ys = [], []
        idx_sum = exploit_sum = 0.0
        for arm, v in (p.get("arms") or {}).items():
            idx = v.get("index")
            if not isinstance(idx, (int, float)):
                continue
            m = _BONUS.search(str(v.get("index_basis") or ""))
            if m:
                idx_sum += float(idx)
                exploit_sum += max(0.0, float(idx) - float(m.group(1)))
            if len(acc.get(arm, ())) >= MIN_LOOKS:
                xs.append(float(idx))
                ys.append(statistics.fmean(acc[arm]))
        out.append({"run_on": p.get("run_on"), "tick": p.get("tick_ordinal"), "arms_scored": len(xs),
                    "looks": looks, "finds": finds, "rho": spearman(xs, ys),
                    "exploit_share": (exploit_sum / idx_sum) if idx_sum else None})
    return out


def chart_reading(rhos: Sequence[float]) -> Tuple[str, Optional[Tuple[float, float]], str]:
    """The newest point against XmR limits computed from the points before it."""
    from .checkers.productive import PROVISIONAL_FLOOR, _xmr_limits, tier_of
    if len(rhos) < PROVISIONAL_FLOOR + 1:
        return "UNMEASURED", None, f"{len(rhos)} points; limits need {PROVISIONAL_FLOOR} before the newest"
    base, newest = list(rhos[:-1]), rhos[-1]
    lo, hi = _xmr_limits(base)
    tier = tier_of(len(base))
    state = "BELOW" if newest < lo else ("ABOVE" if newest > hi else "INSIDE")
    return state, (lo, hi), f"{tier} limits from {len(base)} plans"


def index_accuracy_receipt(run_on: str, root: str = ".", shadow: bool = False) -> CheckReceipt:
    plans = _jsonl(os.path.join(root, HUNT_PLANS))
    progress = _jsonl(os.path.join(root, PROGRESS))
    reads = plan_readings(plans, progress)
    kept = len(_jsonl(os.path.join(root, "data", "health", DELTAS_BASENAME)))
    unkept = ("fabric attention index and pass_yield: UNMEASURED — their outcomes live in "
              "presence_records.json, overwritten in place with no date and no patch id; the dated truth "
              f"to score them is kept from CL-1141 on ({DELTAS_BASENAME}, {kept} night(s) so far)")
    if not reads:
        return _r(run_on, "SKIPPED", f"UNMEASURED — no hunt plan carries a progress offset yet; {unkept}", shadow)
    finds = sum(r["finds"] for r in reads)
    looks = sum(r["looks"] for r in reads)
    find_part = (f"find level: {finds} finds in {looks} charged looks over {len(reads)} matured windows"
                 + (f" — UNMEASURED below {MIN_EVENTS} events (Collins et al. 2016)" if finds < MIN_EVENTS else ""))
    shares = [r["exploit_share"] for r in reads if r["exploit_share"] is not None]
    share = shares[-1] if shares else None
    share_part = ("exploit share unread (no basis on the newest plan)" if share is None else
                  f"the newest index is {share:.1%} exploit and {1 - share:.1%} exploration bonus"
                  + (" — it ranks arms by how little they were looked at and predicts nothing about finds"
                     if share < 0.05 else ""))
    rhos = [r["rho"] for r in reads if r["rho"] is not None]
    state, lim, basis = chart_reading(rhos)
    if lim is None:
        chart_part = f"stage proxy: {basis}"
    else:
        chart_part = (f"stage proxy: newest index-to-depth Spearman {rhos[-1]:+.2f} against limits "
                      f"[{lim[0]:+.2f}, {lim[1]:+.2f}] ({basis}; centre {statistics.fmean(rhos[:-1]):+.2f}) "
                      f"— {state}")
    detail = " || ".join((chart_part, share_part, find_part, unkept))
    if state == "BELOW":
        outcome = "AMBER"
        detail = "THE INDEX PREDICTS WORSE THAN ITS OWN HISTORY: " + detail
    elif state == "UNMEASURED" or finds < MIN_EVENTS:
        # the index's own target is finds: a proxy inside its limits never makes the reading GREEN
        outcome = "SKIPPED"
        detail = "UNMEASURED at the index's own target (finds) — " + detail
    else:
        outcome = "GREEN"
    return _r(run_on, outcome, detail, shadow)


# ------------------------------------------- the matured truth nobody kept (fabric index, pass_yield)

PRESENCE = os.path.join("data", "prospecting", "presence_records.json")
DELTAS_BASENAME = "presence_deltas.jsonl"
DELTAS_STATE_BASENAME = "presence_deltas_state.json"


def record_presence_deltas(run_on: str, root: str = ".") -> int:
    """Append tonight's CHANGED presence counts, dated, so the fabric index and pass_yield acquire a matured
    truth to be scored against. `presence_records.json` is overwritten in place: without this, the counts an
    index predicted on a given day are lost the next time the store is written. One row a night, holding
    only the (instrument, family) records whose counts moved since the last row; the first night records
    every record once. Returns how many records moved. Raises only on an unwritable health folder."""
    health = os.path.join(root, "data", "health")
    try:
        with open(os.path.join(root, PRESENCE), encoding="utf-8") as fh:
            obj = json.load(fh)
    except (OSError, ValueError):
        return 0
    recs = obj.get("records") if isinstance(obj, dict) else None
    if not isinstance(recs, list):
        return 0
    now: Dict[str, List[int]] = {}
    for r in recs:
        if not isinstance(r, dict):
            continue
        key = f"{r.get('instrument')}|{r.get('family')}"
        try:
            now[key] = [int(r.get("n_attempts") or 0), int(r.get("n_hits") or 0), int(r.get("n_passes") or 0)]
        except (TypeError, ValueError):
            continue
    state_path = os.path.join(health, DELTAS_STATE_BASENAME)
    try:
        with open(state_path, encoding="utf-8") as fh:
            prev = json.load(fh)
        prev = prev.get("counts", {}) if isinstance(prev, dict) else {}
    except (OSError, ValueError):
        prev = {}
    changed = {k: v for k, v in sorted(now.items()) if prev.get(k) != v}
    if not changed:
        return 0
    from adaptive_apex.governance.locked_append import open_append
    from adaptive_apex.runtime.durable_replace import write_text
    os.makedirs(health, exist_ok=True)
    with open_append(os.path.join(health, DELTAS_BASENAME), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"run_on": run_on, "fields": ["n_attempts", "n_hits", "n_passes"],
                             "changed": changed, "first": not prev}, sort_keys=True) + "\n")
    write_text(state_path, json.dumps({"run_on": run_on, "counts": now}, sort_keys=True) + "\n")
    return len(changed)


def _r(run_on: str, outcome: str, detail: str, shadow: bool) -> CheckReceipt:
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; it would "
                                      "read AMBER: " + detail)
    return CheckReceipt(run_on=run_on, checker="PRODUCTIVE", component_no=8, component_label="Attention index",
                        question_id=QUESTION_ID, outcome=outcome, seed=None,
                        inputs_note=f"{HUNT_PLANS} joined to {PROGRESS} by progress_rows_at_start",
                        detail=detail)
