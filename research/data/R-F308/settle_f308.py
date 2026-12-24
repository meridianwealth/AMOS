"""F308 (session A9, 2026-12-24): mark CL-1322, CL-1323, CL-1324 with their evidence. Pattern of
research/cl1591/settle_cl1591.py: the vault working copy and HEAD under the door's lock, writing the
HEAD-plus-mine blob. Usage: settle_f308.py BLOB_OUT"""
import subprocess, sys
sys.path.insert(0, ".")
from adaptive_apex.governance import fault_intake as FI, git_env as GE
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
from pathlib import Path
V = vault_root(); REL = "05-build/open-items.md"; P = V / REL
COMMON = "(session A9, F308-ENGINE-ORACLES, commit 1ce73e36, ledger addendum 2064)"
CELLS = {
 "CL-1322": f"~~OPEN~~ DONE 2026-12-24 {COMMON}: tests/fixtures/f308_engine_golden.json pins every close-only family's backtest returns (exact float-hex digest) and three paper families' equity, trades and path on a committed fixture series; tests/test_f308_engine_golden.py fails naming each moved output, and regenerating is the deliberate `py -3.14 tests/test_f308_engine_golden.py --regen` (plants: one-ulp macd and a 1% side-cost change, both caught). `promotion.gate_record`'s replay block now carries `legs` (measured, CHANGED, UNCHANGED, UNMEASURED): 42 of 42 failed promotions had recorded `changed: []` with no count. A change detector and a record; nothing blocks a release or decides a verdict, so no governance threshold is proposed. Note research/R-F308-engine-oracles.md. Residual: none in this row (CL-1696, logged by this build, is the replay lists' own key split)",
 "CL-1323": f"~~OPEN~~ DONE 2026-12-24 {COMMON}: the row's words were corrected (note section 1): `loop_tester.main` IS called by tests, over a stubbed cycle; what no test did is run the stages together. tests/test_f308_tester_cycle_e2e.py runs twelve real tester cycles (real `one_cycle`, `run_stations`, `t1_paper_run.main` in process, `forward_learning`) on a planted estate rooted at each module's own path constants, and asserts the forward intake emits what T1 wrote; a moved-telemetry plant (T1 exits 0 and trades) is caught. LEFTOVERS: the creation loop run end to end, CL-1697. Residual: CL-1697",
 "CL-1324": f"~~OPEN~~ DONE 2026-12-24 {COMMON}: tests/test_f308_engine_metamorphic.py holds every SINGLE family to a class (CLOSE_ONLY, CALENDAR, AUX, QUIET; an unclassified family fails) and the close-only families to M1 prices x2 (bit-exact, Goldberg 1991), M2 x3 (1e-12), M3 dates +7d, M4 two-instrument additivity, each with power (trades > 0); the paper engine to P1 x2 and P2 bar-by-bar equals one step. Measured first (research/data/R-F308): every relation holds on today's code over the fixture and BTC's 2,958 bars, the six date-shift breaks being exactly the aux and calendar families; four plants (absolute level, dated rule, cross-instrument leak, re-step) caught. Residual: none in this row (the five QUIET and six AUX families are named UNEXERCISED, not held)",
}
NEW_ROWS = ("CL-1696", "CL-1697")    # logged by this build; HEAD may lack them, the working copy has them


def add_rows(text, wc):
    """HEAD plus each new row this build logged, placed after the line it follows in the working copy."""
    L, W = text.split("\n"), wc.split("\n")
    for row in NEW_ROWS:
        if any(l.startswith(f"| **{row}** |") for l in L):
            continue
        k = next(i for i, l in enumerate(W) if l.startswith(f"| **{row}** |"))
        j = max(i for i, l in enumerate(L) if l == W[k - 1])
        L.insert(j + 1, W[k])
    return "\n".join(L)


def edit(text):
    L = text.split("\n")
    for row, cell in CELLS.items():
        h = [i for i, l in enumerate(L) if l.startswith(f"| **{row}** |")]
        assert len(h) == 1 and L[h[0]].rstrip().endswith("| OPEN |"), (row, h)
        L[h[0]] = L[h[0]].rstrip()[: -len("| OPEN |")] + f"| {cell} |"
    return "\n".join(L)


with FI.door_lock(FI.DOOR_LOCK):
    st = P.stat().st_mtime_ns; wc = P.read_bytes().decode("utf-8")
    head = subprocess.run(["git", "-C", str(V), "rev-parse", "HEAD"], capture_output=True, text=True,
                          env=GE.scrubbed()).stdout.strip()
    ht = subprocess.run(["git", "-C", str(V), "show", f"{head}:{REL}"], capture_output=True,
                        env=GE.scrubbed()).stdout.decode("utf-8")
    wa, ha = edit(wc), edit(add_rows(ht, wc))
    if P.stat().st_mtime_ns != st: raise SystemExit("working copy moved under the lock")
    write_bytes(Path(sys.argv[1]), ha.encode("utf-8")); write_bytes(P, wa.encode("utf-8"))
print(head)
