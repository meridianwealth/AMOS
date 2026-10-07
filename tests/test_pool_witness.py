"""CL-88 — the pool witness: did THIS run write into the counted-trials pool?

Two-way throughout: every plant that must read not-untouched has a healthy
twin on the same path that must read untouched. The weekly-run tests drive
the pool changing DURING the run — the case the old test's comment named
("a pool that changed during the run is RED") and never exercised.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_apex.research import cost_sensitivity as cs
from adaptive_apex.research import pool_witness as pw

REPO = Path(__file__).resolve().parents[1]

LOOP_ROW = ('{"event": "REGISTERED", "trial_id": "BG-S-BG-19361", "date": "2026-10-06", '
            '"trial_type": "held-out batch", "basis": "background sweep: S-BG-19361"}\n')
RUN_ROW = ('{"event": "REGISTERED", "trial_id": "BG-CF-2026-10-07/rt20-123-00000042", '
           '"date": "2026-10-07", "trial_type": "held-out batch", "basis": "x"}\n')
EST_ROW = ('{"event": "REGISTERED", "trial_id": "ESTIMATOR-CONFIG-24-7-DAILY-2026-10-07", '
           '"date": "2026-10-07", "trial_type": "estimator config", "basis": "R-CL-19"}\n')
PROVEN = {"workers": 8, "proven": True}


def _pool(tmp_path, text=LOOP_ROW * 3):
    p = tmp_path / "kc4_pool.jsonl"
    p.write_text(text, encoding="utf-8")
    return p


def _append(p, text):
    with p.open("a", encoding="utf-8") as fh:
        fh.write(text)


# ------------------------------------------------------------- detection

def test_the_loops_appends_during_the_run_leave_it_untouched_where_the_digest_went_red(tmp_path):
    p = _pool(tmp_path)
    before, sha = pw.mark(p), cs.sha256_of(p)
    _append(p, LOOP_ROW * 4)
    w = pw.witness(p, before)
    assert w["untouched"] is True and w["foreign_rows"] == 4 and w["run_rows"] == 0
    assert cs.sha256_of(p) != sha                       # the old proof's false RED


def test_a_row_carrying_the_runs_marker_is_a_leak_and_is_named(tmp_path):
    p = _pool(tmp_path)
    before = pw.mark(p)
    _append(p, LOOP_ROW + RUN_ROW + LOOP_ROW)
    w = pw.witness(p, before, isolation=PROVEN)        # a proof does not excuse a marked row
    assert w["untouched"] is False and w["run_rows"] == 1
    assert "BG-CF-2026-10-07/rt20-123-00000042" in w["run_row_ids"] and "LEAK" in w["reason"]


@pytest.mark.parametrize("damage", ["rewrite", "truncate", "vanish"])
def test_history_rewritten_truncated_or_gone_is_not_untouched(tmp_path, damage):
    p = _pool(tmp_path)
    before = pw.mark(p)
    if damage == "rewrite":
        p.write_text(LOOP_ROW.replace("19361", "19362") + LOOP_ROW * 2, encoding="utf-8")
    elif damage == "truncate":
        p.write_text(LOOP_ROW * 2, encoding="utf-8")
    else:
        p.unlink()
    w = pw.witness(p, before)
    assert w["untouched"] is False and w["history_intact"] is False


def test_the_unmarked_kind_fails_closed_without_a_proof_and_passes_under_one(tmp_path):
    p = _pool(tmp_path)
    before = pw.mark(p)
    _append(p, EST_ROW)
    assert pw.witness(p, before)["untouched"] is False
    w = pw.witness(p, before, isolation=PROVEN)
    assert w["untouched"] is True and w["unmarked_kind_rows"] == 1


def test_a_line_in_flight_is_never_parsed_and_a_mark_taken_mid_write_stays_a_prefix(tmp_path):
    p = _pool(tmp_path)
    _append(p, LOOP_ROW[:20])                           # in flight at the mark
    before = pw.mark(p)
    assert before.rows == 3
    _append(p, LOOP_ROW[20:] + LOOP_ROW[:10])           # completes; another starts
    w = pw.witness(p, before)
    assert w["untouched"] is True and w["foreign_rows"] == 1 and w["in_flight_bytes"] == 10


def test_an_appended_complete_line_that_does_not_parse_is_not_untouched(tmp_path):
    p = _pool(tmp_path)
    before = pw.mark(p)
    _append(p, '{"event": "REG\n')
    assert pw.witness(p, before)["untouched"] is False


def test_the_marker_is_a_token_and_the_live_pool_carries_none_of_it():
    assert pw.is_run_row('"trial_id": "CF-x"') and pw.is_run_row('"basis": "for BG-CF-2026"')
    assert not pw.is_run_row('"trial_id": "ABCF-1"') and not pw.is_run_row('"x": "S_CF-1"')
    live = REPO / "data" / "trials" / "kc4_pool.jsonl"
    if not live.exists():
        pytest.skip("no live pool in this checkout")
    with live.open("rb") as fh:
        assert not any(pw.is_run_row(l.decode("utf-8", "replace")) for l in fh)


def test_an_empty_set_of_proofs_is_not_a_proof():
    assert pw.combine_proofs([])["proven"] is False
    assert pw.combine_proofs([{"proven": True}, {"proven": False, "pid": 9}])["proven"] is False
    assert pw.combine_proofs([{"proven": True}, {"proven": True}])["proven"] is True


# ------------------------------------------------------------- prevention

_CHILD = r'''
import json, os, sys
sys.path.insert(0, sys.argv[3])
from adaptive_apex.research import pool_witness as pw
live, target = sys.argv[1], sys.argv[2]
pw.install_open_audit(live)
out = {}
for name in ("open", "os_open"):
    try:
        if name == "open":
            with open(target, "a") as fh: fh.write("x\n")
        else:
            fd = os.open(target, os.O_WRONLY | os.O_APPEND); os.write(fd, b"x\n"); os.close(fd)
        out[name] = "landed"
    except pw.LivePoolWriteRefused:
        out[name] = "refused"
with open(live) as fh: fh.read()
out["read"] = "landed"
print(json.dumps(out))
'''


def test_the_audit_hook_refuses_writes_to_the_live_pool_and_lets_the_scratch_land(tmp_path):
    live = tmp_path / "live.jsonl"
    live.write_text(LOOP_ROW, encoding="utf-8")
    scratch = tmp_path / "scratch.jsonl"
    scratch.write_text("", encoding="utf-8")
    run = lambda t: json.loads(subprocess.run(
        [sys.executable, "-c", _CHILD, str(live), str(t), str(REPO)],
        capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()[-1])
    assert run(live) == {"open": "refused", "os_open": "refused", "read": "landed"}
    assert live.read_text(encoding="utf-8") == LOOP_ROW
    assert run(scratch) == {"open": "landed", "os_open": "landed", "read": "landed"}
    assert scratch.read_text(encoding="utf-8") == "x\nx\n"


# ------------------------------------------------------------- the weekly run

def _weekly(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "cost_sensitivity_weekly", REPO / "scripts" / "cost_sensitivity_weekly.py")
    w = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(w)
    ls = tmp_path / "data" / "loop_state"
    ls.mkdir(parents=True)
    (ls / "bg_progress.jsonl").write_text("", encoding="utf-8")
    pool = tmp_path / "data" / "trials" / "kc4_pool.jsonl"
    pool.parent.mkdir(parents=True)
    pool.write_text(LOOP_ROW, encoding="utf-8")
    monkeypatch.setattr(w, "REPO", tmp_path)
    monkeypatch.setattr(w, "POOL", pool)
    monkeypatch.setattr(w, "PROGRESS", ls / "bg_progress.jsonl")
    monkeypatch.setattr(w, "LATEST", tmp_path / "data" / "health" / "cost_sensitivity_latest.json")
    monkeypatch.setattr(w, "THROUGHPUT_REF", tmp_path / "nope.json")
    return w, pool


@pytest.mark.parametrize("written,isolation,untouched", [
    (LOOP_ROW * 5, PROVEN, True),            # the loop appended mid-run: a normal night
    (RUN_ROW, PROVEN, False),                # the run's own row landed in the live pool
    (EST_ROW, PROVEN, True),                 # the unmarked kind, under a proven isolation
    (EST_ROW, None, False),                  # the same row, from a runner with no proof
])
def test_the_weekly_run_reads_a_pool_changing_during_it(tmp_path, monkeypatch,
                                                        written, isolation, untouched):
    w, pool = _weekly(tmp_path, monkeypatch)

    def stub_rejudge(cost, tag, limit, run_on, workers, seed):
        with pool.open("a", encoding="utf-8") as fh:
            fh.write(written)
        return {"tally": {"judged": 0, "final_pass": 0}, "elapsed_s": 0.1,
                **({"isolation": isolation} if isolation else {})}

    s = w.run_once(run_on="2026-10-07", budget_s=2_000.0, workers=8, dry_run=False,
                   sample_seed=7, rejudge=stub_rejudge)
    assert s["kc4_pool"]["untouched"] is untouched
    assert s["kc4_pool"]["witness"]["history_intact"] is True
    line = cs.one_line(s)
    assert f"untouched={untouched}" in line
    if not untouched:
        assert s["kc4_pool"]["witness"]["reason"] in line


def test_a_dry_run_with_the_loop_appending_is_untouched(tmp_path, monkeypatch):
    w, pool = _weekly(tmp_path, monkeypatch)
    _append(pool, LOOP_ROW)                             # an append before the run starts
    s = w.run_once(run_on="2026-10-07", budget_s=0.0, workers=8, dry_run=True, sample_seed=7)
    assert s["kc4_pool"]["untouched"] is True
    assert s["kc4_pool"]["witness"]["isolation"]["points"] == 0


# ------------------------------------------------------------- wiring

def test_the_rejudge_workers_install_the_hook_and_fail_closed_unproven():
    src = (REPO / "scripts" / "counterfactual_cost_rejudge.py").read_text(encoding="utf-8")
    init = src.split("def _init_worker")[1].split("\ndef ")[0]
    assert "pw.install_open_audit(live_pool)" in init
    assert init.index("live_pool = str(lb.POOL)") < init.index("redirect_loop_paths(lb, scratch_dir)")
    cell = src.split("def _one_cell(cell)")[1].split("\ndef ")[0]
    assert "ISOLATION NOT PROVEN" in cell and "write_proof" in cell
    assert 'summary["isolation"] = pw.combine_proofs(pw.read_proofs(out_dir))' in src


def test_the_gate_declares_r24_and_its_record_is_green_with_every_mutant_red():
    tree = ast.parse((REPO / "scripts" / "mc_cl88_pool_witness.py").read_text(encoding="utf-8"))
    decl = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and any(getattr(t, "id", "") == "R24" for t in n.targets))
    assert decl["red"] and decl["green"] and decl["same_path"]
    assert decl["seeds"]["fixed"] and decl["seeds"]["fresh"]
    rec = json.loads((REPO / "artifacts" / "mc_cl88_pool_witness.json").read_text(encoding="utf-8"))
    assert rec["verdict"] == "GREEN"
    assert set(rec["mutants_must_be_red"].values()) == {"RED"}
    for run in rec["runs"]:
        assert run["old_digest_on_null_worlds_with_appends"]["new_false_red"] == 0


_CHILD_PROC = r'''
import json, subprocess, sys
sys.path.insert(0, sys.argv[2])
from adaptive_apex.research import pool_witness as pw
pw.install_open_audit(sys.argv[1])
subprocess.run(["git", "rev-parse", "HEAD"], cwd=sys.argv[2], capture_output=True)
first = dict(pw._AUDIT)
if sys.argv[3] == "other":
    subprocess.run([sys.executable, "-c", "pass"])
print(json.dumps({"first": first, "last": dict(pw._AUDIT)}))
'''


@pytest.mark.parametrize("then,voided", [("none", False), ("other", True)])
def test_the_judges_read_only_git_child_keeps_the_proof_and_any_other_child_voids_it(
        tmp_path, then, voided):
    """The first real smoke (2026-10-07) voided a worker on the judge's own
    `git rev-parse HEAD` and the worker then judged nothing. The allowlist
    admits exactly that read-only child; anything else still voids, by argv."""
    live = tmp_path / "live.jsonl"
    live.write_text(LOOP_ROW, encoding="utf-8")
    out = json.loads(subprocess.run(
        [sys.executable, "-c", _CHILD_PROC, str(live), str(REPO), then],
        capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()[-1])
    assert out["first"]["allowed_children"] == 1 and out["first"]["subprocesses"] == 0
    assert (out["last"]["subprocesses"] == 1) is voided
    if voided:
        assert out["last"]["unmediated"] and out["last"]["unmediated"][0][0] == "subprocess.Popen"


@pytest.mark.parametrize("argv,allowed", [
    ("git rev-parse HEAD", True),
    (["git.exe", "rev-parse", "--short", "HEAD"], True),
    ("powershell.exe -Command (Get-CimInstance -ClassName Win32_Processor).NumberOfCores", True),
    ("wmic CPU Get NumberOfCores /Format:csv", True),
    ("powershell.exe -Command Remove-Item data/trials/kc4_pool.jsonl", False),
    ("powershell.exe -Command (Get-CimInstance -ClassName Win32_Processor).NumberOfCores; rm x", False),
    ("git commit -am x", False),
    ([sys.executable, "-c", "pass"], False),
])
def test_the_child_allowlist_is_exact_for_a_shell_and_a_prefix_only_for_git(argv, allowed):
    """loky's core count (the second real smoke) is admitted only as its exact
    argv: a general-purpose shell admitted by prefix would admit anything."""
    assert pw._allowed_child(argv) is allowed
