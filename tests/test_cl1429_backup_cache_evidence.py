"""F104 / CL-1429: the nightly backup skipped ALL of `data/cache/` as "the vendor
series cache (refetchable)", but `data/cache/vintages/` holds the append-only
vintage ledgers and `vintages/kept/` the superseded vendor bytes, which the
vendor never serves again. Research note `research/R-CL1429-backup-cache-evidence.md`.

Each RED plant is an irreplaceable file under `data/cache/` that the copy must
carry; each GREEN twin is a refetchable file on the same path that it must keep
skipping. Synthetic estates only, built by the real `copy_estate`, restored by the
real `store_restore_drill`.
"""
from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import backup as B
from adaptive_apex.governance import git_env
from adaptive_apex.governance import live_stores as LS

SINCE = 2_000_000_000.0

#: irreplaceable: the vintage ledger, its kept superseded bytes, a Binance vintage
#: ledger, an E-class fetch log and a W-class hand file (classed by the live table)
VINTAGE = "data/cache/vintages/BDX_US_daily.jsonl"
KEPT = "data/cache/vintages/kept/BDX_US_daily.a8796acd1ce00a60.csv"
BIN_VINTAGE = "data/cache/binance_ohlcv/vintages/0G-USD_CC_1h.jsonl"
E_LOG = "data/cache/publish_events.jsonl"
W_HAND = "data/cache/catalogue_spus.hand-2026-09-09.json"
#: refetchable: a series CSV, a Binance OHLCV CSV, a lock beside a ledger
SERIES = "data/cache/BDX_US_daily.csv"
BIN_CSV = "data/cache/binance_ohlcv/0G-USD_CC_1h.csv"
LOCK = "data/cache/vintages/BDX_US_daily.jsonl.lock"

KEEP = (VINTAGE, KEPT, BIN_VINTAGE, E_LOG, W_HAND)
SKIP = (SERIES, BIN_CSV, LOCK)


def _g(repo, *a):
    env = git_env.scratch_env(repo, GIT_AUTHOR_NAME="s", GIT_AUTHOR_EMAIL="s@s",
                              GIT_COMMITTER_NAME="s", GIT_COMMITTER_EMAIL="s@s")
    r = git_env.run_scratch(["git", "-C", str(repo), *a], check=False, text=True, encoding="utf-8",
                            errors="replace", env=env)
    assert r.returncode == 0, r.stderr


@pytest.fixture()
def live():
    d = Path(tempfile.mkdtemp(prefix="b1429_"))
    lv = d / "live"
    for rel in KEEP + SKIP:
        p = lv / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if rel.endswith(".jsonl"):
            p.write_bytes(b'{"digest":"a"}\n{"digest":"b"}\n')
        else:
            p.write_text("x\n")
    (lv / "data" / "s").mkdir(parents=True)
    (lv / "data" / "s" / "rows.jsonl").write_bytes(b'{"a":1}\n')
    git_env.run_scratch(["git", "init", "-q", "-b", "main", str(lv)], env=git_env.scratch_env(lv), check=True)
    (lv / ".gitignore").write_text("data/\n")
    (lv / "code.py").write_text("1\n")
    _g(lv, "add", "-A")
    _g(lv, "commit", "-q", "-m", "c")
    yield lv
    shutil.rmtree(d, ignore_errors=True)


def test_the_plant_paths_carry_the_classes_the_live_table_gives():
    """Guard on the plants themselves: if the class table moves, the plants
    below would test something else."""
    assert LS.classify(E_LOG) == LS.E
    assert LS.classify(W_HAND) == LS.W
    assert LS.classify(KEPT) == LS.U          # kept by its vintages path, not its class
    assert LS.classify(SERIES) == LS.U


@pytest.mark.parametrize("rel", KEEP)
def test_plant_an_irreplaceable_cache_file_is_a_store_the_copy_carries(live, rel):
    """RED on HEAD: `SKIP_DATA_DIRS` pruned the whole of `data/cache/`."""
    assert rel in B._store_files(str(live))
    assert B.excluded(rel) is None


@pytest.mark.parametrize("rel", SKIP)
def test_twin_a_refetchable_cache_file_stays_out_of_the_copy(live, rel):
    assert rel not in B._store_files(str(live))
    assert B.excluded(rel) is not None


def test_plant_the_copy_writes_the_vintage_record_and_the_drill_gives_it_back(live, tmp_path):
    """RED on HEAD: end to end on the real copy and the real store drill."""
    c = B.copy_estate(str(live), {"repo": str(live)}, str(tmp_path / "dest"), "2026-12-21")
    assert c.ok, c.error
    man = json.loads((Path(c.path) / B.MANIFEST).read_text(encoding="utf-8"))
    for rel in KEEP:
        assert "stores/" + rel in man["files"], rel
    for rel in SKIP:
        assert "stores/" + rel not in man["files"], rel
    d = B.store_restore_drill(c.path, str(live), str(tmp_path / "scratch"), copy_started_epoch=SINCE)
    assert d.ok, d.problems
    assert (tmp_path / "scratch" / VINTAGE).read_bytes() == (live / VINTAGE).read_bytes()
    assert (tmp_path / "scratch" / KEPT).is_file()


def test_plant_a_vintage_ledger_rewritten_after_the_copy_is_a_drill_problem(live, tmp_path):
    """RED on HEAD (the ledger was never copied, so no drill could see it): a
    vintage ledger whose copied rows are not a prefix of live is a problem."""
    c = B.copy_estate(str(live), {"repo": str(live)}, str(tmp_path / "dest"), "2026-12-21")
    assert c.ok, c.error
    (live / VINTAGE).write_bytes(b'{"digest":"Z"}\n{"digest":"b"}\n{"digest":"c"}\n')
    d = B.store_restore_drill(c.path, str(live), str(tmp_path / "scratch"), copy_started_epoch=SINCE)
    assert not d.ok
    assert any(VINTAGE in p and "prefix" in p for p in d.problems), d.problems


def test_twin_a_vintage_ledger_grown_after_the_copy_holds(live, tmp_path):
    c = B.copy_estate(str(live), {"repo": str(live)}, str(tmp_path / "dest"), "2026-12-21")
    assert c.ok, c.error
    with open(live / VINTAGE, "ab") as fh:
        fh.write(b'{"digest":"c"}\n')
    d = B.store_restore_drill(c.path, str(live), str(tmp_path / "scratch"), copy_started_epoch=SINCE)
    assert d.ok, d.problems
    assert d.grown_rows >= 1


def test_plant_a_new_vintages_folder_anywhere_under_the_cache_is_kept(live):
    """What the mechanism does that the row's check does not require (R3): a
    vendor adapter that opens its OWN `vintages/` ledger tomorrow is copied
    without a table edit, as `binance_ohlcv/vintages/` already shows."""
    rel = "data/cache/newvendor/vintages/kept/X.0123.csv"
    p = live / rel
    p.parent.mkdir(parents=True)
    p.write_text("x\n")
    assert rel in B._store_files(str(live))
