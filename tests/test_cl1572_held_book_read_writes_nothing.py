"""F70 / CL-1601: the CL-1442 break reading writes nothing beside the cache it reads.

(The file name carries the door's PROVISIONAL id at the dry run, CL-1572; the
door issued CL-1601 at --write, 2026-12-23. The name is kept as committed.)

`split_records.adjusted_break_reading` (CL-1442) is read on every held-book
series (`held_book.load_research_series` -> `adjusted_source.resolve`). Its
record and session-close readers went through `market_data._read_cached`,
whose pair lock opens `<file>.rwlock` in `a+b` and `makedirs` the folder:
a WRITE beside the live store on a research read. In the live tree the strict
write fence of `tests/test_f70_data_acts.py` refused 196 of them; a worktree
has no `data/cache/splits`, so no worktree run ever saw it.

The plant: a cache OUTSIDE the fence's roots holding a split record, a
daily series broken at it and an intraday series, read under the strict
fence. RED on the base (the lock sidecars are refused). The twin: the same
reading is unchanged, record for record, against the locked reader.
"""
import pathlib

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.data_vendors import split_records as sr
from adaptive_apex.research import write_fence

SYM = "PLNT.US"
STEM = "PLNT_US"


def _cache(root: pathlib.Path) -> pathlib.Path:
    cache = root / "cache"
    (cache / "splits").mkdir(parents=True)
    (cache / "splits" / f"{STEM}_splits.csv").write_text(
        "date,split\n2024-06-10,4.000000/1.000000\n", encoding="utf-8")
    hours = []
    for d, v in (("2024-06-06", 100.0), ("2024-06-07", 101.0),
                 ("2024-06-10", 25.5), ("2024-06-11", 25.6)):
        hours += [f"{d} 14:00:00,{v - 0.1}", f"{d} 15:00:00,{v}"]
    (cache / f"{STEM}_1h.csv").write_text(
        "date,value\n" + "\n".join(hours) + "\n", encoding="utf-8")
    return cache


def _daily():
    # an ADJUSTED daily series that still carries the 4:1 break at the record
    return [("2024-06-05", 99.0), ("2024-06-06", 100.0), ("2024-06-07", 101.0),
            ("2024-06-10", 25.5), ("2024-06-11", 25.6), ("2024-06-12", 25.7)]


def _fenced(roots, fn):
    write_fence.arm(roots)
    try:
        out = fn()
    finally:
        rec = write_fence.disarm()
    return out, rec


def test_plant_the_break_reading_writes_no_lock_beside_the_cache(tmp_path):
    """RED on the base: reading the records and the session closes of a cache
    outside the run's roots opens `.rwlock` sidecars there."""
    cache = _cache(tmp_path / "live")
    run_root = tmp_path / "run"
    run_root.mkdir()

    def read():
        return (sr._ratio_records(SYM, cache), sr._session_closes(SYM, cache),
                sr.adjusted_break_reading(SYM, _daily(), cache=cache))
    (recs, closes, reading), rec = _fenced([run_root], read)
    assert rec["refused"] == [] and rec["unmediated"] == [], rec["refused"][:5]
    assert rec["hermetic"] is True
    assert recs and closes and reading is not None   # the readers DID read
    assert not list(cache.rglob("*.rwlock"))


def test_twin_the_reading_is_the_locked_readers_reading(tmp_path):
    """GREEN on both: what the lock-free readers return is what the locked
    reader returns from the same files, and the reading still reads it."""
    cache = _cache(tmp_path / "live")
    locked_rows = md._read_cached(cache / "splits" / f"{STEM}_splits.csv",
                                  lambda rows: rows)
    locked = [(r.effective_date, 1.0 / r.factor)
              for r in sr.to_records(SYM, locked_rows, recorded_at="") if r.factor]
    assert sr._ratio_records(SYM, cache) == locked == [("2024-06-10", 4.0)]
    closes = sr._session_closes(SYM, cache)
    assert closes == {"2024-06-06": 100.0, "2024-06-07": 101.0,
                      "2024-06-10": 25.5, "2024-06-11": 25.6}
    reading = sr.adjusted_break_reading(SYM, _daily(), cache=cache)
    # the record was read and judged (six bars are too few to read it: unread)
    assert reading is not None and reading.unread == ("2024-06-10",)


def test_twin_absent_files_read_as_before(tmp_path):
    """GREEN on both: no record file, no intraday file -> [] and None."""
    cache = tmp_path / "empty"
    cache.mkdir()
    assert sr._ratio_records(SYM, cache) == []
    assert sr._session_closes(SYM, cache) is None
    assert sr.adjusted_break_reading(SYM, _daily(), cache=cache) is None
