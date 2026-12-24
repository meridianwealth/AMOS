"""F118 / CL-423 (RULED by Hussain, ledger addendum 950): nine gates carry a
declared, dated per-gate budget, twice the runtime measured 2026-10-28; every
other gate keeps `TIMEOUT_S`, and a gate past its budget still reads TIMEOUT.
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.governance import release_gates as G

GATE = ("import sys\n\n\ndef main():\n    return 0 if len(sys.argv) > 99 else 1\n\n\n"
        "if __name__ == '__main__':\n    sys.exit(main())\n")


def _release(tmp_path, names):
    for n in names:
        p = tmp_path / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(GATE, encoding="utf-8")
    return {"gates": {n: "test" for n in names}, "changed_modules": ["adaptive_apex/x.py"],
            "ungated": [], "gated": [], "harness_changed": False}


def _recording_runner(seen):
    def run(argv, cwd, timeout):
        seen[argv[1]] = timeout
        return {"rc": 0, "tail": "ok", "seconds": 0.0}
    return run


def test_the_nine_named_gates_get_their_declared_budget_and_every_other_gate_the_default(tmp_path):
    named = sorted(G.GATE_BUDGETS_S)
    other = "scripts/mc_unbudgeted.py"
    sel = _release(tmp_path, [*named, other])
    seen = {}
    out = G.run_gates(tmp_path, sel, python="py", on="2026-10-28", runner=_recording_runner(seen))
    # ~~9~~ -> 11, dated 2026-10-28 (session prod-49): mc_cl242_sitting_reach and
    # mc_f56_done_credit budgeted under the same rule on Hussain's "yes" (relayed
    # by amos-assistant); the criterion below is unchanged
    # ~~11~~ -> 12, dated 2026-10-28 (session prod-07): mc_f21_commit_route
    # budgeted under the same rule on prod-18's measurement; criterion unchanged
    # ~~12~~ -> 13, dated 2026-10-28 (session prod-07): mc_cl410_series_clock
    # budgeted under the same rule on this session's measurement; criterion unchanged
    # ~~13~~ -> 14, dated 2026-10-29 (session prod-07): mc_cl415_sibling_identity
    # budgeted under the same rule on this session's measurement; criterion unchanged
    # ~~14~~ -> 16, dated 2026-10-29 (session prod-07): mc_cl404_receipt_chain_anchor
    # and mc_cl409_g4_intraday budgeted under addendum 984's rule on this session's
    # solo measurements; criterion unchanged
    # ~~16~~ -> 20, dated 2026-11-04 (session prod-f7): mc_cl416_clock_joins, mc_f100_vault_readers,
    # mc_f109_adopt_authority and mc_f36_stage_report_notes budgeted under addendum 984's rule on this
    # session's loaded measurements; criterion unchanged
    # ~~20~~ -> 21, dated 2026-11-04 (session prod-f7): mc_f66b_scratch_and_sites on the same footing
    # ~~21~~ -> 20, the same day: mc_f100_vault_readers struck, its measurement was of a run that tested nothing
    # ~~20~~ -> 21, dated 2026-11-10 (session prod-21, F118): mc_uu_finder budgeted under addendum 984's rule
    # on this session's solo measurement (1160 s); criterion unchanged
    # ~~21~~ -> 22, dated 2026-11-16 (session A7, F118 / CL-562): mc_f100_vault_readers budgeted under
    # addendum 984's rule on a run to the end, GREEN, 2409.8 s (loaded, not solo); criterion unchanged
    # ~~22~~ -> 23, dated 2026-11-18 (session A6, F74 / CL-832): mc_f91_session_accountability budgeted under
    # addendum 984's rule on a run to the end, GREEN, 936.2 s (loaded, not solo); criterion unchanged
    # ~~23~~ -> 26, dated 2026-11-19 (session A6, F74 / CL-855): mc_cl460_label_drift, mc_cl686_vintage_residue and
    # mc_f87_occasion_window budgeted under addendum 984's rule on runs to the end, GREEN (loaded); criterion unchanged
    # ~~26~~ -> 28, dated 2026-12-03 (session A6, F120): mc_cl616_robust_szz and mc_cl894_world_inputs budgeted under
    # addendum 984's rule on one SOLO run each, GREEN, R-CL958-2 RATIFIED in addendum 1542; criterion unchanged
    # ~~28~~ -> 47, dated 2026-12-14 (session A4, F118 / CL-1093): the 19 gates that read GREEN alone in A7's solo
    # record (research/measure_cl1093_solo_2026-12-07.out.jsonl) budgeted under addendum 984's rule; criterion
    # unchanged
    # ~~47~~ -> 48, dated 2026-12-18 (session A4, F118 / CL-1093): mc_cl226_inflight_poll budgeted under addendum
    # 984's rule on its uncapped solo run (research/measure_cl1093_solo_2026-12-18_uncapped.out.jsonl); cl404's
    # budget re-measured on the same record; criterion unchanged
    # ~~48~~ -> 49, dated 2026-12-18 (session A4, F118 / CL-1093): mc_cl730_one_hand budgeted under addendum 984's
    # rule on its solo run after its mutant repair (research/measure_cl1093_solo_2026-12-18_cl730.out.jsonl);
    # criterion unchanged
    # ~~49~~ -> 57, dated 2026-12-22 (session A4, F118 / CL-1094 + CL-1148): the 8 gates that read GREEN alone in
    # research/cl1094/solo_2026-12-21.out.jsonl budgeted under addendum 984's rule; criterion unchanged
    # ~~57~~ -> 58, dated 2026-12-24 (session A4, F118 / CL-1148): mc_cl245_weekly_cadence budgeted under addendum
    # 984's rule on its solo run (research/cl1094/solo_2026-12-24.out.jsonl), an accepted RED as cl410; criterion
    # unchanged
    assert len(named) == 58
    for g in named:
        assert seen[g] == G.GATE_BUDGETS_S[g] == out[g]["budget_s"] > G.TIMEOUT_S
    assert seen[other] == G.TIMEOUT_S == out[other]["budget_s"]


def test_each_budget_is_three_times_its_dated_measurement_rounded_up():
    """The provenance is on the line: each budget's comment carries the
    measured runtime and the date it was recorded, and the budget is that
    figure times `BUDGET_MULTIPLE`, rounded up.

    *(Dated note, 2026-10-29, session prod-07: this test was
    `test_each_budget_is_twice_its_dated_measurement_rounded_up`; the multiple
    went from two to THREE by Hussain's ruling of option (C), ledger addendum
    984 (CL-423). Re-pointed by that ruling, not to fit a build; the
    measurements are unchanged and each now carries its date.)*"""
    import math
    import re
    src = Path(G.__file__).read_text(encoding="utf-8")
    pairs = re.findall(r'"(scripts/mc_\w+\.py)": (\d+),\s+# measured ([\d.]+) s, '
                       r'recorded (\d{4}-\d\d-\d\d)', src)
    assert G.GATE_BUDGETS_MEASURED_ON == "2026-10-28"
    assert G.BUDGET_MULTIPLE == 3
    assert {g for g, _, _, _ in pairs} == set(G.GATE_BUDGETS_S)
    for g, budget, measured, day in pairs:
        assert day >= G.GATE_BUDGETS_MEASURED_ON
        assert int(budget) == G.GATE_BUDGETS_S[g] == math.ceil(3 * float(measured))


def test_plant_a_budgeted_gate_past_its_budget_still_reads_timeout_and_fails(tmp_path):
    g = sorted(G.GATE_BUDGETS_S)[0]
    sel = _release(tmp_path, [g])

    def slow(argv, cwd, timeout):
        return {"rc": None, "timed_out": True, "tail": "TIMEOUT", "seconds": float(timeout)}
    out = G.run_gates(tmp_path, sel, python="py", on="2026-10-28", runner=slow)
    assert out[g]["verdict"] == G.TIMEOUT
    assert G.reading(sel, out)["status"] == G.FAIL


# ---------------------------------------------------------------- CL-423 (C)
# RULED by Hussain, ledger addendum 984: the budgeted gates run at most TWO at
# a time ACROSS sessions, taken in the gate runner (session prod-07).
import subprocess
import sys
import threading
import time


def _counting_runner(state, hold=0.3):
    lock = threading.Lock()

    def run(argv, cwd, timeout):
        # COUNTS, not a set of names: two runs run the SAME gate names at once
        g = argv[1]
        budgeted = g in G.GATE_BUDGETS_S
        with lock:
            state["now_b"] = state.get("now_b", 0) + budgeted
            state["now_all"] = state.get("now_all", 0) + 1
            state["max_budgeted"] = max(state["max_budgeted"], state["now_b"])
            state["max_all"] = max(state["max_all"], state["now_all"])
        time.sleep(hold)
        with lock:
            state["now_b"] -= budgeted
            state["now_all"] -= 1
            state.setdefault("done", []).append(g)
        return {"rc": 0, "tail": "ok", "seconds": hold}
    return run


def _holder(slot_dir, n, seconds):
    """A SEPARATE process (another session) holding `n` slots for `seconds`."""
    code = ("import sys, time\n"
            "from contextlib import ExitStack\n"
            "from adaptive_apex.governance import release_gates as G\n"
            "with ExitStack() as st:\n"
            f"    for _ in range({n}):\n"
            f"        st.enter_context(G.gate_slot(sys.argv[1], cap={n}, poll=0.05))\n"
            "    print('held', flush=True)\n"
            f"    time.sleep({seconds})\n")
    p = subprocess.Popen([sys.executable, "-c", code, str(slot_dir)], cwd=str(Path(G.__file__).parents[2]),
                         stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "held"
    return p


def test_plant_two_runs_sharing_the_slots_never_run_more_than_two_budgeted_gates(tmp_path, monkeypatch):
    """A release build and a hand-off close (two `run_gates` calls) share one
    slot directory: across both, no more than two budgeted gates at once."""
    monkeypatch.setattr(G, "SLOT_POLL_S", 0.02)
    named = sorted(G.GATE_BUDGETS_S)
    sel = _release(tmp_path / "rel", named[:6])
    slots = tmp_path / "slots"
    state = {"now": set(), "max_budgeted": 0, "max_all": 0}
    run = _counting_runner(state)
    outs = []
    ts = [threading.Thread(target=lambda: outs.append(G.run_gates(
        tmp_path / "rel", sel, python="py", on="2026-10-29", runner=run, workers=4, slots=slots, cap=2)))
        for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert state["max_budgeted"] == 2           # the cap binds, and is reached
    assert len(state["done"]) == 12
    for out in outs:
        assert all(r["verdict"] == G.GREEN and r["slot"] in (0, 1) for r in out.values())


def test_twin_with_no_slots_the_runner_takes_none_and_runs_as_before(tmp_path):
    """The seam: an injected runner and no `slots` takes no slot, so a unit
    test never touches the real slot directory."""
    named = sorted(G.GATE_BUDGETS_S)
    sel = _release(tmp_path, named[:3])
    out = G.run_gates(tmp_path, sel, python="py", on="2026-10-29",
                      runner=_recording_runner({}))
    assert all("slot" not in r for r in out.values())


def test_plant_a_budgeted_gate_waits_while_another_process_holds_both_slots(tmp_path, monkeypatch):
    """Across sessions: another PROCESS holds both slots; the budgeted gate
    waits for one and records the wait, and the unbudgeted gates beside it
    are not held up."""
    monkeypatch.setattr(G, "SLOT_POLL_S", 0.05)
    g = sorted(G.GATE_BUDGETS_S)[0]
    plain = ["scripts/mc_plain_a.py", "scripts/mc_plain_b.py"]
    sel = _release(tmp_path / "rel", [g, *plain])
    slots = tmp_path / "slots"
    holder = _holder(slots, 2, 3.0)
    state = {"now": set(), "max_budgeted": 0, "max_all": 0}
    try:
        out = G.run_gates(tmp_path / "rel", sel, python="py", on="2026-10-29",
                          runner=_counting_runner(state, hold=0.1), workers=4, slots=slots, cap=2)
    finally:
        holder.wait(timeout=30)
    assert out[g]["slot_wait_s"] >= 1.5
    assert state["done"][-1] == g                # the plain gates finished while it waited
    assert all(out[p]["verdict"] == G.GREEN and "slot" not in out[p] for p in plain)


def test_twin_a_dead_holder_frees_its_slot(tmp_path):
    """The OS releases a slot when its holder dies, so a crashed session never
    holds the cap."""
    slots = tmp_path / "slots"
    holder = _holder(slots, 2, 600)
    holder.kill()
    holder.wait(timeout=30)
    t0 = time.monotonic()
    with G.gate_slot(slots, cap=2, poll=0.05) as i:
        assert i in (0, 1)
    assert time.monotonic() - t0 < 10


def test_the_default_slot_directory_is_beside_the_live_tree_outside_the_repository():
    from adaptive_apex.governance import live_root as LR
    d = G.slot_dir()
    lr = LR.live_root()
    assert d == lr.parent / "gate-slots" / lr.name
    assert lr not in d.parents                  # no store is born under data/
