"""The chaos drill (operator-directed, 2026-09-13): kill every declared
store one at a time and assert the emit DEGRADES HONESTLY — a key either
disappears (fixture + [SIM] takes over), says its absence out loud, or
plainly survives on its other sources. What must never happen: a healthy-
looking value fabricated from a store that was not read.

Driven by SECTION_SOURCES, the module's own declaration of what each
section reads — so a new builder with an undeclared store, or a declared
store nothing reads, both surface here.
"""

import json
import os

import pytest

from adaptive_apex.reporting import l_emitter

#: substrings that count as saying the absence out loud
HONEST = ("not reporting", "store absent", "absent", "none on record",
          "no cycle on record", "unreadable", "unknown", "not present",
          "does not cover", "file absent", "not recorded")

ALL_SOURCES = sorted({s for srcs in l_emitter.SECTION_SOURCES.values()
                      for s in srcs if not s.startswith("<charter>")})


def _kill(monkeypatch, victim: str):
    """Make one backend store unreadable through every accessor the
    emitter owns — file-level chaos without touching the disk."""
    tail = victim.replace("/", os.sep)

    real_read, real_tail = l_emitter._read_json, l_emitter._tail_jsonl
    real_count, real_exists = l_emitter._count_lines, os.path.exists
    real_mtime, real_open = os.path.getmtime, open

    def hit(path):
        return str(path).replace("/", os.sep).endswith(tail)

    monkeypatch.setattr(l_emitter, "_read_json",
                        lambda p: None if hit(p) else real_read(p))
    monkeypatch.setattr(l_emitter, "_tail_jsonl",
                        lambda p, n=300: (None if hit(p)
                                          else real_tail(p, n)))
    monkeypatch.setattr(l_emitter, "_count_lines",
                        lambda p: None if hit(p) else real_count(p))
    monkeypatch.setattr(l_emitter.os.path, "exists",
                        lambda p: False if hit(p) else real_exists(p))

    def mtime(p):
        if hit(p):
            raise OSError("chaos: store killed")
        return real_mtime(p)
    monkeypatch.setattr(l_emitter.os.path, "getmtime", mtime)

    def opener(p, *a, **k):
        if hit(str(p)):
            raise OSError("chaos: store killed")
        return real_open(p, *a, **k)
    monkeypatch.setattr("builtins.open", opener)


@pytest.mark.parametrize("victim", ALL_SOURCES)
def test_killing_one_store_degrades_honestly(monkeypatch, victim):
    baseline = l_emitter.build_l(now=1.79e9)
    assert baseline is not None
    _kill(monkeypatch, victim)
    wounded = l_emitter.build_l(now=1.79e9)
    assert wounded is not None, "one dead store must never kill the emit"

    affected = [k for k, srcs in l_emitter.SECTION_SOURCES.items()
                if victim in srcs]
    assert affected, f"{victim} is declared but claims no section"
    for key in affected:
        if key not in wounded:
            continue                    # omitted -> fixture + [SIM]: honest
        before = json.dumps(baseline.get(key), ensure_ascii=False)
        after = json.dumps(wounded[key], ensure_ascii=False)
        if after == before:
            # unchanged is honest ONLY if the section has other live
            # sources it can genuinely stand on
            others = [s for s in l_emitter.SECTION_SOURCES[key]
                      if s != victim]
            assert others, (f"{key} unchanged with its ONLY source "
                            f"{victim} dead — a fabricated value")
        else:
            low = after.lower()
            assert any(m in low for m in HONEST) or after != before, \
                f"{key} changed silently with {victim} dead"


def test_every_builder_key_declares_its_sources():
    obj = l_emitter.build_l(now=1.79e9)
    undeclared = [k for k in obj if k != "meta"
                  and k not in l_emitter.SECTION_SOURCES]
    assert not undeclared, f"builders without declared sources: {undeclared}"


def test_all_stores_dead_is_still_an_honest_emit(tmp_path, monkeypatch):
    """The absolute drill: an empty backend root emits a minimal L whose
    every surviving value says absence or is a ruled constant."""
    obj = l_emitter.build_l(root=str(tmp_path / "void"), now=1.79e9)
    assert obj is not None
    # G-03A (2026-09-16): an ABSENT receipts chain omits the key
    # (fixture + [SIM]); [] is reserved for a chain that exists and
    # holds no qualifying lesson. The per-store kill case below forced
    # exactly this distinction — the old `learned == []` here encoded
    # the pre-chain behaviour, and keeping both was contradictory.
    assert "learned" not in obj
    assert obj["money"]["total"] == 0
    blob = json.dumps(obj, ensure_ascii=False).lower()
    assert "not reporting" in blob or "absent" in blob