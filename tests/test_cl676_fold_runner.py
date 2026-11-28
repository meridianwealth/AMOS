"""F140 / CL-676 step 3 — the close runner folds a PASSED cluster (`research/R-CL676-close-does-the-fold.md`, the
pre-registration of steps 3 and 4). The REAL applier over the REAL two files read from git at HEAD; only git, the
claims ledger and the measurement are faked. Each plant is the act done the way it must not be, run through the same
assertion as its GREEN twin."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import fold_apply as FA
from adaptive_apex.governance import fold_claims as FC
from adaptive_apex.governance import fold_note as FN
from adaptive_apex.governance import fold_runner as FR

REPO = Path(__file__).resolve().parents[1]
PIN = "b" * 40


def _head(rel):
    return subprocess.run(["git", "-C", str(REPO), "show", f"HEAD:{rel}"], capture_output=True, text=True,
                          encoding="utf-8").stdout


class Line:
    """A fake working line: commits of the two files, a tip, and peers that can move it."""

    def __init__(self):
        self.commits = {"c0": {FR.REGISTRY_REL: _head(FR.REGISTRY_REL), FR.TEST_REL: _head(FR.TEST_REL)}}
        self.head, self.n, self.landed, self.moves, self.claims, self.released = "c0", 0, [], 0, [], 0
        self.measured = []

    def land(self, files, base):
        if self.moves:
            self.moves -= 1
            self.n += 1
            self.commits[f"p{self.n}"] = dict(self.commits[self.head])     # a peer's unrelated commit
            self.head = f"p{self.n}"
        if base != self.head:
            raise FR.Moved(f"moved since {base}")
        self.n += 1
        new = f"c{self.n}"
        self.commits[new] = {**self.commits[base], **files}
        self.head = new
        self.landed.append((new, sorted(files)))
        return new

    def measure(self, disposition, tip_keys, held):
        self.measured.append((len(disposition), len(tip_keys), held))
        return {"count": 41, "pin": PIN, "left": sorted(set(disposition) - tip_keys), "arrived": []}

    def seams(self, note, wait=None):
        return FR.Seams(note_of=lambda c: (note, []), tip=lambda: self.head,
                        read_at=lambda c, rel: self.commits[c][rel], measure=self.measure,
                        claim=lambda names: self.claims.append(tuple(names)) or wait,
                        release=lambda: setattr(self, "released", self.released + 1), land=self.land)


def _note(ids=("99901",), cluster="F140-CLOSE-COST"):
    return FN.FoldNote(cluster, "A9", 1330, {n: "DONE" for n in ids})


def _folded(line, n):
    reg = line.commits[line.head][FR.REGISTRY_REL]
    return n in FA.held_dispositions(reg) and n in FA.folded_ids(line.commits[line.head][FR.TEST_REL])


# ------------------------------------------------------------------ 2: a re-run does not fold twice
def _assert_second_fold_lands_nothing(fold):
    line = Line()
    fold(line)
    fold(line)
    assert len(line.landed) == 1, line.landed


def test_plant_a_fold_that_ignores_what_the_tip_holds_lands_twice():
    def naive(line):                                       # writes the lines whatever the tip already holds
        base = line.head
        reg = line.commits[base][FR.REGISTRY_REL] + '\n#    "99901": FOLDED_DONE,\n'
        line.land({FR.REGISTRY_REL: reg}, base)
    with pytest.raises(AssertionError):
        _assert_second_fold_lands_nothing(naive)


def test_twin_a_second_fold_of_the_same_note_is_a_noop():
    _assert_second_fold_lands_nothing(lambda line: FR.fold_closed("F140-CLOSE-COST", line.seams(_note()),
                                                                  on="2026-11-19"))
    line = Line()
    FR.fold_closed("F140-CLOSE-COST", line.seams(_note()), on="2026-11-19")
    again = FR.fold_closed("F140-CLOSE-COST", line.seams(_note()), on="2026-11-19")
    assert again["event"] == FR.FOLDED and again["noop"] and again["skipped"] == ["99901"]


# ------------------------------------------------------------------ 3: two finishes in one pass both land
def test_two_folds_in_one_pass_both_land_the_second_on_the_firsts_head():
    line = Line()
    a = FR.fold_closed("F140-CLOSE-COST", line.seams(_note(("99901",))), on="2026-11-19")
    b = FR.fold_closed("F141-X", line.seams(_note(("99902",), "F141-X")), on="2026-11-19")
    assert a["event"] == b["event"] == FR.FOLDED and b["base"] == a["commit"]
    assert _folded(line, "99901") and _folded(line, "99902")      # the first's update was not lost


def test_a_moved_tip_is_reread_and_the_fold_lands_on_it():
    line = Line()
    line.moves = 2                                         # peers land twice while the fold is trying
    out = FR.fold_closed("F140-CLOSE-COST", line.seams(_note()), on="2026-11-19")
    assert out["event"] == FR.FOLDED and out["base"].startswith("p") and _folded(line, "99901")


def test_a_tip_that_keeps_moving_defers_the_fold_and_never_drops_it():
    line = Line()
    line.moves = FR.FOLD_TRIES
    out = FR.fold_closed("F140-CLOSE-COST", line.seams(_note()), on="2026-11-19")
    assert out["event"] == FR.DEFERRED and "moved" in out["why"][0] and not line.landed
    assert FR.unapplied(["F140-CLOSE-COST"], lambda c: (_note(), []), FA.held_dispositions(
        line.commits[line.head][FR.REGISTRY_REL])) == [
        "F140-CLOSE-COST: CLOSED, its fold note's CL-99901 not yet in CL_DISPOSITION"]


# ------------------------------------------------------------------ 4: the pin is the measured one
def _assert_pin_is_measured(test_text):
    assert f'UNFOLDED_CL_VAULT = "{PIN}"' in test_text and "UNFOLDED_CL_BASELINE = 41 " in test_text


def test_plant_a_pin_carried_over_is_not_the_measured_one():
    with pytest.raises(AssertionError):
        _assert_pin_is_measured(_head(FR.TEST_REL))


def test_twin_the_pin_written_is_measure_pins_result_over_the_folded_dispositions():
    line = Line()
    FR.fold_closed("F140-CLOSE-COST", line.seams(_note()), on="2026-11-19")
    _assert_pin_is_measured(line.commits[line.head][FR.TEST_REL])
    n_new, n_tip, held = line.measured[0]
    assert n_new == n_tip + 1 and held == FA._PIN.match(next(
        ln for ln in _head(FR.TEST_REL).splitlines() if FA._PIN.match(ln))).group(1)


# ------------------------------------------------------------------ 5: a peer's claim defers, never bypasses
def test_a_peers_claim_defers_the_fold_and_nothing_lands():
    line = Line()
    out = FR.fold_closed("F140-CLOSE-COST", line.seams(_note(), wait="A2 holds id_registry.py"), on="2026-11-19")
    assert out["event"] == FR.DEFERRED and out["why"] == ["claim: A2 holds id_registry.py"]
    assert not line.landed and line.claims == [FR.FOLD_NAMES] and line.released == 1


def test_the_names_claimed_are_exactly_the_names_the_fold_touches():
    line = Line()
    FR.fold_closed("F140-CLOSE-COST", line.seams(_note()), on="2026-11-19")
    touched = set()
    for rel in FR.FOLD_PATHS:
        new, _ = FC.touched_symbols(line.commits["c0"][rel], line.commits[line.head][rel])
        touched |= {f"{rel}::{n}" for n in new}
    assert touched == set(FR.FOLD_NAMES)


# ------------------------------------------------------------------ what writes nothing
def test_no_note_is_nothing_to_fold_and_a_refused_note_is_deferred_with_its_reasons():
    line = Line()
    none = FR.fold_closed("F1-X", FR.Seams(note_of=lambda c: (None, ["no fold note at x"]), tip=line.seams(None).tip,
                                           read_at=None, measure=None, claim=None, release=None, land=None),
                          on="2026-11-19")
    assert none["event"] == FR.NONE
    bad = FR.fold_closed("F1-X", FR.Seams(note_of=lambda c: (_note(), ["CL-1 is not a row of F1-X"]),
                                          tip=None, read_at=None, measure=None, claim=None, release=None, land=None),
                         on="2026-11-19")
    assert bad["event"] == FR.DEFERRED and bad["why"] == ["CL-1 is not a row of F1-X"]


def test_a_refold_to_another_value_is_deferred_not_landed():
    line = Line()
    FR.fold_closed("F140-CLOSE-COST", line.seams(_note()), on="2026-11-19")
    other = FN.FoldNote("F140-CLOSE-COST", "A9", 1330, {"99901": "CR-OTHER"})
    out = FR.fold_closed("F140-CLOSE-COST", line.seams(other), on="2026-11-19")
    assert out["event"] == FR.DEFERRED and out["why"][0].startswith("refused: CL-99901 is already folded")
    assert len(line.landed) == 1


# ------------------------------------------------------------------ 1: only a CLOSED close owes a fold
def _rows(*finished, extra=()):
    rows = []
    for jid, outcome in finished:
        rows += [{"event": "submitted", "id": jid, "cluster": f"F{jid}-X"},
                 {"event": "finished", "id": jid, "outcome": outcome}]
    return rows + list(extra)


def test_plant_a_fold_on_every_finish_folds_a_not_closed_close():
    rows = _rows(("1", "NOT_CLOSED"), ("2", "DIED"), ("3", "CLOSED"))
    every = [(r["id"], None) for r in rows if r["event"] == "finished"]
    with pytest.raises(AssertionError):
        assert [j for j, _ in every] == ["3"]


def test_twin_only_a_closed_close_owes_a_fold_and_a_settled_one_owes_nothing():
    rows = _rows(("1", "NOT_CLOSED"), ("2", "DIED"), ("3", "CLOSED"), ("4", "CLOSED"), ("5", "CLOSED"),
                 extra=[{"event": FR.FOLDED, "id": "4"}, {"event": FR.NONE, "id": "5"},
                        {"event": FR.DEFERRED, "id": "3"}])
    assert FR.owed(rows) == [("3", "F3-X")]                # a deferred fold stays owed
    assert FR.owed(rows + [{"event": "finished", "id": "3", "outcome": "CLOSED"}]) == [("3", "F3-X")]   # once


# ------------------------------------------------------------------ the runner's fold pass (tools/close_queue.py)
def _tool():
    import importlib.util
    spec = importlib.util.spec_from_file_location("close_queue_tool_cl676", REPO / "tools" / "close_queue.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _record(tmp_path, *finished):
    from adaptive_apex.governance import close_queue as CQ
    path = tmp_path / "q.jsonl"
    for jid, outcome in finished:
        CQ.write(path, {"event": "submitted", "id": jid, "cluster": f"F{jid}-X", "session": "A1", "at_head": "a",
                        "t": "2026-11-19T00:00:00Z"})
        CQ.write(path, {"event": "finished", "id": jid, "outcome": outcome, "lines": [], "attempt": 1,
                        "t": "2026-11-19T01:00:00Z"})
    return path


def test_the_fold_pass_folds_only_closed_closes_once_and_retries_a_deferred_one_later(tmp_path):
    from adaptive_apex.governance import close_queue as CQ
    tool = _tool()
    path = _record(tmp_path, ("1", "NOT_CLOSED"), ("2", "DIED"), ("3", "CLOSED"), ("4", "CLOSED"))
    calls, answer = [], {"F3-X": FR.FOLDED, "F4-X": FR.DEFERRED}
    folder = lambda c, on: calls.append(c) or {"event": answer[c], "cluster": c,          # noqa: E731
                                               **({"commit": "c" * 40} if answer[c] == FR.FOLDED else
                                                  {"why": ["claim: A2"]})}
    tried = {}
    tool.fold_pass(path, tmp_path, folder, tried, clock=lambda: 1000.0)
    assert calls == ["F3-X", "F4-X"]                       # plant 1's twin: a NOT CLOSED or DIED close folds nothing
    tool.fold_pass(path, tmp_path, folder, tried, clock=lambda: 1001.0)
    assert calls == ["F3-X", "F4-X"]                       # folded is settled; deferred waits its interval
    answer["F4-X"] = FR.FOLDED
    tool.fold_pass(path, tmp_path, folder, tried, clock=lambda: 1000.0 + CQ.RERUN_CHECK_S)
    assert calls == ["F3-X", "F4-X", "F4-X"] and FR.owed(CQ.read(path)) == []
    assert CQ.fold(CQ.read(path))["3"].state == CQ.DONE    # the fold rows never move a job


def test_a_folder_that_raises_is_recorded_deferred_and_never_stops_the_runner(tmp_path):
    from adaptive_apex.governance import close_queue as CQ
    tool = _tool()
    path = _record(tmp_path, ("3", "CLOSED"))
    tool.fold_pass(path, tmp_path, lambda c, on: 1 / 0, {}, clock=lambda: 5.0)
    row = [r for r in CQ.read(path) if r.get("event") == FR.DEFERRED][0]
    assert row["id"] == "3" and row["why"][0].startswith("ZeroDivisionError")


def test_the_runner_stamps_itself_and_a_test_runner_folds_only_through_a_folder_it_is_given(tmp_path):
    import json
    import os
    from adaptive_apex.governance import session_binding as SB
    tool = _tool()
    tool.stamp_runner(tmp_path)
    stamp = json.loads((tmp_path / SB.RUNNER_STAMP_REL).read_text(encoding="utf-8"))
    assert stamp["pid"] == os.getpid() and stamp["create_time"]
    assert SB.runner_refusal(FR.FOLD_PATHS, stamp=stamp, chain=[os.getpid()],
                             creation=lambda pid: stamp["create_time"]) is None
    src = (REPO / "tools" / "close_queue.py").read_text(encoding="utf-8")
    assert "if folder is not None or not argv_for:" in src and "if not argv_for:\n        stamp_runner(live)" in \
        src.replace("\r\n", "\n")
