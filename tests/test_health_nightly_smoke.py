"""I37 HC-NIGHTLY-SMOKE — the real nightly runs end to end in a copy of the
estate, every suite run.

THE GAP, NAMED (R3). No test executed `scripts/run_health_checker.py`'s
``main``: its steps were tested as modules, and a call that only exists in
the runner — ``ledger.rows()`` on a ledger whose reader is ``receipts()``
(addendum 543) — shipped through four green suites until the benchmark's
control run crashed on it. The static pin
(`tests/test_health_nightly_attributes_resolve.py`) catches that one shape.
This runs the thing.

It uses the benchmark's own estate copy (`make_estate_copy`: the data stores,
never `secrets`, `.git`, `legend`) and runs the nightly as a subprocess the
way the 02:30 task does — fixed seed, run day threaded in — then asserts a
clean exit and that the copy's harness ledger gained receipts for that day
from the mechanical checkers. The live estate is never touched; the copy is
removed.

Cost: ~~one estate copy (~5 s) and one nightly (~50 s measured 2026-10-03).~~ *(Dated note,
2026-11-20, F118 / CL-909, session A7: measured on wt-A7, unlinked, a copy took 13-16 s and the
nightly 783 s, 351 s once `artifact_records` read its blobs through one git process; against the
live stores, as a close's linked tree runs it, the copy took 77 s and the nightly 606 s.
research/R-CL909-nightly-smoke-budget.md.)* Deliberate;
the subprocess carries its own ~~14-minute~~ timeout, ~~NIGHTLY_BUDGET_S (CL-597)~~ *(struck
2026-12-04, CL-932: the nightly runs through `test_deadline.guarded_run` inside the per-test deadline
less CLEANUP_S, and a cut names the step it was in; see CLEANUP_S below).*
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

from adaptive_apex.governance import git_env
from adaptive_apex.governance import test_deadline
from adaptive_apex.health import benchmark as bm

REPO = Path(__file__).resolve().parents[1]
NIGHTLY = REPO / "scripts" / "run_health_checker.py"



#: The nightly's budget inside this test (F118 / CL-597, session A7, 2026-11-16). Derived from data
#: by addendum 984's rule, 3x a solo run: this test measured 368 s solo on 2026-11-16 (other
#: sessions' work running), so 1,105 s. ~~840 s~~ was under the 914-915 s the nightly took under
#: promotion load (CL-399's run, e57bf3be, base and built alike), so it timed out on unchanged code.
#: *Dated note, 2026-11-20 (F118 / CL-909, session A7):* the 368 s base was 2026-11-16's FASTEST row in
#: data/governance/test_durations.jsonl (that day 368 / 531 / 771 s), so 1,105 s was never 3x a typical
#: run (CL-932). Not changed by CL-909: against the live stores the nightly now takes 606 s, so 1,105 s
#: is 1.8x there, and any new figure goes through the four steps (research/R-CL909-nightly-smoke-budget.md).
#: ~~NIGHTLY_BUDGET_S = 1105~~ *(struck 2026-12-04, F118 / CL-932, session A7, PROVISIONAL R-CL932-1,
#: research/R-CL932-nightly-smoke-budget-options.md sections 4-7; gate d0f7bc5a PASSED at 97dd9d79:)* the
#: bound is no longer a speed budget. 82 post-fix runs: 18 whole-test runs over 1,105 s and 2 timeouts, the
#: nightly alone 931 s on 2026-12-04 with 113 s of steps added since the fix. And the piped
#: `subprocess.run(timeout=)` did not end a child that held its pipe (the gate's H1). The nightly now runs
#: through `test_deadline.guarded_run` inside what is left of the per-test deadline, less CLEANUP_S. A slowed
#: nightly is the per-step budget's to catch (F275-NIGHTLY-STEP-BUDGET, drafted, not built), not this test's.
#: CLEANUP_S: derived from data, 2x the worst of three measured cleanups (kill, read, remove a real estate
#: copy: 69.9 s, 58.6 s, 59.3 s), rounded up to 10 s; the factor 2 is a priori (Berndt's cap, the note §5).
CLEANUP_S = 140

def _remove(path: str) -> None:
    def retry(func, target, _exc):
        try:
            os.chmod(target, 0o700)
            func(target)
        except OSError:
            pass
    shutil.rmtree(path, onerror=retry)


def test_the_real_nightly_runs_clean_in_an_estate_copy():
    t0 = time.monotonic()
    scratch = tempfile.mkdtemp(prefix="hc_smoke_")
    work = os.path.join(scratch, "estate")
    try:
        bm.make_estate_copy(str(REPO), work)
        assert not os.path.exists(os.path.join(work, "secrets"))
        # CL-358 (2026-10-23): the copy gets its OWN repository and the child
        # NO GIT_DIR. With GIT_DIR naming the live .git, a harness inside the
        # nightly committed "base" to the live branch (fb81af0).
        git_env.private_clone(REPO, work)
        run_on = "2026-10-03"
        env = git_env.scrubbed(GIT_OPTIONAL_LOCKS="0", PYTHONIOENCODING="utf-8",
                               PYTHONDONTWRITEBYTECODE="1")
        bound = test_deadline.remaining_s(time.monotonic() - t0, CLEANUP_S)
        r = test_deadline.guarded_run([sys.executable, str(NIGHTLY), "--run-on", run_on, "--seed", "7"],
                                      cwd=work, env=env, bound_s=bound, wall=time.time)
        assert r["rc"] == 0, (f"the nightly did not run cleanly (rc {r['rc']}, "
                              f"{'CUT at its bound of ' + str(bound) + ' s' if r['timed_out'] else 'exited'} "
                              f"after {r['seconds']} s); where its time went: {test_deadline.nightly_reading(r)}\n"
                              f"{r['out'][-1500:]}")
        ledger = os.path.join(work, "data", "health", "harness_ledger.jsonl")
        tonight = [json.loads(l) for l in open(ledger, encoding="utf-8") if l.strip()]
        tonight = [x for x in tonight if x.get("run_on") == run_on]
        checkers = {x.get("checker") for x in tonight}
        assert len(tonight) > 100, f"only {len(tonight)} receipts for {run_on}"
        for must in ("CORRECT", "GROUNDED", "ALIVE", "PRODUCTIVE", "HARMONY"):
            assert must in checkers, f"no {must} receipt tonight: {sorted(checkers)}"
        # the questions wired today are asked, not just importable
        qids = {x.get("question_id") for x in tonight}
        for q in ("HC.false_alarms", "HC.authority", "HC.read_attest", "SYS.reconcile",
                  "HC.freshness", "Q17.C1.drill", "SYS.P7"):
            assert q in qids, f"{q} was not asked"
        assert os.path.exists(os.path.join(work, "data", "health", "freeze_board.json"))
        assert os.path.exists(os.path.join(work, "data", "health", "effective_outcomes.json"))
    finally:
        _remove(scratch)
