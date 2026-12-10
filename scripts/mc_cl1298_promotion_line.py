r"""R-CL1298 step 4 gate (F119 / CL-1298, session A14, 2026-12-10): the R-24 two-way ratchet for the shadow-exit
line "HC.release.promotion since 2026-10-30", as pre-registered in research/R-CL1298-promotion-shadow-line.md
section 4 (commit 0d463ca7).

    py -3.14 scripts/mc_cl1298_promotion_line.py LIVE_ROOT [--record]

ARMS (fixed before the first run):
  D  the pinned gate under test, scripts/mc_git_promotion.py (blob d0644dfa), run on its fixed seeds and again
     with --seed 1298: exit 0 both times (its P1-P6, arm R included).
  X  the exit's two-way ratchet on synthetic histories, seeds 11, 23, 47 and fresh 1298, 50 worlds each, kinds
     U (unseen episode: one key), S (standing from registration: no key), H (healthy twin: no key), C (cleared
     and restarted: the key names the restart), A (answers: caught adopts, false keeps with false 1, an
     unraised key is refused).
  L  live replay, READ-ONLY: one raised key "HC.release.promotion since 2026-10-30", unanswered, 0 false, and
     every would-RED night has a failed or lost attempt as the chain's newest on or before it.
  I  the inlet: an adopted CAPABILITY RED of the question is not kept (CL-1382, predicted); the CORRECT twin is
     kept and files exactly one finding.

It fits nothing to data and writes nothing under LIVE_ROOT. With --record the JSON record goes through
gate_report.write_record to artifacts/cl1298_promotion_line/gate_run1.json. Exit 0 when D, X, L and I all hold.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

Q = "HC.release.promotion"
PINNED_GATE = "scripts/mc_git_promotion.py"
PINNED_BLOB = "d0644dfa0e74ebd3c3463a60e4461209615beaa4"
SEEDS = (11, 23, 47, 1298)
FRESH = 1298
WORLDS = 50
KINDS = ("U", "S", "H", "C", "A")
WOULD = "SHADOW - not adopted by the detector gate, so not raised; it would read RED: 1 finding(s): planted"
QUIET = "GREEN: planted healthy night"


def _day(base: dt.date, k: int) -> str:
    return (base + dt.timedelta(days=k)).isoformat()


def _rows(base, words):
    return [{"question_id": Q, "run_on": _day(base, k), "detail": (WOULD if w else QUIET)}
            for k, w in enumerate(words)]


def arm_x(seed: int) -> dict:
    from adaptive_apex.health import shadow_exit as SX
    from adaptive_apex.health import detector_changes as DC
    reg_change = next(c for c in DC.CHANGES if Q in c.questions)
    history = DC.load_history(str(ROOT))
    rng = random.Random(seed)
    fails, counts = [], {k: 0 for k in KINDS}
    for i in range(WORLDS):
        kind = KINDS[i % len(KINDS)]
        counts[kind] += 1
        base = dt.date(2026, 1, 1) + dt.timedelta(days=rng.randrange(0, 200))
        reg_k = rng.randrange(0, 4)                 # registration day index
        reg = _day(base, reg_k)
        quiet_after = rng.randrange(1, 4)            # quiet nights after registration
        run = rng.randrange(2, 9)                    # would-RED nights
        if kind in ("U", "A"):
            words = [False] * (reg_k + 1 + quiet_after) + [True] * run
            want = [f"{Q} since {_day(base, reg_k + 1 + quiet_after)}"]
        elif kind == "S":
            words = [False] * reg_k + [True] * (1 + quiet_after + run)
            want = []
        elif kind == "H":
            words = [False] * (reg_k + 1 + quiet_after + run)
            want = []
        else:  # C: an episode, one quiet night, a restart
            first = reg_k + 1 + quiet_after
            words = [False] * first + [True] * run + [False] + [True] * 2
            want = [f"{Q} since {_day(base, first + run + 1)}"]
        rows = _rows(base, words)
        today = _day(base, len(words) - 1)
        st = SX.state(rows, [], today, {Q: reg})[Q]
        got = [k for k, _ in st.open]
        if got != want:
            fails.append({"world": i, "kind": kind, "want": want, "got": got})
            continue
        if kind != "A":
            continue
        key = want[0]
        caught = [{"question": Q, "key": key, "answer": "caught", "by": "PLANT", "on": today, "why": "plant"}]
        if not DC.gate(DC.by_exit(reg_change, SX.caught_by_question(caught)), history).adopted:
            fails.append({"world": i, "kind": "A", "what": "caught did not adopt"})
        false = [dict(caught[0], answer="false")]
        st_f = SX.state(rows, false, today, {Q: reg})[Q]
        adopted_f = DC.gate(DC.by_exit(reg_change, SX.caught_by_question(false)), history).adopted
        if adopted_f or st_f.false != 1 or st_f.open:
            fails.append({"world": i, "kind": "A", "what": "false", "adopted": adopted_f,
                          "false": st_f.false, "open": st_f.open})
        with tempfile.TemporaryDirectory() as tmp:
            try:
                SX.answer(tmp, Q, f"{Q} since 1999-01-01", "caught", by="PLANT", why="unraised key plant",
                          today=today, rows=rows, registered={Q: reg})
                fails.append({"world": i, "kind": "A", "what": "an unraised key was accepted"})
            except ValueError:
                pass
    return {"seed": seed, "worlds": WORLDS, "kinds": counts, "fails": fails, "holds": not fails}


def arm_l(live: Path) -> dict:
    from adaptive_apex.health import shadow_exit as SX
    rows = [r for r in SX.read_rows(str(live), [Q]) if r.get("question_id") == Q]
    today = max(str(r["run_on"])[:10] for r in rows)
    st = SX.state(rows, SX.read_answers(str(live)), today, {Q: SX.REGISTERED_ON[Q]})[Q]
    acts = []
    p = live / "data" / "governance" / "promotion_acts.jsonl"
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            acts.append(json.loads(line))
        except ValueError:
            pass
    would = re.compile(r"^SHADOW\b.{0,80}?it would read RED\b", re.S)
    disagree = []
    for r in rows:
        day = str(r["run_on"])[:10]
        if day <= "2026-10-29" or not would.match(str(r.get("detail") or "")):
            continue
        prior = [a for a in acts if str(a.get("t") or "")[:10] and str(a.get("t"))[:10] <= day]
        if not prior or prior[-1].get("kind") not in ("promotion_fail", "promotion_lost"):
            disagree.append(day)
    n_would = sum(1 for r in rows if would.match(str(r.get("detail") or "")))
    keys = [k for k, _ in st.open]
    holds = keys == [f"{Q} since 2026-10-30"] and st.false == 0 and not disagree
    return {"receipts": len(rows), "reading_day": today, "open_keys": keys, "false": st.false,
            "would_red_nights": n_would, "disagree": disagree, "holds": holds}


def arm_i() -> dict:
    from adaptive_apex.health.ledger import CheckReceipt
    from adaptive_apex.health.order_freshness import mechanical_receipt_keeps
    from adaptive_apex.health.receipt_findings import mechanical_findings

    def rec(checker):
        return CheckReceipt(run_on="2026-12-10", checker=checker, component_no=50,
                            component_label="Harness itself", question_id=Q, outcome="RED", seed=None,
                            inputs_note="mc_cl1298 arm I probe", detail="RED DAY: planted")
    cap, twin = rec("CAPABILITY"), rec("CORRECT")
    kept_cap, kept_twin = mechanical_receipt_keeps(cap), mechanical_receipt_keeps(twin)
    found, _tally = mechanical_findings([twin], [])
    return {"capability_kept": kept_cap, "twin_kept": kept_twin, "twin_findings": len(found),
            "holds": (kept_cap is False) and kept_twin and len(found) == 1}


def arm_d() -> dict:
    blob = subprocess.run(["git", "-C", str(ROOT), "rev-parse", f"HEAD:{PINNED_GATE}"],
                          capture_output=True, text=True).stdout.strip()
    runs = []
    for extra in ([], ["--seed", str(FRESH)]):
        p = subprocess.run([sys.executable, str(ROOT / PINNED_GATE)] + extra, cwd=str(ROOT),
                           capture_output=True, text=True, timeout=3600)
        runs.append({"args": extra, "rc": p.returncode, "tail": (p.stdout or "")[-600:]})
    return {"blob": blob, "blob_pinned": blob == PINNED_BLOB, "runs": runs,
            "holds": blob == PINNED_BLOB and all(r["rc"] == 0 for r in runs)}


def main(argv=None) -> int:
    from adaptive_apex.governance import prereg_feasibility as PF
    ap = argparse.ArgumentParser()
    ap.add_argument("live")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--skip-d", action="store_true", help="development only; a recorded run never skips D")
    a = ap.parse_args(argv)
    live = Path(a.live)
    from adaptive_apex.health import shadow_exit as SX
    n_live = len([r for r in SX.read_rows(str(live), [Q]) if r.get("question_id") == Q])
    feas = PF.require({"X_worlds": len(SEEDS) * WORLDS, "L_live_receipts": n_live,
                       "D_runs": 0 if a.skip_d else 2, "I_probes": 2})
    rec = {"gate": "scripts/mc_cl1298_promotion_line.py", "prereg": "0d463ca7", PF.BLOCK: feas,
           "X": [arm_x(s) for s in SEEDS], "L": arm_l(live), "I": arm_i()}
    rec["D"] = {"holds": None, "skipped": True} if a.skip_d else arm_d()
    verdict = {"P1_D": rec["D"]["holds"], "P2_X": all(x["holds"] for x in rec["X"]),
               "P3_L": rec["L"]["holds"], "P4_I": rec["I"]["holds"]}
    rec["verdict"] = verdict
    rec["green"] = all(v is True for v in verdict.values())
    text = json.dumps(rec, indent=1, sort_keys=True, default=str)
    print(json.dumps(verdict), "GREEN" if rec["green"] else "NOT GREEN")
    if a.record:
        if a.skip_d:
            raise SystemExit("a recorded run never skips arm D")
        from adaptive_apex.governance import gate_report
        out = ROOT / "artifacts" / "cl1298_promotion_line" / "gate_run1.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        print(gate_report.write_record(text + "\n", out))
    return 0 if rec["green"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
