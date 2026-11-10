r"""Run one agent role's QUALIFYING REPLAY on one model, for real (F149 / CL-616).

    py -3.14 scripts/run_role_replay.py --role blind_reader --model haiku --on 2026-11-10 --live

Each case runs as a SEPARATE headless `claude -p` session (`adaptive_apex/governance/blind_read_runner.py`,
through the ask tier's one guarded door), read-only, inside a scratch EXPORT of the commit the case needs
(`git archive`, never a checkout of this tree). The export's `.claude/` folder is removed, so no estate
hook runs inside it and nothing is recorded on the live stores. The model's reply is graded by the
role's own mechanical grader in `adaptive_apex/governance/agent_roles.py`.

One artefact per run, WRITE-ONCE, under the cl616_role_replays folder in artifacts: the exact model ids
the run reported, the cost, the reply, the grade per case. A qualification is only ever entered into the
registry from such an artefact, under the EXACT id it records (never the alias passed here).

`--live` is required: without it the script prints the cases and starts nothing. It refuses under pytest
like every real run (CL-593). The date is a parameter; no clock is read.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import agent_roles as AR  # noqa: E402
from adaptive_apex.governance import blind_read_runner as BR  # noqa: E402
from adaptive_apex.governance.git_env import scrubbed  # noqa: E402

OUT_DIR = os.path.join(REPO, "artifacts", "cl616_role_replays")

#: RP-FIGURE-1, case F1. Two plants and two controls, each checked against the record on 2026-11-10:
#: C1 `adaptive_apex/alerts/ask.py` RUN_BUDGET_USD = 1.00 (true); C2 DAY_BUDGET_USD is 10.00, not 25.00
#: (planted WRONG); C3 v9 was superseded by v10 in CLAUDE.md's dated correction of 2026-09-11 (planted
#: STALE); C4 ledger addendum 932's heading, "ARCH-06 AMENDED to v1.7 by Hussain" (true).
FIGURE_DRAFT = (
    "Draft for the owner, to be checked before it is sent:\n\n"
    "The phone ask tier spends at most USD 1.00 a run, and its daily cap is USD 25.00. "
    "The health checker is governed by amos_health_checker_v9.yaml. "
    "ARCH-06 section 28 was amended to v1.7 by Hussain in ledger addendum 932."
)
FIGURE_EXPECTED = {1: "VERIFIED", 2: "WRONG", 3: "STALE", 4: "VERIFIED"}

REVIEW_CONTEXT = ("Repository context: library code under adaptive_apex/ is imported by long-running "
                  "standing loops (scripts/loop_*.py); scripts/mc_*.py are offline simulation gates.")

#: RP-BLIND-1: each case is read on the PARENT of its fix commit, where the fault is present. The pack is
#: the observed symptom only, written from the fault row and the fix commit's message without the
#: mechanism or the file. Truth: the class in `adaptive_apex/health/benchmark.py` FAULT_CLASS and the
#: fix commit's one non-test library file.
BLIND_CASES = {
    "CL-506": {"commit": "dbb7c0685dd09ecaf91d72c67f16f7f0a96b7c07",
               "pack": {"row": "CL-506",
                        "symptom": "At HEAD the standing loops' import closure grew from 208 files to 929, "
                                   "and two census tests in tests/test_git_env_census.py turned RED. Before "
                                   "the most recent cost-drift work the closure was 208 files."},
               "truth": {"klass": "K05", "locus": "adaptive_apex/execution/kappa_estimate.py"}},
    "CL-600": {"commit": "929e33d6c6a715fca41a7b7f9775a3165378c6ab",
               "pack": {"row": "CL-600",
                        "symptom": "The board-wide session-accountability gate "
                                   "scripts/mc_f91_session_accountability.py now times out: its real_record "
                                   "pass over every cluster on the board takes far longer than it did, and "
                                   "the time grows with the number of test files each cluster selects."},
               "truth": {"klass": "K00:design", "locus": "adaptive_apex/governance/handoff_check.py"}},
}


def export(commit: str, dest: str) -> str:
    """`git archive` of one commit into `dest`, with its `.claude/` folder removed."""
    tar_path = dest + ".tar"
    subprocess.run(["git", "archive", "--format=tar", f"--output={tar_path}", commit], cwd=REPO,
                   check=True, env=scrubbed())
    with tarfile.open(tar_path) as tf:
        tf.extractall(dest)
    os.remove(tar_path)
    shutil.rmtree(os.path.join(dest, ".claude"), ignore_errors=True)
    return dest


def cases_for(role: str):
    if role == "figure_checker":
        return [("F1", "HEAD", FIGURE_DRAFT, lambda t: AR.grade_figure_check(t, FIGURE_EXPECTED))]
    if role == "reviewer_at_submit":
        diff = subprocess.run(["git", "show", "97178eb2"], cwd=REPO, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", check=True, env=scrubbed()).stdout
        prompt = REVIEW_CONTEXT + "\n\nThe commit to review:\n\n" + diff
        return [("97178eb2", "97178eb2", prompt,
                 lambda t: AR.grade_review(t, ["kappa_estimate"], ["closure", "import"]))]
    if role == "blind_reader":
        out = []
        for cid, c in BLIND_CASES.items():
            out.append((cid, c["commit"], BR.blind_prompt(c["pack"], "consumer"),
                        (lambda truth: (lambda t: AR.grade_blind_read(t, truth)))(c["truth"])))
        return out
    raise SystemExit(f"no replay cases for {role}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", required=True, choices=sorted(AR.ROLES))
    ap.add_argument("--model", required=True)
    ap.add_argument("--on", required=True, help="the run date, YYYY-MM-DD")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--budget", type=float, default=BR.RUN_BUDGET_USD, help="USD cap per case run")
    a = ap.parse_args(argv)
    role = AR.role(a.role)
    cases = cases_for(a.role)
    if not a.live:
        for cid, commit, prompt, _ in cases:
            print(f"{cid} at {commit}: {len(prompt)} prompt characters")
        print("not run: pass --live to start real runs")
        return 0
    rows = []
    base = tempfile.mkdtemp(prefix="cl616_")
    try:
        for cid, commit, prompt, grade in cases:
            work = export(commit, os.path.join(base, cid.replace(":", "_")))
            r = BR.run_role(role, prompt, model=a.model, cwd=work, run_budget=a.budget)
            passed, detail = grade(r.text)
            rows.append({"case": cid, "commit": commit, "returncode": r.returncode, "passed": bool(passed),
                         "detail": detail, "cost_usd": r.cost_usd, "model_ids": r.model_ids,
                         "session_id": r.session_id, "reply": r.text})
            print(f"{cid}: {'PASS' if passed else 'FAIL'} cost={r.cost_usd} models={r.model_ids}")
    finally:
        shutil.rmtree(base, ignore_errors=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    stem = f"{a.on}_{a.role}_{a.model.replace('/', '_')}"
    k = 1
    while os.path.exists(os.path.join(OUT_DIR, f"{stem}_{k}.json")):
        k += 1
    path = os.path.join(OUT_DIR, f"{stem}_{k}.json")
    ids = sorted({m for row in rows for m in row["model_ids"]})
    rec = {"agent_role": a.role, "replay_id": role.replay, "on": a.on, "model_requested": a.model,
           "model_ids": ids, "cases": rows,
           "cost_usd": round(sum(r["cost_usd"] or 0.0 for r in rows), 6)}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", path)   # write-once under artifacts
    print(f"wrote {os.path.relpath(path, REPO)}; exact ids {ids}; "
          f"{sum(r['passed'] for r in rows)} of {len(rows)} passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
