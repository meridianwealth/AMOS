"""CL-234 (F22 third fold, 2026-10-16): the store freeze holds for EVERY read
style, and says when a read got past it.

Each plant changes a store between two reads inside one freeze and requires
the second read to see the first state — the property the metamorphic pair
needs. On the three-name freeze (HEAD before this fold) the pathlib, stat,
existence and listing plants read the CHANGED state; the builtins.open twin
passed there and passes here. The freeze's notion of a store is redirected to
a temporary folder, so no test touches the live `data/` tree, except the last,
which only READS it through a real `build_l`.
"""
from __future__ import annotations

import os
import pathlib

import pytest

import tests.frozen_stores as fs


@pytest.fixture()
def store(tmp_path, monkeypatch):
    root = tmp_path / "data"
    root.mkdir()
    monkeypatch.setattr(fs, "DATA", str(root) + os.sep)
    f = root / "ledger.jsonl"
    f.write_text("one\n", encoding="utf-8")
    return root, f


def _grow(f: pathlib.Path):
    with open(f, "a", encoding="utf-8") as fh:
        fh.write("two\n")


READS = {
    "builtins.open": lambda f: open(f, encoding="utf-8").read(),
    "Path.read_text": lambda f: f.read_text(encoding="utf-8"),
    "Path.open": lambda f: f.open(encoding="utf-8").read(),
    "Path.read_bytes": lambda f: f.read_bytes(),
    "Path.stat().st_size": lambda f: f.stat().st_size,
    "os.path.getsize": lambda f: os.path.getsize(f),
}


@pytest.mark.parametrize("style", sorted(READS))
def test_a_store_that_grows_inside_the_freeze_reads_its_first_state(store, style):
    _root, f = store
    read = READS[style]
    with fs.frozen_stores() as fz:
        first = read(f)
        _grow(f)                      # a write mode: never frozen, never tripped
        assert read(f) == first, f"{style} read through the freeze"
    assert fz.bypassed == []
    assert read(f) != first           # outside the freeze the growth is visible


def test_a_store_that_appears_inside_the_freeze_stays_absent(store):
    root, _f = store
    new = root / "later.json"
    with fs.frozen_stores():
        assert not new.exists() and not os.path.exists(new) and not new.is_file()
        with pytest.raises(FileNotFoundError):
            new.stat()                # each operation is frozen at ITS first answer
        names = sorted(os.listdir(root))
        it = sorted(p.name for p in root.iterdir())
        new.write_text("{}", encoding="utf-8")
        assert not new.exists() and not os.path.isfile(new)
        assert sorted(os.listdir(root)) == names
        assert sorted(p.name for p in root.iterdir()) == it
        with pytest.raises(FileNotFoundError):
            new.stat()
    assert new.exists()


def test_a_read_outside_the_choke_point_is_recorded_as_a_bypass(store):
    _root, f = store
    with fs.frozen_stores() as fz:
        fd = os.open(f, os.O_RDONLY)  # no Python-level name the freeze replaces
        os.close(fd)
    assert [e for e, _p in fz.bypassed] == ["open"]


def test_the_twin_reads_unchanged_stores_identically_and_records_nothing(store):
    _root, f = store
    with fs.frozen_stores() as fz:
        vals = [READS[s](f) for s in sorted(READS)]
        assert [READS[s](f) for s in sorted(READS)] == vals
    assert fz.bypassed == []


def test_writes_and_non_store_paths_are_untouched(store, tmp_path):
    _root, f = store
    other = tmp_path / "code.txt"
    other.write_text("a", encoding="utf-8")
    with fs.frozen_stores() as fz:
        other.write_text("b", encoding="utf-8")
        assert other.read_text(encoding="utf-8") == "b"
        with open(f, "a", encoding="utf-8") as fh:
            fh.write("x\n")
    assert f.read_text(encoding="utf-8").endswith("x\n")
    assert fz.bypassed == []


def test_the_emitter_reads_nothing_of_data_past_the_freeze():
    """The docstring's claim, checked on the real reader: a full `build_l`
    under the freeze leaves the tripwire empty. Before this fold the emitter
    made 84 existence checks and 2 listings of data/ outside the freeze."""
    from adaptive_apex.reporting import l_emitter
    with fs.frozen_stores() as fz:
        assert l_emitter.build_l(now=1.7893e9) is not None
    assert fz.bypassed == [], fz.bypassed[:10]
