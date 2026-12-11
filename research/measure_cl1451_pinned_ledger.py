"""R-CL1451-1 step 1 measurement (F35 / CL-1451, session A2, 2026-12-11): option A, C3 read on the ledger at each
gate's pre-registration commit. Runs each R-CL1007-1 gate UNCHANGED (harness as repaired at 2ac73998) with its one
ledger read, `(REPO / "MILESTONE_LEDGER.md").read_text`, served from `git show <prereg>:MILESTONE_LEDGER.md`, and
prints its criteria line beside the recorded run's. Reads only; writes nothing outside temp dirs.
"""
import contextlib, importlib, io, pathlib, subprocess, sys
REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
CASES = [("scripts.mc_r_cl1007_1_cue_and_dispositions", "c6cbfdb1", "research/f35_runs/mc_r_cl1007_1_run.txt"),
         ("scripts.mc_r_cl1007_1_run2", "e29a4e73", "research/f35_runs/mc_r_cl1007_1_run2.txt")]
orig = pathlib.Path.read_text
for mod, commit, rec in CASES:
    pinned = subprocess.run(["git", "show", f"{commit}:MILESTONE_LEDGER.md"], cwd=REPO, capture_output=True).stdout.decode("utf-8")
    target = REPO / "MILESTONE_LEDGER.md"
    def rt(self, *a, **k):
        return pinned if self == target else orig(self, *a, **k)
    pathlib.Path.read_text = rt
    try:
        g = importlib.import_module(mod)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = g.main()
    finally:
        pathlib.Path.read_text = orig
    now = [l for l in buf.getvalue().splitlines() if l.startswith("C1 ")]
    was = [l for l in (REPO / rec).read_text(encoding="utf-8").splitlines() if l.startswith("C1 ")]
    print(f"{mod} pinned to {commit}: rc {rc}")
    print("  now     :", now[-1] if now else "(no criteria line)")
    print("  recorded:", was[-1] if was else "(no criteria line)")
    print("  identical:", bool(now and was and now[-1] == was[-1]))
