"""R-CL616-7's step-4 gate: does the coordinator one-question counter, switched to blocking (option D), carry a flag
precision whose Wilson 95% lower bound clears CL-616's ruled bar of 0.60, never block twice in a row, and keep the
bar under a seeded bootstrap; and does each plant fail it?

Pre-registration: research/R-CL616-7-stop-hook-exit-four-steps.md section 5, committed (cb779174) before this
script existed. Read-only: it reads the live record's first 177 rows (refusing other bytes), the committed labels,
and the coordinator transcripts the record names. It writes nothing; the caller redirects its JSON.

    py -3.14 scripts/mc_rcl616_7_stop_switch.py                      # the clean run, fixed seed
    py -3.14 scripts/mc_rcl616_7_stop_switch.py --seed 20261205      # the fresh seed
    py -3.14 scripts/mc_rcl616_7_stop_switch.py --plant-prefix-counter | --plant-double-block | --plant-flip-labels
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import os
import random
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

R24 = {
    "red": [
        "--plant-prefix-counter (the counter at 1eb1feb7, before CL-1062): K1 must fail after the week.",
        "--plant-double-block (a counter that ignores stop_hook_active): K2 must fail.",
        "--plant-flip-labels (every TRUE label read FALSE and the reverse): K1 and K3 must fail.",
        "a record whose first 177 rows do not hash to a9913363e980515e: REFUSED before any reading.",
    ],
    "green": ["the clean run (HEAD's counter, true labels) at the fixed and the fresh seed: exit 0, GREEN."],
    "same_path": ("every run reads the same 177 rows, the same labels and the same transcripts through the same "
                  "criteria; plant and clean differ only by the one plant flag."),
    "seeds": {"fixed": [20261204], "fresh": "--seed, run on the day (registered: 20261205)"},
}

LIVE = r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
RECORD = os.path.join(LIVE, "data", "governance", "coordinator_checks.jsonl")
ROWS, SHA16 = 177, "a9913363e980515e"
WEEK = ("2026-11-13T18:43", "2026-11-20T18:44")
BAR = 0.60            # CL-616's ruled bar (ledger line 97059), used by analogy (step 3)
BOOT = 2000


def wilson_lower(x: int, n: int, z: float = 1.96) -> float:
    if n == 0:
        return 0.0
    p = x / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d


def counter(plant: str):
    """The counter under test: HEAD's module, or a plant's."""
    if plant == "prefix-counter":
        src = subprocess.run(["git", "-C", REPO, "show", "1eb1feb7:adaptive_apex/governance/coordinator_checks.py"],
                             capture_output=True, text=True, encoding="utf-8", check=True).stdout
        mod = type(sys)("cc_1eb1feb7")
        exec(compile(src, "cc_1eb1feb7", "exec"), mod.__dict__)
        return mod
    from adaptive_apex.governance import coordinator_checks as CC
    if plant == "double-block":
        mod = type(sys)("cc_double")
        mod.__dict__.update(CC.__dict__)
        mod.stop_reason = lambda msg, stop_hook_active=False: CC.stop_reason(msg)
        return mod
    return CC


def load():
    lines = open(RECORD, "rb").read().splitlines(keepends=True)
    raw = b"".join(lines[:ROWS])
    if hashlib.sha256(raw).hexdigest()[:16] != SHA16:
        raise SystemExit("REFUSED: the record's first 177 rows are not the labelled bytes")
    rows = [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]
    labels = {o["id"]: o["final"] for o in json.load(open(os.path.join(REPO, "research/rcl616_7/labels.json"),
                                                          encoding="utf-8"))["labels"]}
    new = json.load(open(os.path.join(REPO, "research/rcl616_7/new_flag_labels.json"), encoding="utf-8"))["labels"]
    return rows, labels, new


def transcript_ends(rows):
    """(ts, text) of every coordinator end_turn after the week, from the transcripts the record names."""
    base = os.path.expanduser("~/.claude/projects")
    out = []
    for sid in sorted({r["session_id"] for r in rows}):
        for f in glob.glob(os.path.join(base, "*", sid + ".jsonl")):
            for l in open(f, encoding="utf-8", errors="replace"):
                try:
                    e = json.loads(l)
                except Exception:      # noqa: BLE001 - a torn line is skipped
                    continue
                m = e.get("message") or {}
                ts = e.get("timestamp") or ""
                if e.get("type") != "assistant" or m.get("stop_reason") != "end_turn" or ts < WEEK[1]:
                    continue
                txt = "\n".join(c.get("text", "") for c in (m.get("content") or [])
                                if isinstance(c, dict) and c.get("type") == "text")
                if txt.strip():
                    out.append((ts, txt))
    return out


def run(plant: str, seed: int) -> dict:
    CC = counter(plant)
    rows, labels, new = load()
    flip = plant == "flip-labels"

    def truth(lab: str) -> bool:
        return (lab == "TRUE") != flip

    week, after, k2_bad = [], [], 0
    for i, r in enumerate(rows):
        if r["check"] != "one_question":
            continue
        msg = r["decision_end"]
        if len(CC.asks(msg)) < 2:
            continue
        if CC.stop_reason(msg, stop_hook_active=True) is not None:
            k2_bad += 1
        (week if r["at"] < WEEK[1] else after).append(truth(labels[f"Q{i:03d}"]))
    # transcript-only flags after the week: counted only when this counter flags them on the full text
    ends = {ts[:16]: txt for ts, txt in transcript_ends(rows)}
    new_counted = 0
    for o in new:
        txt = ends.get(o["at"])
        if txt is not None and len(CC.asks(txt)) >= 2:
            after.append(truth(o["label"]))
            new_counted += 1
    rng = random.Random(seed)
    boots = sorted(sum(rng.choice(week) for _ in week) / len(week) for _ in range(BOOT)) if week else [0.0]
    p5 = boots[int(0.05 * BOOT)]
    k1w, k1a = wilson_lower(sum(week), len(week)), wilson_lower(sum(after), len(after))
    failed = []
    if k1w < BAR or k1a < BAR:
        failed.append("K1")
    if k2_bad:
        failed.append("K2")
    if p5 < BAR:
        failed.append("K3")
    return {"plant": plant or None, "seed": seed, "week": [sum(week), len(week)], "week_lower": round(k1w, 3),
            "after": [sum(after), len(after)], "after_lower": round(k1a, 3), "new_flags_counted": new_counted,
            "k2_double_blocks": k2_bad, "k3_p5": round(p5, 3), "failed": failed,
            "verdict": "RED" if failed else "GREEN", "R24": R24}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    g = ap.add_mutually_exclusive_group()
    for p in ("prefix-counter", "double-block", "flip-labels"):
        g.add_argument(f"--plant-{p}", dest="plant", action="store_const", const=p)
    a = ap.parse_args(argv)
    out = run(a.plant or "", a.seed)
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(json.dumps(out, indent=1) + "\n")
    print(f"{out['verdict']}: failed {out['failed'] or 'none'}" + (f" [planted: {a.plant}]" if a.plant else ""))
    return 1 if out["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
