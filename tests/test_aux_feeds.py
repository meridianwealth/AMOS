"""F14 / CL-10, CL-214: the aux feeds have a producer, it writes under data/aux
and never over the frozen artifacts originals, and the readers follow it."""

import json
import os
from datetime import datetime, timezone

from adaptive_apex.data_vendors import aux_feeds as AF

NOW = datetime(2026, 10, 19, 12, 0, tzinfo=timezone.utc)


def _wide(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("," + ",".join(header) + "\n")
        for r in rows:
            fh.write(",".join(r) + "\n")


def test_resolve_prefers_the_live_copy_and_falls_back_to_the_frozen_one(tmp_path):
    root = str(tmp_path)
    live, frozen = AF.FILES["onchain"]
    _wide(os.path.join(root, frozen), ["hash-rate"], [["2026-08-24", "1"]])
    assert AF.resolve(root, "onchain").endswith(frozen)
    _wide(os.path.join(root, live), ["hash-rate"], [["2026-10-18", "2"]])
    assert AF.resolve(root, "onchain").endswith(live)


def test_a_stale_feed_is_due_and_a_current_one_is_not(tmp_path):
    root = str(tmp_path)
    feed = AF.Feed("t", "data/aux/t.csv", lambda r, n: {})
    assert AF.due(feed, root, NOW)[0]                       # no live copy
    _wide(os.path.join(root, "data/aux/t.csv"), ["x"], [["2026-10-18", "1"]])
    assert not AF.due(feed, root, NOW)[0]                   # one day old
    _wide(os.path.join(root, "data/aux/t.csv"), ["x"], [["2026-10-16", "1"]])
    assert AF.due(feed, root, NOW)[0]                       # three days old


def test_a_failed_producer_is_recorded_and_waits_before_trying_again(tmp_path, monkeypatch):
    root = str(tmp_path)
    calls = []

    def boom(r, n):
        calls.append(n)
        raise RuntimeError("vendor down")
    monkeypatch.setattr(AF, "FEEDS", (AF.Feed("t", "data/aux/t.csv", boom),))
    rows = AF.refresh_due(root, NOW)
    assert rows[0]["due"] and not rows[0]["ok"] and "vendor down" in rows[0]["error"]
    again = AF.refresh_due(root, NOW.replace(hour=13))
    assert not again[0]["due"] and len(calls) == 1          # within the wait
    later = AF.refresh_due(root, NOW.replace(hour=19))
    assert later[0]["due"] and len(calls) == 2


def test_a_successful_refresh_records_a_vintage(tmp_path, monkeypatch):
    root = str(tmp_path)

    def make(r, n):
        _wide(os.path.join(r, "data/aux/t.csv"), ["x"], [["2026-10-19", "5"]])
        return {"rows": 1}
    monkeypatch.setattr(AF, "FEEDS", (AF.Feed("t", "data/aux/t.csv", make),))
    AF.refresh_due(root, NOW)
    rows = [json.loads(l) for l in open(os.path.join(root, AF.VINTAGES),
                                        encoding="utf-8")]
    assert rows[-1]["feed"] == "t" and rows[-1]["newest"] == "2026-10-19"
    assert len(rows[-1]["digest"]) == 16


def test_no_producer_writes_under_artifacts():
    """The originals are append-only; the producer writes data/aux only."""
    for live, frozen in AF.FILES.values():
        assert live.replace("\\", "/").startswith("data/aux/")
        assert frozen.replace("\\", "/").startswith("artifacts/")
    assert AF.CONSTITUENT_VOLUME.replace("\\", "/").startswith("data/aux/")


def test_the_hunt_names_the_live_file_and_its_producer():
    from adaptive_apex.research import family_scope as fs
    for fam in ("aux_trend", "aux_extreme"):
        _name, path, producer = fs.FEEDS[fam]
        assert path.startswith("data/aux/") and "aux_feeds.py" in producer


def test_the_library_reader_reloads_when_a_feed_changes(tmp_path, monkeypatch):
    import importlib
    rs = importlib.import_module("scripts.run_specifications")
    monkeypatch.setattr(rs, "_AUX", {})
    monkeypatch.setattr(rs, "_AUX_STAMP", ())
    f = tmp_path / "aux.csv"
    _wide(str(f), ["hash-rate"], [["2026-08-24", "1"]])
    monkeypatch.setattr(rs, "_aux_paths", lambda: (f,))
    assert max(rs.load_aux()["hash-rate"]) == "2026-08-24"
    _wide(str(f), ["hash-rate"], [["2026-08-24", "1"], ["2026-10-18", "2"]])
    os.utime(f, (f.stat().st_atime, f.stat().st_mtime + 10))
    assert max(rs.load_aux()["hash-rate"]) == "2026-10-18"
