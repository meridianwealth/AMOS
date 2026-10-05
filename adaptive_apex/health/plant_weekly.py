"""I23 HC-PLANT-WEEKLY — the sealed-plant judge harness runs weekly with a
fresh seed; the reading is a three-state door tally and a level criterion.

THE GAP, NAMED BEFORE THE BUILD (R3). `scripts/plant_strategies.py`
validates the REAL creation judge against synthetic instruments whose edge
was written down and sealed before the judge looked (Hussain, 2026-09-30:
"what if I didn't trust the test results we had at all"). It was run by
hand, once, and its `score` phase reports pass rates — and a pass-rate
criterion missed the holdout leak at full strength (addendum 464: the
candidate chosen on the holdout alone moved the level +0.81 → +1.00 and
the pass rate 10/18 → 10/18). Nothing re-ran it; nothing read it nightly
or weekly; the judge could have gone blind on a Tuesday and the estate
would have learned it from a strategy.

WHAT THIS DOES, weekly, in the heavy tier:

  RUN      the three phases — generate, judge, judge --trap-leak — under
           a FRESH seed derived from the run day (the judge has never seen
           it), LAUNCHED DETACHED: the judge drives the real G1 doors and
           KC4 SPA over ~150 cells and must not hold the nightly. The tally
           reads the NEWEST COMPLETE seed (manifest, sealed truth, verdicts
           with both honest and leaked rows) — tonight's if it finished,
           else last week's — and the receipt names the seed and its age.
           No complete seed is UNMEASURED, never a stale reading passed
           off as fresh.
  TALLY    the verdicts joined to the sealed truth (hash verified against
           the manifest):
             doors   per G1 door, PASSED / FAILED / CANNOT_EVALUATE over the
                     honest cells — a door with ONE state across every cell
                     is a DEAD DOOR, named (the fault log's K01: a gate whose
                     record never came out the other way);
             power   final pass rate by planted class — the false pass on
                     NULL, the power on DRIFT by Sharpe, DECAY admitted,
                     TREND by family — reported against H2's 0.80 (R-3: the
                     harness reads far below it, AMBER with the figure
                     named, no new number);
             leak    the LEVEL criterion: for every (symbol, family) judged
                     both honest and with the leaked candidate, the paired
                     shift in the creation score g2; the share of pairs the
                     leak lifted and the mean shift. The pass-rate shift is
                     printed beside it, which is what a pass-rate criterion
                     would have seen.
  RECEIPTS three, CORRECT lens, component 30 (Judge gates 1–5): AMBER when
           a dead door exists; AMBER with H2 named for power (R-3); AMBER
           when the leak lifts the level on more than half the pairs —
           the judge cannot see the leak, which is CL-58 demonstrated this
           week, not a new finding each time. GREEN only when none holds.

New rule: none. R-3 (report under H12, name H2) is the build order's; the
three-state vocabulary is DoorState's; the level criterion is addendum
464's reading, now applied every week.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

from .ledger import CheckReceipt

COMPONENT = (30, "Judge gates 1–5")
H2_POWER = 0.80            #: H2's figure, named, never re-derived here (R-3)
STATES = ("PASSED", "FAILED", "CANNOT_EVALUATE")


def fresh_seed(run_on: str) -> int:
    """A seed the judge has never seen: the run day as an integer."""
    return int(run_on[:10].replace("-", ""))


def launch_harness(seed: int, repo_root: str = ".", python: Optional[str] = None,
                   log_dir: Optional[str] = None) -> Optional[str]:
    """Start the three phases detached (one shell, sequential), logging to
    data/plants/run_<seed>.log. None on launch, else why not. A seed whose
    manifest already exists is not re-run."""
    plants = os.path.join(repo_root, "data", "plants")
    if os.path.exists(os.path.join(plants, f"manifest_{seed}.json")):
        return None
    py = python or sys.executable
    script = os.path.join(repo_root, "scripts", "plant_strategies.py")
    os.makedirs(log_dir or plants, exist_ok=True)
    log = open(os.path.join(log_dir or plants, f"run_{seed}.log"), "a", encoding="utf-8")
    cmd = (f'"{py}" "{script}" generate --seed {seed} && '
           f'"{py}" "{script}" judge --seed {seed} && '
           f'"{py}" "{script}" judge --seed {seed} --trap-leak')
    try:
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen(cmd, shell=True, cwd=repo_root, stdout=log, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, creationflags=flags)
    except OSError as exc:
        return f"the harness could not be launched: {exc}"
    return None


def _raised(row: dict) -> bool:
    return str(row.get("judgement", "")).startswith("RAISED")


def newest_complete_seed(plants_dir: str, sound: bool = False) -> Optional[int]:
    """The newest seed with a manifest, a truth and verdicts carrying both
    honest and leaked rows — a run that finished all three phases. With
    ``sound``, a run whose cells ALL raised is skipped: it finished writing
    and judged nothing (2026-10-05: seed 20261004 raised FileNotFoundError on
    192 of 192 cells, and the tally over it would have read every door as
    "came out more than one way" — a vacuous GREEN on a crashed harness)."""
    seeds = []
    if not os.path.isdir(plants_dir):
        return None
    for name in os.listdir(plants_dir):
        if name.startswith("manifest_") and name.endswith(".json"):
            try:
                seeds.append(int(name[len("manifest_"):-len(".json")]))
            except ValueError:
                continue
    for seed in sorted(seeds, reverse=True):
        v = os.path.join(plants_dir, f"verdicts_{seed}.jsonl")
        if not (os.path.exists(os.path.join(plants_dir, f"truth_{seed}.json")) and os.path.exists(v)):
            continue
        traps = set()
        try:
            for r in _rows(v):
                traps.add(r.get("trap", "none"))
        except (OSError, json.JSONDecodeError):
            continue
        if "none" in traps and len(traps) > 1:
            if sound:
                rows = _rows(v)
                if rows and all(_raised(r) for r in rows):
                    continue
            return seed
    return None


def _rows(path: str) -> List[dict]:
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def tally(seed: int, plants_dir: str) -> Dict[str, object]:
    """The reading from the files the harness wrote. Raises on a broken
    seal (the truth's hash must match the manifest)."""
    manifest = json.load(open(os.path.join(plants_dir, f"manifest_{seed}.json"), encoding="utf-8"))
    truth_text = open(os.path.join(plants_dir, f"truth_{seed}.json"), encoding="utf-8").read()
    if hashlib.sha256(truth_text.encode("utf-8")).hexdigest() != manifest["truth_sha256"]:
        raise ValueError("the sealed truth does not match the manifest's hash")
    truth = json.loads(truth_text)
    by_symbol = {v["symbol"]: v for v in truth.values()}
    rows = _rows(os.path.join(plants_dir, f"verdicts_{seed}.jsonl"))
    raised = [r for r in rows if _raised(r)]
    rows = [r for r in rows if not _raised(r)]
    honest = [r for r in rows if r.get("trap", "none") == "none"]
    leak = [r for r in rows if r.get("trap", "none") != "none"]

    doors: Dict[str, Dict[str, int]] = defaultdict(lambda: {s: 0 for s in STATES})
    for r in honest:
        for d, s in (r.get("g1_doors") or {}).items():
            doors[d][s if s in STATES else "CANNOT_EVALUATE"] += 1
    dead = sorted(d for d, c in doors.items()
                  if sum(1 for s in STATES if c[s] > 0) == 1 and sum(c.values()) >= 2)

    by_class: Dict[str, List[bool]] = defaultdict(list)
    for r in honest:
        t = by_symbol.get(r.get("symbol"))
        if t is None:
            continue
        cls = t["class"]
        if cls == "DRIFT":
            cls = f"DRIFT@{t['params'].get('sharpe')}"
        by_class[cls].append(bool(r.get("final")))
    power = {k: (sum(v), len(v)) for k, v in sorted(by_class.items())}

    h_by = defaultdict(list)
    for r in honest:
        h_by[(r.get("symbol"), r.get("family"))].append(r)
    pairs: List[Tuple[float, float, bool, bool]] = []
    for r in leak:
        hs = h_by.get((r.get("symbol"), r.get("family")))
        if not hs:
            continue
        h = hs[0]
        try:
            pairs.append((float(h.get("g2")), float(r.get("g2")), bool(h.get("final")), bool(r.get("final"))))
        except (TypeError, ValueError):
            continue
    lifted = sum(1 for a, b, _, _ in pairs if b > a)
    mean_shift = (sum(b - a for a, b, _, _ in pairs) / len(pairs)) if pairs else None
    pass_shift = (sum(1 for *_, hb, lb in pairs if lb) - sum(1 for *_, hb, lb in pairs if hb)) if pairs else None
    return {"seed": seed, "cells_honest": len(honest), "cells_leak": len(leak),
            "cells_raised": len(raised),
            "raised_example": (str(raised[0].get("judgement"))[:200] if raised else ""),
            "doors": {d: dict(c) for d, c in sorted(doors.items())}, "dead_doors": dead,
            "power": power, "leak_pairs": len(pairs), "leak_lifted": lifted,
            "leak_mean_g2_shift": mean_shift, "leak_pass_shift": pass_shift}


def _receipt(run_on: str, qid: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CORRECT", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=qid, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def harness_receipt(run_on: str, seed: int, t: Optional[Dict[str, object]],
                    exc: Optional[str] = None) -> CheckReceipt:
    """`HC.plants.harness` — did the newest run JUDGE anything? ERROR when
    every cell raised (the harness is broken and the week's reading is the
    previous seed's), AMBER when some did, GREEN when none, SKIPPED when the
    files could not be read."""
    note = f"plants seed {seed}"
    if t is None:
        return _receipt(run_on, "HC.plants.harness", "SKIPPED", note,
                        f"UNMEASURED — the harness's files could not be read: {exc}")
    raised = int(t.get("cells_raised", 0))
    judged = int(t["cells_honest"]) + int(t["cells_leak"])
    if raised and not judged:
        return _receipt(run_on, "HC.plants.harness", "ERROR", note,
                        f"HARNESS BROKEN — every one of {raised} cells RAISED and none was judged; "
                        f"this week's doors/power/leak readings are from the previous sound seed. "
                        f"First exception: {t.get('raised_example')}")
    if raised:
        return _receipt(run_on, "HC.plants.harness", "AMBER", note,
                        f"{raised} of {raised + judged} cells RAISED and were left out of the tally; "
                        f"first exception: {t.get('raised_example')}")
    return _receipt(run_on, "HC.plants.harness", "GREEN", note,
                    f"every one of {judged} cells was judged; none raised")


def receipts_from_tally(run_on: str, t: Dict[str, object]) -> List[CheckReceipt]:
    note = f"plants seed {t['seed']}: {t['cells_honest']} honest cells, {t['cells_leak']} leak cells"
    out: List[CheckReceipt] = []
    dead = t["dead_doors"]
    door_line = "; ".join(f"{d} P{c['PASSED']}/F{c['FAILED']}/C{c['CANNOT_EVALUATE']}"
                          for d, c in t["doors"].items())
    out.append(_receipt(run_on, "HC.plants.doors", "AMBER" if dead else "GREEN", note,
                        (f"DEAD DOOR(S) — one state across every planted cell: {dead} || " if dead
                         else "every door came out more than one way || ") + door_line))
    pw = t["power"]
    null = pw.get("NULL")
    drift = {k: v for k, v in pw.items() if k.startswith("DRIFT")}
    power_line = "; ".join(f"{k} {p}/{n}" for k, (p, n) in pw.items())
    best = max((p / n for p, n in drift.values() if n), default=None)
    out.append(_receipt(run_on, "HC.plants.power", "AMBER", note,
                        f"against H2's {H2_POWER:.2f} power (named, not re-derived — R-3): "
                        f"best DRIFT pass rate {('%.2f' % best) if best is not None else 'n/a'}; "
                        f"false pass on NULL {(str(null[0]) + '/' + str(null[1])) if null else 'n/a'} || "
                        + power_line))
    n = t["leak_pairs"]
    lifted = t["leak_lifted"]
    shift = t["leak_mean_g2_shift"]
    pshift = t["leak_pass_shift"]
    if not n:
        out.append(_receipt(run_on, "HC.plants.leak", "SKIPPED", note,
                            "UNMEASURED — no (symbol, family) judged both honest and leaked"))
    else:
        visible = lifted > n / 2
        out.append(_receipt(run_on, "HC.plants.leak", "AMBER" if visible else "GREEN", note,
                            (f"the leaked candidate LIFTS the level on {lifted}/{n} pairs (mean g2 shift "
                             f"{shift:+.3f}) — the judge admits the leak at the level (CL-58); "
                             if visible else
                             f"the leaked candidate lifts the level on {lifted}/{n} pairs (mean g2 shift "
                             f"{shift:+.3f}); ")
                            + f"pass-rate shift {pshift:+d} — what a pass-rate criterion would have seen"))
    return out


def plant_weekly_receipts(run_on: str, repo_root: str = ".",
                          launch: bool = True) -> List[CheckReceipt]:
    seed = fresh_seed(run_on)
    plants = os.path.join(repo_root, "data", "plants")
    launched = launch_harness(seed, repo_root) if launch else "not launched (caller's choice)"
    newest = newest_complete_seed(plants)
    complete = newest_complete_seed(plants, sound=True)
    extra: List[CheckReceipt] = []
    if newest is not None and newest != complete:
        # the newest finished run judged nothing: say so by name, then read
        # the newest SOUND one below
        try:
            extra.append(harness_receipt(run_on, newest, tally(newest, plants)))
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            extra.append(harness_receipt(run_on, newest, None, str(exc)))
    if complete is None:
        return extra + [_receipt(run_on, "HC.plants.doors", "SKIPPED",
                                 f"fresh seed {seed} launched: {launched or 'yes'}",
                                 "UNMEASURED — no sound sealed-plant run exists yet")]
    try:
        t = tally(complete, plants)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        return extra + [_receipt(run_on, "HC.plants.doors", "SKIPPED", f"seed {complete}",
                                 f"UNMEASURED — the harness's files could not be read: {exc}")]
    out = extra + ([harness_receipt(run_on, complete, t)] if not extra else []) + receipts_from_tally(run_on, t)
    age = (f"tonight's" if complete == seed else f"seed {complete}, the newest sound run")
    return [CheckReceipt(run_on=r.run_on, checker=r.checker, component_no=r.component_no,
                         component_label=r.component_label, question_id=r.question_id,
                         outcome=r.outcome, seed=None,
                         inputs_note=f"{r.inputs_note}; read from {age}; fresh seed {seed} "
                                     f"launched: {launched or 'yes'}",
                         detail=r.detail) for r in out]
