"""CL-544 (F98): a hard stop's NUL tail no longer stops a standing loop's reader.

Plants are the residue the 2026-11-04 and 2026-11-05 stops actually left
(ledger addendum 1069): a newline, then NUL bytes to the end of the file, and
then the restarted loop's next row appended straight after the NULs. Twins are
the same stores healthy, read exactly as before.
"""
from __future__ import annotations

import importlib.util
import io
import json
from pathlib import Path

import pytest

from adaptive_apex.governance import jsonl_rows as JR
from adaptive_apex.governance import store_read_census as RC
from adaptive_apex.research import trial_registry as TR

REPO = Path(__file__).resolve().parents[1]
NULS = b"\x00" * 455                       # the 2026-11-04 bg_progress tail's length


def _jl(rows):
    return b"".join(json.dumps(r).encode() + b"\n" for r in rows)


# ------------------------------------------------------------ the reader --

def test_a_nul_tail_reads_every_row_before_it_and_names_the_tail(tmp_path):
    p = tmp_path / "s.jsonl"
    p.write_bytes(_jl([{"a": 1}, {"a": 2}]) + NULS)
    got = JR.read_rows(p)
    assert got.rows == ({"a": 1}, {"a": 2})
    assert [u.kind for u in got.unreadable] == [JR.NUL]


def test_the_row_a_restarted_loop_glues_onto_the_nuls_is_kept(tmp_path):
    p = tmp_path / "s.jsonl"
    p.write_bytes(_jl([{"a": 1}]) + NULS + _jl([{"a": 9}, {"a": 10}]))
    got = JR.read_rows(p)
    assert got.rows == ({"a": 1}, {"a": 9}, {"a": 10})
    assert [(u.line, u.kind) for u in got.unreadable] == [(2, JR.NUL)]


def test_a_healthy_store_reads_exactly_as_the_line_by_line_parse(tmp_path):
    rows = [{"a": i, "s": "x{}\"\\ é", "z": "\x00"} for i in range(5)]
    p = tmp_path / "s.jsonl"
    p.write_bytes(_jl(rows) + b"\n  \n")
    plain = [json.loads(l) for l in p.read_text(encoding="utf-8").split("\n") if l.strip()]
    got = JR.read_rows(p)
    assert list(got.rows) == plain == rows and got.unreadable == ()


def test_a_fragment_left_mid_row_is_named_never_read_as_a_row(tmp_path):
    p = tmp_path / "s.jsonl"
    line = json.dumps({"a": {"b": {"c": 1}}, "d": "{}"}).encode()
    p.write_bytes(_jl([{"k": 0}]) + line[:9] + b"\x00" * 30 + line[20:] + b"\n")
    got = JR.read_rows(p)
    assert got.rows == ({"k": 0},)
    assert [u.kind for u in got.unreadable] == [JR.NUL]


def test_torn_tail_non_object_and_missing_file(tmp_path):
    p = tmp_path / "s.jsonl"
    p.write_bytes(_jl([{"a": 1}]) + b"[1, 2]\n" + b'{"a": ')
    got = JR.read_rows(p)
    assert got.rows == ({"a": 1},)
    assert [u.kind for u in got.unreadable] == [JR.NOT_OBJECT, JR.TORN_TAIL]
    missing = JR.read_rows(tmp_path / "nope.jsonl")
    assert (missing.exists, missing.rows) == (False, ())
    assert JR.rows(tmp_path / "nope.jsonl") == []


def test_rows_says_what_it_skipped_once_per_damage(tmp_path, capsys):
    p = tmp_path / "s.jsonl"
    p.write_bytes(_jl([{"a": 1}]) + NULS)
    assert JR.rows(p) == [{"a": 1}]
    assert JR.rows(p) == [{"a": 1}]
    err = capsys.readouterr().err
    assert err.count("jsonl_rows:") == 1 and "line 2 NUL" in err


def test_record_resolvers_reads_through_the_one_reader():
    from adaptive_apex.health import record_resolvers as RR
    assert RR.read_rows is JR.read_rows and RR.RowRead is JR.RowRead


def test_a_whole_line_that_is_not_json_still_raises_from_rows(tmp_path):
    """Not crash residue: RFC 9413's intolerance, and CL-50's broken-pool
    rule reads it as RAISED. read_rows names it and never raises."""
    p = tmp_path / "s.jsonl"
    p.write_bytes(_jl([{"a": 1}]) + b"not json\n" + _jl([{"a": 2}]))
    with pytest.raises(json.JSONDecodeError):
        JR.rows(p)
    assert JR.rows(p, strict=False) == [{"a": 1}, {"a": 2}]
    assert [u.kind for u in JR.read_rows(p).unreadable] == [JR.UNPARSABLE]


# ------------------------------------------ the shipped readers, planted --

def _trial_row(i):
    t = TR.Trial(trial_id=f"T{i}", date="2026-11-04", trial_type=TR.TrialType.EPISODE,
                 basis="planted")
    row = t.as_row(TR.TrialEvent.REGISTERED)
    return {k: row[k] for k in TR.RECORD_FIELDS_V2}


def test_plant_the_kc4_pool_with_a_nul_tail_and_a_glued_row_reads(tmp_path):
    """RED before the fold: `json.loads` at the first NUL raised JSONDecodeError
    and the creation loop died at startup."""
    p = tmp_path / "kc4_pool.jsonl"
    p.write_bytes(_jl([_trial_row(1), _trial_row(2)]) + b"\x00" * 6720 + _jl([_trial_row(3)]))
    assert [t.trial_id for t in TR.read(p)] == ["T1", "T2", "T3"]


def test_twin_a_healthy_pool_reads_as_before_and_misuse_still_raises(tmp_path):
    p = tmp_path / "kc4_pool.jsonl"
    p.write_bytes(_jl([_trial_row(1), _trial_row(2)]))
    assert [t.trial_id for t in TR.read(p)] == ["T1", "T2"]
    bad = _trial_row(3)
    del bad["family"]
    p.write_bytes(_jl([bad]))
    with pytest.raises(TR.TrialRegistryMisuse):
        TR.read(p)


@pytest.fixture
def loop_background():
    spec = importlib.util.spec_from_file_location(
        "loop_background_cl544", REPO / "scripts" / "loop_background.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_plant_progress_done_survives_the_tail_that_crash_looped_creation(
        tmp_path, loop_background, monkeypatch):
    p = tmp_path / "bg_progress.jsonl"
    p.write_bytes(_jl([{"cell": "a"}, {"cell": "b"}]) + NULS + _jl([{"cell": "c"}]))
    monkeypatch.setattr(loop_background, "PROGRESS", p)
    assert loop_background.progress_done() == {"a", "b", "c"}


def test_twin_progress_done_on_a_healthy_store(tmp_path, loop_background, monkeypatch):
    p = tmp_path / "bg_progress.jsonl"
    p.write_bytes(_jl([{"cell": "a"}, {"cell": "b"}]))
    monkeypatch.setattr(loop_background, "PROGRESS", p)
    assert loop_background.progress_done() == {"a", "b"}


# ------------------------------------------------------------- the census --

PLANT_SRC = '''
import json
def read(p):
    return [json.loads(l) for l in open(p) if l.strip()]
'''
TWIN_SRC = '''
import json as _j
def read(p):
    out = []
    for l in open(p):
        try:
            out.append(_j.loads(l))
        except ValueError:
            pass
    return out
def one(p):
    return json_doc(p)
'''


def test_census_plant_and_twin():
    planted = RC.read_sites(PLANT_SRC, "x.py")
    assert [(s.fn, s.guarded) for s in planted] == [("read", False)]
    twin = RC.read_sites(TWIN_SRC, "y.py")
    assert [(s.fn, s.guarded) for s in twin] == [("read", True)]


def test_no_standing_loop_reads_a_row_store_unguarded():
    """Every per-line `json.loads` any member of LOOPS reaches survives a bad
    line or is declared, with its reason, as not reading a store. A
    declaration whose site is gone is stale and fails here."""
    got = RC.census()
    assert got["findings"] == [], "\n".join(
        f"{f['file']}:{f['line']} {f['fn']} {f['text']}" for f in got["findings"])
    assert got["stale"] == []
