"""F74 / CL-958: every failing promotion node gets an owner by a DECLARED key and a kind read from its own run;
an UNOWNED red is a finding every night it holds (research/R-CL958-promotion-reds-owners.md).

Each plant is a red the routing must name; each twin is the same path, healthy. No live store or register is read:
the open rows are handed in, and the receipt's tests use a scratch repository."""
from __future__ import annotations

import subprocess
from dataclasses import dataclass

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import promotion as P
from adaptive_apex.governance import red_routing as RR
from adaptive_apex.health import release_promotion as RP

G = "gate:scripts/mc_cl123_thing.py"


def _rec(runs=None, carried=(), accepted=None):
    return {"carried": list(carried), "mc": {"runs": runs or {}, "accepted_entries": accepted or {}}}


def _one(node=G, **kw):
    rec = kw.pop("record", _rec())
    return RR.route([node], rec, **kw)[0]


# ------------------------------------------------------------------ the owner, by declared key, in order
def test_carried_is_read_first_and_names_its_fault():
    r = _one(record=_rec(carried=[{"node": G, "fault": "CL-9"}]),
             open_rows={"CL-123": "x", "CL-5": "`scripts/mc_cl123_thing.py`"})
    assert (r.owner, r.key) == ("CL-9", RR.CARRIED)


def test_an_accepted_red_names_its_ruling():
    r = _one(record=_rec(accepted={"scripts/mc_cl123_thing.py": "R-X-1"}), open_rows={"CL-123": "x"})
    assert (r.owner, r.key) == ("R-X-1", RR.ACCEPTED)


def test_an_open_row_naming_the_exact_path_declares_the_owner():
    r = _one(open_rows={"CL-5": "`scripts/mc_cl123_thing.py` (line 3)", "CL-123": "x"})
    assert (r.owner, r.key) == ("CL-5", RR.DECLARED)


def test_plant_a_stem_or_a_longer_path_in_prose_declares_nothing():
    """The prose matcher this replaces missed CL-956's suffix names and over-read others: only the exact path owns."""
    rows = {"CL-5": "mc_cl123_thing and scripts/mc_cl123_thing.py.bak and scripts/mc_cl123_thing_v2.py"}
    r = _one(node="gate:scripts/mc_cl999_other.py", open_rows=rows)
    assert r.key == RR.UNOWNED
    assert RR.declared_by("scripts/mc_cl123_thing.py", rows) == []


def test_the_gates_own_open_row_owns_it_from_its_file_name():
    r = _one(node="gate:scripts/mc_cl594_cl605_tree.py", open_rows={"CL-605": "x"})
    assert (r.owner, r.key) == ("CL-605", RR.OWN_ROW)


def test_the_gates_own_row_from_its_docstrings_first_line_only():
    src = '"""Gate for F149 / CL-616: the robust SZZ.\n\nCites CL-358 and CL-403 later."""\n'
    rows = {"CL-616": "x", "CL-358": "x"}
    r = _one(node="gate:scripts/mc_robust.py", open_rows=rows, source_of=lambda p: src)
    assert (r.owner, r.key) == ("CL-616", RR.OWN_ROW)
    assert RR.own_ids("scripts/mc_robust.py", src) == ["CL-616"]


def test_plant_a_closed_own_row_leaves_the_red_unowned():
    r = _one(open_rows={"CL-7": "unrelated"})          # CL-123 is not open
    assert (r.owner, r.key) == ("", RR.UNOWNED)


def test_a_test_node_is_owned_by_its_file_path():
    node = "tests/test_cl894_x.py::test_plant"
    r = _one(node=node, open_rows={"CL-50": "`tests/test_cl894_x.py`"})
    assert (r.owner, r.key, r.kind) == ("CL-50", RR.DECLARED, RR.RED)


# ------------------------------------------------------------------ the kind, from the run's own words
@pytest.mark.parametrize("run,kind", [
    ({"verdict": "TIMEOUT", "rc": None, "tail": "TIMEOUT; "}, RR.TIMEOUT),
    ({"verdict": "RED", "rc": 2, "tail": "REFUSED: a full run names its pre-registration commit"}, RR.REFUSED),
    ({"verdict": "RED", "rc": 1, "tail": "I2 RED: blob pins differ: {...}"}, RR.BLOB_PIN),
    ({"verdict": "RED", "rc": 1, "tail": "Traceback (most recent call last):\n  ...\nLedgerMisuse"}, RR.CRASH),
    ({"verdict": "RED", "rc": 1, "tail": "VERDICT RED"}, RR.RED),
    (None, RR.RED),
])
def test_each_kind_is_read_from_the_run(run, kind):
    rec = _rec(runs={"scripts/mc_cl123_thing.py": run} if run else {})
    assert _one(record=rec, open_rows={}).kind == kind


def test_twin_refused_words_without_exit_2_read_red_fail_closed():
    run = {"verdict": "RED", "rc": 1, "tail": "prints REFUSED: but exited 1"}
    assert _one(record=_rec(runs={"scripts/mc_cl123_thing.py": run}), open_rows={}).kind == RR.RED


# ------------------------------------------------------------------ age, and the summary
def test_age_counts_consecutive_attempts_newest_first():
    attempts = [[G, "x"], [G], ["y"], [G]]
    assert RR.age_of(G, attempts) == 2
    assert _one(open_rows={}, failed_attempts=attempts).age == 2


def test_summary_names_every_unowned_red_as_a_finding_and_the_oldest_owned():
    rs = RR.route([G, "gate:scripts/mc_b.py"], _rec(), open_rows={"CL-123": "x"},
                  failed_attempts=[[G, "gate:scripts/mc_b.py"], [G]])
    head, findings = RR.summary(rs)
    assert "1 owned, 1 UNOWNED of 2" in head and "CL-123 (OWN ROW)" in head
    assert len(findings) == 1 and "gate:scripts/mc_b.py" in findings[0]


def test_twin_nothing_unowned_gives_no_finding():
    _, findings = RR.summary(RR.route([G], _rec(), open_rows={"CL-123": "x"}))
    assert findings == []


# ------------------------------------------------------------------ the register reading
@dataclass
class _Row:
    prefix: str
    local: str
    cells_: dict

    def cell(self, col):
        if col not in self.cells_:
            raise KeyError(col)
        return self.cells_[col]


@pytest.mark.parametrize("status", ["OPEN", "~~OPEN~~ FIXED 2026-11-04", "**OPEN** (reopened)",
                                    "FOLDED", "~~FIXED~~ OPEN again", ""])
def test_the_open_reading_agrees_with_fold_clusters(status):
    from tools.fold_clusters import status_reads_open
    row = _Row("CL", "1", {"Status": status})
    assert RR.row_reads_open(row) == status_reads_open(row)


def test_open_rows_from_index_keeps_open_cl_rows_and_their_declaring_cells():
    class _Ix:
        issuances = (_Row("CL", "5", {"Where": "`scripts/mc_a.py`", "Fault": "f", "Status": "OPEN"}),
                     _Row("CL", "6", {"Where": "`scripts/mc_b.py`", "Fault": "f", "Status": "FIXED"}),
                     _Row("LEG", "7", {"Where": "`scripts/mc_c.py`", "Fault": "f", "Status": "OPEN"}))
    rows = RR.open_rows_from_index(_Ix())
    assert list(rows) == ["CL-5"] and "scripts/mc_a.py" in rows["CL-5"]


# ------------------------------------------------------------------ the receipt (scratch repository only)
def _g(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          check=True, env=git_env.scratch_env(repo)).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _g(r, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false"),
                 ("tag.gpgsign", "false")):
        _g(r, "config", k, v)
    (r / "a.txt").write_text("1\n", encoding="utf-8")
    _g(r, "add", "a.txt")
    _g(r, "commit", "-q", "-m", "c1")
    return r


def _fail(repo, fails):
    c = _g(repo, "rev-parse", "HEAD")
    lane = lambda f: {"status": "RAN", "counts": {}, "not_passed":   # noqa: E731
                      {n: {"outcome": "failed", "message": "x"} for n in f}}
    rec = P.gate_record(commit=c, tree=P.tree_of(repo, c), base=None,
                        sealed={"commit": c, "partition": {"ok": True},
                                "lanes": {"hermetic": lane(fails), "live": lane(())}},
                        mc={"status": "PASS"}, replay={"status": "RUN"}, carried=[])
    P.promote(repo, repo, c, rec, on="2026-10-28", session="s")


def test_plant_the_receipt_names_an_unowned_red_as_a_finding(repo, monkeypatch):
    monkeypatch.setattr(RP, "OPEN_ROWS", lambda repo, live: {})
    _fail(repo, ["tests/t.py::x"])
    out, _, detail = RP.reading_for(str(repo), str(repo), run_on="2026-10-28", health_root=str(repo / "nohealth"))
    assert out == "RED" and "UNOWNED red: tests/t.py::x" in detail and "ROUTED (CL-958): 0 owned, 1 UNOWNED" in detail


def test_twin_the_receipt_names_the_declared_owner_and_no_finding(repo, monkeypatch):
    monkeypatch.setattr(RP, "OPEN_ROWS", lambda repo, live: {"CL-42": "`tests/t.py`"})
    _fail(repo, ["tests/t.py::x"])
    out, _, detail = RP.reading_for(str(repo), str(repo), run_on="2026-10-28", health_root=str(repo / "nohealth"))
    assert out == "RED" and "UNOWNED red" not in detail and "1 owned, 0 UNOWNED" in detail and "CL-42" in detail


def test_a_scratch_repository_reads_no_register():
    assert RP.live_open_rows("C:/nowhere/scratch", "C:/nowhere/scratch") == {}
