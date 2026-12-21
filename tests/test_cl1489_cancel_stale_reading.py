"""F265 / CL-1489: a stale close's CANCEL reads "open" as the runner does. `tools/close_queue.py` `_cancel_reading`
read the register raw and never subtracted the rows the cluster's committed fold note disposes, while the runner's
`stale_reader` does (CL-1019, check R's own reading, `handoff_check.noted_rows`). On F20's cancel (2026-12-21) the
record named 14 rows stale, 13 of them folded by F20's fold note. The cancel now subtracts the noted rows; a note
that cannot be read subtracts nothing (the raw reading stands, named), as the dispatcher reads it (CL-1019)."""
from __future__ import annotations

import importlib.util
import types
from pathlib import Path

from adaptive_apex.governance import close_queue as CQ

T = "2026-12-21T18:00:00Z"
F20 = ["1141", "1175", "1213", "1488"]          # the shape of F20's cancel: three folded by the note, one reopened


def _tool(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "_t1489_cq", Path(__file__).resolve().parents[1] / "tools" / "close_queue.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod._live = lambda: tmp_path
    return mod


def _queued(tmp_path, cluster="F20-HEALTH-ESTATE"):
    p = tmp_path / CQ.RECORD_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    row = CQ.submit(p, cluster=cluster, session="A12", owner="A12", state="OPEN", at_head="abc",
                    t="2026-12-21T17:30:36Z", preflight=())
    return p, row["id"]


def _register(open_rows, disputed=()):
    return lambda cluster: (list(open_rows), list(disputed))


def test_plant_the_cancel_names_only_the_rows_the_fold_note_leaves_open(tmp_path, capsys):
    """RED on HEAD: the cancel recorded all four rows stale, the three the note folded among them."""
    mod = _tool(tmp_path)
    p, jid = _queued(tmp_path)
    noted = lambda cluster, rows: {"1141", "1175", "1213"} & set(rows)
    reading = lambda c: mod._cancel_reading(c, read=_register(F20), noted=noted)
    a = types.SimpleNamespace(job=jid, by="amos-assistant", why="stale")
    assert mod.cmd_cancel(a, reading=reading) == 0
    row = CQ.read(p)[-1]
    assert row["event"] == "canceled" and row["stale"] == ["1488"]
    out = capsys.readouterr().out
    assert "CL-1488" in out and "CL-1141" not in out


def test_twin_a_cluster_whose_note_disposes_nothing_keeps_every_raw_row_stale(tmp_path):
    mod = _tool(tmp_path)
    p, jid = _queued(tmp_path)
    reading = lambda c: mod._cancel_reading(c, read=_register(F20), noted=lambda cluster, rows: set())
    assert mod.cmd_cancel(types.SimpleNamespace(job=jid, by="amos-assistant", why="stale"), reading=reading) == 0
    assert CQ.read(p)[-1]["stale"] == sorted(F20, key=lambda s: (len(s), s))


def test_plant_a_staled_close_whose_rows_the_note_all_folded_is_not_cancelled_as_stale(tmp_path, capsys):
    """The runner reads such a close as unstale and starts it in its turn; the cancel must agree (R4 clause (a)).
    On HEAD the raw rows read open and the cancel stood, naming folded rows."""
    mod = _tool(tmp_path)
    p, jid = _queued(tmp_path)
    CQ.write(p, {"event": "staled", "id": jid, "rows": ["1141"], "t": T})
    assert CQ.fold(CQ.read(p))[jid].stale
    n = len(CQ.read(p))
    reading = lambda c: mod._cancel_reading(c, read=_register(["1141", "1175"]),
                                            noted=lambda cluster, rows: set(rows))
    assert reading("F20-HEALTH-ESTATE") == ([], [])
    assert mod.cmd_cancel(types.SimpleNamespace(job=jid, by="a", why="stale"), reading=reading) == 1
    assert "starts in its turn" in capsys.readouterr().out
    assert len(CQ.read(p)) == n                     # refused: nothing written


def test_twin_an_unread_fold_note_subtracts_nothing_and_says_so(tmp_path, capsys):
    """As the dispatcher reads it (CL-1019): an unread note never makes a row read folded."""
    mod = _tool(tmp_path)

    def broken(cluster, rows):
        raise OSError("register index unreadable")
    open_now, disputed = mod._cancel_reading("F20-HEALTH-ESTATE", read=_register(F20), noted=broken)
    assert open_now == F20 and disputed == []
    assert "fold note could not be read" in capsys.readouterr().out


def test_twin_an_unread_register_stays_unread(tmp_path):
    mod = _tool(tmp_path)
    called = []
    open_now, disputed = mod._cancel_reading("F20-HEALTH-ESTATE", read=lambda c: (None, None),
                                             noted=lambda c, r: called.append(c) or set())
    assert (open_now, disputed) == (None, None) and called == []


def test_the_cancel_and_the_runner_read_the_same_rows(tmp_path):
    """The mechanism, not the check: for one register and one note, the cancel's stale set IS the runner's."""
    mod = _tool(tmp_path)
    noted = lambda cluster, rows: {"1141", "1213"} & set(rows)
    runner = mod.stale_reader(lambda: 0.0, read=lambda: {"F20-HEALTH-ESTATE": list(F20)}, noted=noted)
    cancel, _ = mod._cancel_reading("F20-HEALTH-ESTATE", read=_register(F20), noted=noted)
    assert cancel == runner("F20-HEALTH-ESTATE") == ["1175", "1488"]
