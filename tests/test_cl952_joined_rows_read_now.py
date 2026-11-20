"""F160 / CL-952 (session A5, 2026-11-20): the joined rows of a submitted hand are read against the register.

R-CL897-1 as built (C1, build aa236f89) put a submitted hand back on a YOUR NEXT CLUSTER line whenever rows had
joined it after the submit, and never asked whether those rows were still open. On 2026-11-20, 9 of 14 such lines
named only rows already folded DONE (research/R-CL911-CL897-four-step-redo.md, step 1, M7). The amendment (C7,
recommended in step 3 and confirmed by the pre-registered gate at a93cb878): a row that joined a submitted hand is
printed as work only while it is OPEN in the register (both copies unioned, as `read_world` does), read by the two
callers and passed in; an unreadable register prints as C1 did.

Each case has a RED plant (HEAD's line, asserted to break the invariant) and a GREEN twin (the shipped path).
"""
from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import dispatcher as D

REPO = Path(__file__).resolve().parents[1]


def _hand_row(cluster, session, on="2026-11-18", rows=("CL-751", "CL-822")):
    return {"event": "handed", "cluster": cluster, "session": session, "on": on,
            "by": D.SUBMIT_BY.format(session=session, job="J-1"), "rows": list(rows), "tree": "C:/dev/x",
            "why": f"{D.DISPATCH_TAG} B-6, the first approved cluster in build order (wave 2)"}


def _joined(cluster, session, row, on):
    return {"event": "row_added", "cluster": cluster, "session": session, "row": row, "by": "door", "on": on}


def _world():
    """F160's own shape: close queued on the 18th, CL-897 and CL-911 joined on the 20th."""
    events = [_hand_row("F160-X", "A5"),
              _joined("F160-X", "A5", "CL-897", "2026-11-20"),
              _joined("F160-X", "A5", "CL-911", "2026-11-20")]
    jobs = {"J": CQ.Job("J", "F160-X", "A5", None, "2026-11-18T20:04:56Z", state=CQ.QUEUED, hand="F160-X#1")}
    return events, jobs


def _assert_no_finished_hand_as_work(lines, cluster):
    assert not any(ln.startswith(f"YOUR NEXT CLUSTER: {cluster},") for ln in lines), lines
    assert any(ln.startswith("CLOSE SUBMITTED") and f" {cluster} (" in ln for ln in lines), lines


# ---------------------------------------------------------------- K1: every joined row closed
def test_cl952_plant_head_prints_a_submitted_hand_whose_joined_rows_are_all_built_as_work():
    events, jobs = _world()
    lines = D.start_lines(events, "A5", jobs=jobs)                 # HEAD: no register reading at all
    with pytest.raises(AssertionError):
        _assert_no_finished_hand_as_work(lines, "F160-X")


def test_cl952_twin_joined_rows_all_closed_in_the_register_go_on_the_closing_line():
    events, jobs = _world()
    lines = D.start_lines(events, "A5", jobs=jobs, open_rows={"100", "CL-200"})
    _assert_no_finished_hand_as_work(lines, "F160-X")
    closing = [ln for ln in lines if ln.startswith("CLOSE SUBMITTED")][0]
    assert "CL-897" in closing and "CL-911" in closing and "closed in the register" in closing


# ---------------------------------------------------------------- K2: an open joined row stays on the line
@pytest.mark.parametrize("spelling", ["911", "CL-911"])
def test_cl952_an_open_joined_row_keeps_the_hand_as_work_and_a_closed_one_is_named_apart(spelling):
    events, jobs = _world()
    lines = D.start_lines(events, "A5", jobs=jobs, open_rows={spelling})
    assert len(lines) == 1 and lines[0].startswith("YOUR NEXT CLUSTER: F160-X, rows CL-911,"), lines
    assert "rows CL-911, dispatched" in lines[0]
    assert "since closed in the register: CL-897" in lines[0]


# ---------------------------------------------------------------- K3: every joined row open -> C1's line, byte for byte
def test_cl952_with_every_joined_row_open_the_line_is_c1s_exactly():
    events, jobs = _world()
    assert (D.start_lines(events, "A5", jobs=jobs, open_rows={"897", "911"})
            == D.start_lines(events, "A5", jobs=jobs))


# ---------------------------------------------------------------- unread is never read as closed
def test_cl952_an_unread_register_prints_as_c1_did():
    events, jobs = _world()
    assert D.start_lines(events, "A5", jobs=jobs, open_rows=None) == D.start_lines(events, "A5", jobs=jobs)


def test_cl952_a_hand_with_no_close_submitted_is_untouched_by_the_register():
    """C7 reads joined rows of SUBMITTED hands only: a hand still being built prints as before."""
    events = [_hand_row("F1-X", "A5", rows=("CL-1",)), _joined("F1-X", "A5", "CL-2", "2026-11-19")]
    assert (D.start_lines(events, "A5", jobs={}, open_rows=set())
            == D.start_lines(events, "A5", jobs={}))


def test_cl952_start_lines_stays_pure_and_never_reads_the_register_itself():
    """CL-731: dispatcher.py is in the loops' import closure; the open rows come in as a parameter."""
    src = inspect.getsource(D.start_lines)
    assert "fold_clusters" not in src and "_tools_module(" not in src and "open_rows_now(" not in src


def test_cl952_both_printers_pass_the_registers_open_rows():
    for rel in ("tools/build_method.py", "tools/hooks/session_start.py"):
        src = (REPO / rel).read_text(encoding="utf-8")
        call = src[src.index("DSP.start_lines("):]
        assert "open_rows=" in call[:400], rel
        assert "open_rows_now(" in src, rel


def test_cl952_open_rows_now_unions_both_copies_and_reads_none_when_unreadable(monkeypatch):
    class Copies:
        unread, open_committed = "", frozenset({"7"})

    class FC:
        @staticmethod
        def one_read():
            import contextlib
            return contextlib.nullcontext()

        @staticmethod
        def open_rows():
            return {"5"}

        @staticmethod
        def register_copies():
            return Copies()

    monkeypatch.setattr(D, "_tools_module", lambda name: FC)
    assert D.open_rows_now() == {"5", "7"}

    class Broken(FC):
        @staticmethod
        def open_rows():
            raise OSError("vault gone")

    monkeypatch.setattr(D, "_tools_module", lambda name: Broken)
    assert D.open_rows_now() is None

    class Unread(FC):
        @staticmethod
        def register_copies():
            c = Copies()
            c.unread = "vault HEAD unreadable"
            return c

    monkeypatch.setattr(D, "_tools_module", lambda name: Unread)
    # one copy unread: a row closed in the working copy may be open at HEAD, so nothing is read as closed
    assert D.open_rows_now() is None
