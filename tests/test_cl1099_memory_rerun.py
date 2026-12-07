"""F118 / CL-1099, R-CL1099-1 (PROVISIONAL, O3b): a gate run that died on a MemoryError is rerun once, alone,
and read by what the rerun shows; at most MEMORY_RERUNS (2) reruns a release run; a second memory death, or one
past the cap, reads ERROR (fails, never GREEN, never a code RED). Any other failure stays RED (CL-997).

Four steps: research/R-CL1099-1-memoryerror-reading-four-steps.md (pre-registration 2 at 6568833a, gate
scripts/mc_r_cl1099_1_memory_rerun.py --policy o3b GREEN at ddd676ef). Plants are RED on 0de35cd3 (no rerun:
every memory death read RED); twins hold either way.
"""
from __future__ import annotations

from adaptive_apex.governance import release_gates as RG

GATE_SRC = ("import sys\n\n\ndef main():\n    print('VERDICT RED')\n    return 1\n\n\n"
            "if __name__ == '__main__':\n    raise SystemExit(main())\n")
MEM = "Traceback (most recent call last):\n  File \"x.py\", line 9, in main\nMemoryError"
NUMPY = ("Traceback (most recent call last):\n  File \"x.py\", line 9, in main\n"
         "numpy._core._exceptions._ArrayMemoryError: Unable to allocate 8.57 MiB for an array with shape (1,)")


def _release(tmp_path, names):
    (tmp_path / "scripts").mkdir(exist_ok=True)
    rels = []
    for n in names:
        rel = f"scripts/mc_{n}.py"
        (tmp_path / rel).write_text(GATE_SRC, encoding="utf-8")
        rels.append(rel)
    return rels


def _runner(script):
    """`script`: {gate rel: [result, result, ...]} served in order, one per run of that gate."""
    calls = {}

    def run(argv, cwd, timeout):
        g = argv[1]
        i = calls.get(g, 0)
        calls[g] = i + 1
        r = script[g][min(i, len(script[g]) - 1)]
        return {"seconds": 1.0, "out": r["tail"], **r}
    run.calls = calls
    return run


def _gates(rels):
    return {"gates": {r: "changed" for r in rels}}


# ---------------------------------------------------------------- plants (RED on 0de35cd3)

def test_plant_machine_death_then_green_reads_green_with_the_first_death_recorded(tmp_path):
    (g,) = _release(tmp_path, ["a"])
    run = _runner({g: [{"rc": 1, "tail": MEM}, {"rc": 0, "tail": "VERDICT GREEN"}]})
    res = RG.run_gates(tmp_path, _gates([g]), python="py", on="2026-12-07", runner=run, workers=1)
    assert res[g]["verdict"] == RG.GREEN
    assert run.calls[g] == 2
    assert "MemoryError" in res[g]["memory_rerun"]["first_last_line"]


def test_plant_numpy_form_is_a_memory_death(tmp_path):
    (g,) = _release(tmp_path, ["a"])
    run = _runner({g: [{"rc": 1, "tail": NUMPY}, {"rc": 0, "tail": "VERDICT GREEN"}]})
    res = RG.run_gates(tmp_path, _gates([g]), python="py", on="2026-12-07", runner=run, workers=1)
    assert res[g]["verdict"] == RG.GREEN and run.calls[g] == 2


def test_plant_a_second_memory_death_reads_error_never_red_or_green(tmp_path):
    (g,) = _release(tmp_path, ["a"])
    run = _runner({g: [{"rc": 1, "tail": MEM}, {"rc": 1, "tail": NUMPY}]})
    res = RG.run_gates(tmp_path, _gates([g]), python="py", on="2026-12-07", runner=run, workers=1)
    assert res[g]["verdict"] == RG.ERROR
    assert "memory" in res[g]["why"]


def test_plant_past_the_cap_a_memory_death_reads_error_without_a_rerun(tmp_path):
    rels = _release(tmp_path, ["a", "b", "c"])
    run = _runner({r: [{"rc": 1, "tail": MEM}, {"rc": 0, "tail": "VERDICT GREEN"}] for r in rels})
    res = RG.run_gates(tmp_path, _gates(rels), python="py", on="2026-12-07", runner=run, workers=1)
    reruns = sum(run.calls[r] - 1 for r in rels)
    assert reruns == RG.MEMORY_RERUNS == 2
    assert sorted(res[r]["verdict"] for r in rels) == [RG.ERROR, RG.GREEN, RG.GREEN]
    assert res[rels[2]]["verdict"] == RG.ERROR and "budget" in res[rels[2]]["why"]   # gate-name order


# ---------------------------------------------------------------- twins (GREEN on 0de35cd3 and after)

def test_twin_a_real_red_is_not_rerun_and_stays_red(tmp_path):
    (g,) = _release(tmp_path, ["a"])
    run = _runner({g: [{"rc": 1, "tail": "VERDICT RED (3 of 4 invariants)"}]})
    res = RG.run_gates(tmp_path, _gates([g]), python="py", on="2026-12-07", runner=run, workers=1)
    assert res[g]["verdict"] == RG.RED and run.calls[g] == 1


def test_twin_a_crash_on_another_exception_stays_red(tmp_path):
    (g,) = _release(tmp_path, ["a"])
    run = _runner({g: [{"rc": 1, "tail": "Traceback (most recent call last):\nKeyError: 'MemoryError'"}]})
    res = RG.run_gates(tmp_path, _gates([g]), python="py", on="2026-12-07", runner=run, workers=1)
    assert res[g]["verdict"] == RG.RED and run.calls[g] == 1


def test_twin_green_is_run_once(tmp_path):
    (g,) = _release(tmp_path, ["a"])
    run = _runner({g: [{"rc": 0, "tail": "VERDICT GREEN"}]})
    res = RG.run_gates(tmp_path, _gates([g]), python="py", on="2026-12-07", runner=run, workers=1)
    assert res[g]["verdict"] == RG.GREEN and run.calls[g] == 1


def test_twin_the_gate_src_is_a_run_gate():
    assert RG.signal_of(GATE_SRC)["kind"] == "RUN"
