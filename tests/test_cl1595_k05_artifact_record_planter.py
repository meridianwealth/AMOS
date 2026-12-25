"""F345 / CL-1595 (2026-12-25, session A13): the benchmark gains a planter for
`HC.arch.artifact_records`.

THE GAP (R3). Settled CL-931 left, in addendum 1414's LEFTOVERS, "HC.arch.artifact_records has no planter in
adaptive_apex/health/benchmark.py's PLANTERS". The question can be benchmarked in a copy since CL-931, but no
plant ever puts a committed record's lost word in front of it, so the benchmark could not say whether it catches
the next one. K05 (TWO-OWNERS-DISAGREE) is the class the fault log already gives this fault (CL-204: "the
record a ledger addendum cites and the file on disk stop agreeing"), so the plant is a fifth K05 candidate.

Each test runs the REAL question (`artifact_records.working_changes` / `receipt_from`, in shadow, as the copy's
nightly runs it) on a REAL throwaway git repository shaped like an estate copy: its index is HEAD, and its
working tree can hold untracked and already-dirty records, as a copy of the live tree can.
"""
import json
import random

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.health import artifact_records as AR
from adaptive_apex.health import benchmark as B

CF = "artifacts/counterfactual"


def _git(repo, *a):
    return git_env.run_scratch(["git", *a], cwd=repo, text=True, env=git_env.scratch_env(repo)).stdout


def _rows(tag, states):
    out = []
    for i, s in enumerate(states):
        out.append(json.dumps({"batch_id": f"BG-CF-{tag}-{i}", "strategy_id": f"CF-{tag}-{i}",
                               "family": "stretch_reversion", "g1_state": s,
                               "g1_doors": {"sample_sufficiency": s}}) + "\n")
    return "".join(out)


#: a clean committed record in a set the question was NOT shaped on
TARGET = f"{CF}/2026-10-01/rt100/rows.jsonl"
#: records the planter must never take
SHAPED = (f"{CF}/2026-09-19/rt100/rows.jsonl", f"{CF}/2026-10-08/rt100/rows.jsonl",
          f"{CF}/2026-10-08-partial-rerun/rt100/rows.jsonl")
DIRTY = f"{CF}/2026-10-02/rt100/rows.jsonl"
UNTRACKED = f"{CF}/2026-10-03/rt100/rows.jsonl"
ONE_STATE = f"{CF}/2026-10-04/rt100/rows.jsonl"


def _copy(tmp_path, name, with_target=True):
    root = tmp_path / name
    root.mkdir()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@t")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "core.autocrlf", "false")
    files = {p: _rows(p.split("/")[2], ["FAILED", "PASSED", "FAILED"]) for p in SHAPED + (DIRTY,)}
    files[ONE_STATE] = _rows("one", ["FAILED", "FAILED"])
    if with_target:
        # FAILED and PASSED are the same length: a rewrite that keeps the file's size
        files[TARGET] = _rows("t", ["FAILED", "PASSED", "FAILED", "FAILED"])
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8", newline="\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "records")
    # a copy of the live tree can carry a record already differing from HEAD, and an untracked one
    (root / DIRTY).write_text(_rows("d", ["PASSED"]), encoding="utf-8", newline="\n")
    (root / UNTRACKED).parent.mkdir(parents=True, exist_ok=True)
    (root / UNTRACKED).write_text(_rows("u", ["FAILED", "PASSED"]), encoding="utf-8", newline="\n")
    # the index's stat cache is refreshed, as any git read in the copy refreshes it
    _git(root, "status", "--porcelain")
    return root


def _receipt_text(root):
    working = AR.working_changes(str(root))
    r = AR.receipt_from("2026-12-25", [], working, shadow=True)
    return working, r, B._norm(f"receipt {r.checker}/{r.component_no}/{r.question_id} {r.outcome}: {r.detail}")


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_plant_the_lost_word_is_named_by_the_question_in_shadow(tmp_path, seed):
    root = _copy(tmp_path, f"plant{seed}")
    before, _r, control = _receipt_text(root)
    assert not B._names(control, (((TARGET,)),)), "the control already names the target"
    p = B.plant_k05(root, random.Random(seed), "2026-12-25", 1767000000.0)
    assert p.klass == "K05" and not p.benign and p.files == (TARGET,)
    working, r, text = _receipt_text(root)
    lost = {c.path: c.verdict for c in AR.losses(working)}
    assert lost.get(TARGET) == "REWRITE"
    assert r.outcome == "SKIPPED" and B._norm(r.detail).startswith(B.SHADOW_MARK)
    assert "it would read amber" in text
    assert B._names(text, p.tokens)


def test_plant_an_equal_size_rewrite_is_seen_past_a_refreshed_stat_cache(tmp_path):
    """Git trusts an index entry whose size and mtime match; a planter that kept the old mtime on a
    same-size rewrite would be read as unchanged and blame the checker for the planter."""
    root = _copy(tmp_path, "stat")
    raw = (root / TARGET).read_bytes()
    p = B.plant_k05(root, random.Random(3), "2026-12-25", 1767000000.0)
    assert len((root / TARGET).read_bytes()) == len(raw)
    assert TARGET in _git(root, "diff", "--name-only", "HEAD")
    assert B._names(_receipt_text(root)[2], p.tokens)


def test_plant_never_takes_a_shaped_on_dirty_untracked_or_single_valued_record(tmp_path):
    for seed in range(12):
        root = _copy(tmp_path, f"never{seed}")
        p = B.plant_k05(root, random.Random(seed), "2026-12-25", 1767000000.0)
        assert p.files == (TARGET,), (seed, p.files)


def test_plant_is_unavailable_when_only_excluded_records_exist(tmp_path):
    root = _copy(tmp_path, "none", with_target=False)
    with pytest.raises(B.PlantUnavailable):
        B.plant_k05(root, random.Random(1), "2026-12-25", 1767000000.0)


def test_plant_the_same_seed_plants_the_same_row(tmp_path):
    a = _copy(tmp_path, "a")
    b = _copy(tmp_path, "b")
    pa = B.plant_k05(a, random.Random(7), "2026-12-25", 1767000000.0)
    pb = B.plant_k05(b, random.Random(7), "2026-12-25", 1767000000.0)
    assert pa.target == pb.target and (a / TARGET).read_bytes() == (b / TARGET).read_bytes()


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_twin_the_correction_appended_keeps_the_record_and_is_quiet(tmp_path, seed):
    root = _copy(tmp_path, f"twin{seed}")
    raw = (root / TARGET).read_bytes()
    p = B.plant_k05(root, random.Random(seed), "2026-12-25", 1767000000.0, benign=True)
    assert p.benign and p.files == (TARGET,)
    new = (root / TARGET).read_bytes()
    assert new.startswith(raw) and len(new) > len(raw)
    working, r, text = _receipt_text(root)
    assert {c.path: c.verdict for c in working}.get(TARGET) == "APPEND"
    assert TARGET not in {c.path for c in AR.losses(working)}
    assert not B._names(text, p.tokens)


def test_twin_and_plant_change_the_same_row_to_the_same_value(tmp_path):
    """The twin is the same addition with the fault taken out: the plant's changed row, appended instead of
    written over the original."""
    pr, tr = _copy(tmp_path, "p"), _copy(tmp_path, "t")
    B.plant_k05(pr, random.Random(5), "2026-12-25", 1767000000.0)
    B.plant_k05(tr, random.Random(5), "2026-12-25", 1767000000.0, benign=True)
    head = _rows("t", ["FAILED", "PASSED", "FAILED", "FAILED"]).splitlines(keepends=True)
    planted = (pr / TARGET).read_text(encoding="utf-8").splitlines(keepends=True)
    twin = (tr / TARGET).read_text(encoding="utf-8").splitlines(keepends=True)
    changed = [l for l, h in zip(planted, head) if l != h]
    assert len(changed) == 1 and twin[:len(head)] == head and twin[len(head):] == changed


def test_the_shaped_on_sets_are_named_in_the_module():
    assert set(B.K05_RECORD_SHAPED_ON) >= {"2026-09-19", "2026-10-08"}
