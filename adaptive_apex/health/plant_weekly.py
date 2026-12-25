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
    log_path = os.path.join(log_dir or plants, f"run_{seed}.log")
    # F20 / CL-1175 (2026-12-10): the detached child opens and writes its OWN log through
    # plant_launch.py (stdlib only, run by path). A handle redirected by this launcher, or a
    # redirection inside a `cmd /c` line, receives nothing from a DETACHED_PROCESS child
    # (measured, research/R-CL1175-plant-harness-silent.md), so every run's log was 0 bytes and
    # three weeks of an import error were silent.
    runner = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plant_launch.py")
    argv = [py, runner, log_path, py, script, str(seed), repo_root]
    try:
        # F20 / CL-1028 (2026-12-02): BREAKAWAY_FROM_JOB as well, as the promotion attempt
        # (release_promotion._DETACHED) and the ruled-behaviour renewal already launch. CL-1028 named it
        # the probable cause of the dark runs; CL-1175 measured the cause: an import error in
        # scripts/plant_strategies.py from 2026-11-18. The flag stays: the run must outlive the nightly.
        flags = (getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                 | getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0))
        subprocess.Popen(argv, cwd=repo_root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=flags)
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
    seeds = complete_seeds(plants_dir, sound=sound)
    return seeds[0] if seeds else None


def complete_seeds(plants_dir: str, sound: bool = False) -> List[int]:
    """Every seed `newest_complete_seed` would accept, NEWEST FIRST — one
    reading of "complete" for every reader of the harness (F193 / CL-748:
    H45's gate measurement reads as many sound seeds as its floor needs)."""
    seeds = []
    out: List[int] = []
    if not os.path.isdir(plants_dir):
        return out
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
            out.append(seed)
    return out


def _rows(path: str) -> List[dict]:
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def sealed_truth(seed: int, plants_dir: str) -> Dict[str, dict]:
    """symbol -> its planted truth, read ONLY through the seal: raises
    ValueError when the truth's hash does not match the manifest's."""
    manifest = json.load(open(os.path.join(plants_dir, f"manifest_{seed}.json"), encoding="utf-8"))
    truth_text = open(os.path.join(plants_dir, f"truth_{seed}.json"), encoding="utf-8").read()
    if hashlib.sha256(truth_text.encode("utf-8")).hexdigest() != manifest["truth_sha256"]:
        raise ValueError("the sealed truth does not match the manifest's hash")
    return {v["symbol"]: v for v in json.loads(truth_text).values()}


def verdict_rows(seed: int, plants_dir: str) -> List[dict]:
    """The seed's judged rows as the harness wrote them, raised rows included."""
    return _rows(os.path.join(plants_dir, f"verdicts_{seed}.jsonl"))


#: F345 / CL-1619: the seed R-CL774-1 (a) measured the paired timing reading on, and the sign it
#: rests on (the leaked candidate's timing p LOWER on 66 of 82 differing pairs). Named in the print,
#: never a threshold: a week the sign turns is said in words and moves no state.
TIMING_MEASURED_ON = "20261108"


def paired_timing(rows: List[dict]) -> Dict[str, object]:
    """R-CL774-1 (a), Ra-1 (RATIFIED, ledger addendum 1542): the paired timing reading over one seed's
    verdict rows. Moved here from `scripts/plant_strategies.py` by F345 / CL-1619 so the weekly read
    and the script share ONE copy (the script's name now IS this function).

    RECORDED, NEVER A CRITERION. On the real judge a leaked candidate shows MORE timing skill (seed
    20261108: leaked p lower on 66 of 82 differing pairs, -0.634 sd; 31 leaked against 10 honest
    below 0.05), so a per-cell door would admit the leak; paired, it carries the fact g2 already
    carries (research/R-CL774-timing-leak-and-rolling-holdout-four-steps.md section 1)."""
    import statistics as st
    pairs: Dict[Tuple[object, object], Dict[str, dict]] = {}
    for r in rows:
        pairs.setdefault((r["symbol"], r["family"]), {})[r["trap"]] = r

    def p(r):
        b = r.get("timing_dev") or {}
        return b.get("p_value") if b.get("state") == "MEASURED" else None
    diff = [v for v in pairs.values() if "none" in v and "leak" in v
            and v["none"].get("candidate") != v["leak"].get("candidate")]
    ok = [(p(v["none"]), p(v["leak"])) for v in diff]
    ok = [(a, b) for a, b in ok if a is not None and b is not None]
    h = [a for a, _ in ok]
    lk = [b for _, b in ok]
    sd = st.pstdev(h + lk) if len(ok) > 1 else 0.0
    return {"role": "RECORDED: describes the paired leak; gates nothing (R-CL774-1 (a), provisional)",
            "pairs_candidate_differs": len(diff), "measured_pairs": len(ok),
            "dev": {"leak_p_lower": sum(b < a for a, b in ok),
                    "shift_in_sd": round((st.mean(lk) - st.mean(h)) / sd, 3) if sd else None,
                    "below_005_honest": sum(a < 0.05 for a in h),
                    "below_005_leak": sum(b < 0.05 for b in lk)}}


def timing_line(lt: Optional[Dict[str, object]]) -> str:
    """F345 / CL-1619: the paired timing reading as the weekly receipt prints it, beside the g2 level.
    It decides nothing (R-CL774-1 (a)). No measured pair is UNMEASURED, never 0 of 0; pairs whose
    timing was not measured are counted; the sign Ra-1 rests on is named as holding or TURNED."""
    if not lt or not lt.get("measured_pairs"):
        n = (lt or {}).get("pairs_candidate_differs", 0)
        return (f"paired timing UNMEASURED - no differing pair carries a MEASURED timing block "
                f"({n} differing pair(s); a seed judged before R-CL774-1 stores none); decides nothing")
    m, n, d = lt["measured_pairs"], lt["pairs_candidate_differs"], lt["dev"]
    sd = d["shift_in_sd"]
    sign = ("the sign R-CL774-1 rests on holds (the leak shows MORE timing skill)" if d["leak_p_lower"] > m / 2
            else f"SIGN TURNED against seed {TIMING_MEASURED_ON}'s 66/82 (the leak no longer shows more timing skill)")
    return (f"paired timing (recorded, decides nothing - R-CL774-1 (a)): leaked p lower on "
            f"{d['leak_p_lower']}/{m}, shift {('%+.3f' % sd) if sd is not None else 'n/a'} sd, "
            f"below 0.05: honest {d['below_005_honest']}, leak {d['below_005_leak']}; "
            f"{m} of {n} differing pairs measured; {sign}")


def tally(seed: int, plants_dir: str) -> Dict[str, object]:
    """The reading from the files the harness wrote. Raises on a broken
    seal (the truth's hash must match the manifest)."""
    by_symbol = sealed_truth(seed, plants_dir)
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
    not_owed: Dict[str, List[bool]] = defaultdict(list)
    not_owed_by: Dict[str, set] = defaultdict(set)
    unmapped: Dict[str, set] = defaultdict(set)
    for r in honest:
        t = by_symbol.get(r.get("symbol"))
        if t is None:
            continue
        cls = t["class"]
        if cls == "DRIFT":
            cls = f"DRIFT@{t['params'].get('sharpe')}"
        owed = owed_to(cls, r.get("family"))
        if owed is False:
            not_owed[cls].append(bool(r.get("final")))
            not_owed_by[cls].add(str(r.get("family")))
            continue
        if owed is None:
            unmapped[cls].add(str(r.get("family")))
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
            "power": power,
            "power_not_owed": {k: (sum(v), len(v)) for k, v in sorted(not_owed.items())},
            "power_not_owed_families": {k: sorted(v) for k, v in sorted(not_owed_by.items())},
            "power_unmapped": {k: sorted(v) for k, v in sorted(unmapped.items())},
            "leak_pairs": len(pairs), "leak_lifted": lifted,
            "leak_mean_g2_shift": mean_shift, "leak_pass_shift": pass_shift,
            # F345 / CL-1619: Ra-1's paired timing reading, beside the g2 level; decides nothing
            "leak_timing": paired_timing(rows)}


def dark_seeds(plants_dir: str, today_seed: int) -> Tuple[List[int], Optional[int]]:
    """F20 / CL-1028: every run launched on an EARLIER run day (its `run_<seed>.log` exists) that is newer
    than the newest sound seed and never completed (no seed `complete_seeds` accepts), oldest first, and
    that newest sound seed. Tonight's own launch is not judged: a detached run is read the week after.
    "Launched" means only that the launch was asked for; this is what reads whether it RAN."""
    if not os.path.isdir(plants_dir):
        return [], None
    done = set(complete_seeds(plants_dir))
    sound = complete_seeds(plants_dir, sound=True)
    newest = sound[0] if sound else None
    out = []
    for name in os.listdir(plants_dir):
        if name.startswith("run_") and name.endswith(".log"):
            try:
                s = int(name[len("run_"):-len(".log")])
            except ValueError:
                continue
            if s < today_seed and s not in done and (newest is None or s > newest):
                out.append(s)
    return sorted(out), newest


def _dark_receipt(run_on: str, dark: List[int], newest: Optional[int]) -> CheckReceipt:
    read = (f"this week's doors/power/leak readings are read from seed {newest}, "
            f"{(_day(run_on) - _day(str(newest))).days} days old" if newest is not None
            else "no sound seed exists to read")
    return _receipt(run_on, "HC.plants.harness", "AMBER",
                    f"plants seed {newest}; launched runs never completed: {', '.join(map(str, dark))}",
                    f"HARNESS DARK — {len(dark)} launched run(s) left no complete seed: "
                    f"{', '.join(map(str, dark))}; {read}. A launch is asked for, not shown to run.")


def _day(s: str):
    import datetime as _dt
    s = s.replace("-", "")[:8]
    return _dt.date(int(s[:4]), int(s[4:6]), int(s[6:8]))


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


#: I49 (2026-10-05; research/R-I49-power-line.md, CL-91). The power line read
#: "best DRIFT pass rate 0.00 against H2's 0.80" — DRIFT is, in the harness
#: author's words, "a premium a long holder owns", and KC1/KC2 are measured
#: AGAINST buy-and-hold, so a timing family must fail it; and H2 owes power
#: "at MinTRL lengths", which 3,300 bars are not for the weaker plants. The
#: line now compares each class the families are FOR with the arithmetic
#: CEILING of the first door at the development length — what MinTRL itself
#: would pass — and a pass rate far below the ceiling is the finding: OTHER
#: doors are killing edges the significance door admits (I50's signal).
DEV_BARS_DEFAULT = 3300          # the harness's development span (plant_strategies.DEV_N)
ANN = 252
Z95 = 1.6448536269514722         # MinTRL's 95% (deflated_sharpe.MINTRL_CONFIDENCE)
OWED = {"TREND": (1.0, 0.5)}     # perfect-follower Sharpe and a real follower's capture (R-I48 §5)
#: F20 / CL-879 (2026-11-20, session A8; research/R-CL879-trend-power-owed.md): the bias a family must carry
#: for an OWED class's cell to count. The plant's author: TREND is "the edge the trend families are FOR;
#: reversal families should not own it" (scripts/plant_strategies.py). The power line counted all four
#: families, so a reversion family's correct refusal read as lost power (live seed 20261108: 1/24, owed 1/12).
#: The bias is read from the RATIFIED shape map (`shape_family_map.bias_of`, map version 2), never listed here.
OWED_BIAS = {"TREND": "continuation"}
NOT_POWER = {"DRIFT": "buy-and-hold's class — KC1/KC2 compare against it, so a timing family must fail it",
             "DECAY": "its truth changes at the holdout boundary — the leak check and the forward phase grade it"}


def owed_to(cls: str, family) -> Optional[bool]:
    """Is `family`'s cell of an OWED class owed a pass? True or False from the ratified shape map; None when
    the map does not know the family (the cell is then counted, as before CL-879, and the receipt names it).
    A class with no owed bias is owed by every family."""
    want = OWED_BIAS.get(cls)
    if want is None:
        return True
    from adaptive_apex.research.shape_family_map import bias_of
    try:
        return bias_of(str(family)) == want
    except KeyError:
        return None


def _phi(x: float) -> float:
    import math
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def first_door_ceiling(sharpe_annual: float, bars: int) -> float:
    """P(the MinTRL door at 95% passes) for a true annual Sharpe over `bars`
    daily bars: Phi(s_bar * sqrt(L) - z). Matches scripts/mc_gate_power_ceiling.py
    (0.98 at 1.0, 0.57 at 0.5, 3,300 bars) — the analytic and the simulated legs."""
    import math
    return _phi(sharpe_annual / math.sqrt(ANN) * math.sqrt(bars) - Z95)


def power_receipt(run_on: str, t: Dict[str, object], note: str,
                  dev_bars: int = DEV_BARS_DEFAULT) -> CheckReceipt:
    import math
    pw = t["power"]
    lines, short = [], []
    for cls, (sr, capture) in OWED.items():
        if cls not in pw or not pw[cls][1]:
            lines.append(f"{cls}: not planted")
            continue
        k, n = pw[cls]
        ceil = first_door_ceiling(sr * capture, dev_bars)
        floor = max(0.0, ceil - 2 * math.sqrt(ceil * (1 - ceil) / n))
        lines.append(f"{cls} {k}/{n} = {k / n:.2f} against the first door's ceiling {ceil:.2f} "
                     f"(Sharpe {sr} x capture {capture}, {dev_bars} bars; over the {OWED_BIAS.get(cls, 'all')} "
                     f"families it is owed to)")
        no = (t.get("power_not_owed") or {}).get(cls)
        if no and no[1]:
            who = ", ".join((t.get("power_not_owed_families") or {}).get(cls, []))
            lines.append(f"{no[0]}/{no[1]} cells of families {cls} is not owed to ({who}; a correct refusal "
                         f"is a pass not taken; not counted)")
        um = (t.get("power_unmapped") or {}).get(cls)
        if um:
            lines.append(f"{cls} counted for families the shape map does not know: {', '.join(um)}")
        if k / n < floor:
            short.append(f"{cls} {k}/{n} below {floor:.2f}")
    null = pw.get("NULL")
    null_bad = False
    if null and null[1]:
        band = 0.05 + 2 * math.sqrt(0.05 * 0.95 / null[1])
        null_bad = null[0] / null[1] > band
        lines.append(f"NULL false pass {null[0]}/{null[1]} (band {band:.2f})")
    for k, (p, n) in pw.items():
        base = k.split("@")[0]
        if base in NOT_POWER:
            lines.append(f"{k} {p}/{n} — {NOT_POWER[base]} (not counted)")
    if short or null_bad:
        head = ("POWER LOST BEYOND THE SIGNIFICANCE DOOR — " + "; ".join(short)
                + ": the other doors refuse edges MinTRL would admit (I50's calibration signal)"
                if short else "") + ("; NULL FALSE PASS beyond the 95% band" if null_bad else "")
        outcome = "AMBER"
    else:
        head, outcome = "the classes the families are FOR pass at the first door's ceiling; NULL inside its band", "GREEN"
    return _receipt(run_on, "HC.plants.power", outcome, note,
                    f"{head} || " + "; ".join(lines)
                    + f" || H2's {H2_POWER:.2f} is owed 'at MinTRL lengths' — the ceiling is that, at this length")


def receipts_from_tally(run_on: str, t: Dict[str, object]) -> List[CheckReceipt]:
    note = f"plants seed {t['seed']}: {t['cells_honest']} honest cells, {t['cells_leak']} leak cells"
    out: List[CheckReceipt] = []
    dead = t["dead_doors"]
    door_line = "; ".join(f"{d} P{c['PASSED']}/F{c['FAILED']}/C{c['CANNOT_EVALUATE']}"
                          for d, c in t["doors"].items())
    out.append(_receipt(run_on, "HC.plants.doors", "AMBER" if dead else "GREEN", note,
                        (f"DEAD DOOR(S) — one state across every planted cell: {dead} || " if dead
                         else "every door came out more than one way || ") + door_line))
    out.append(power_receipt(run_on, t, note))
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
                            + f"pass-rate shift {pshift:+d} — what a pass-rate criterion would have seen"
                            + "; " + timing_line(t.get("leak_timing"))))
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
    dark, _newest = dark_seeds(plants, seed)
    if dark:
        # F20 / CL-1028: a run that never completed is named, and the seed read is aged, never GREEN
        extra.append(_dark_receipt(run_on, dark, complete))
    out = extra + ([harness_receipt(run_on, complete, t)] if not extra else []) + receipts_from_tally(run_on, t)
    age = (f"tonight's" if complete == seed else f"seed {complete}, the newest sound run")
    return [CheckReceipt(run_on=r.run_on, checker=r.checker, component_no=r.component_no,
                         component_label=r.component_label, question_id=r.question_id,
                         outcome=r.outcome, seed=None,
                         inputs_note=f"{r.inputs_note}; read from {age}; fresh seed {seed} "
                                     f"launched: {launched or 'yes'}",
                         detail=r.detail) for r in out]
