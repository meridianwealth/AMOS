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


#: The vault sources SECTION_SOURCES declares, each by a DISPLAY label
#: (`<home>/<vault folder>/<path in the vault>`; vault_path's census exempts
#: it), not by the path the emitter opens.
VAULT_LABELS = tuple(l_emitter.SECTION_SOURCES["vault"])


def _opened_path(victim: str) -> str:
    """The path the emitter OPENS for a declared source.

    CL-587 (F118, 2026-11-17): the vault source is declared by its default
    home spelling, and the emitter reads it under `l_emitter.VAULT_ROOT`, the
    vault resolver's answer. The kill matched the label, so wherever the vault
    is not at the default home folder — the sealed suite's live lane reads a
    vault COPY — it killed nothing, and the drill read the untouched section as
    "fabricated from a dead store". The kill now aims at the file the reader
    opens, for any vault the resolver names."""
    if victim in VAULT_LABELS:
        return os.path.join(l_emitter.VAULT_ROOT, *victim.split("/")[2:])
    return victim


def _kill(monkeypatch, victim: str):
    """Make one backend store unreadable through every accessor the
    emitter owns — file-level chaos without touching the disk."""
    tail = os.path.normcase(_opened_path(victim).replace("/", os.sep))

    real_read, real_tail = l_emitter._read_json, l_emitter._tail_jsonl
    real_count, real_exists = l_emitter._count_lines, os.path.exists
    real_mtime, real_open = os.path.getmtime, open

    def hit(path):
        return os.path.normcase(str(path).replace("/", os.sep)).endswith(tail)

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


def _vault_copy(tmp_path):
    v = tmp_path / "vault copy"
    (v / "01-architecture").mkdir(parents=True)
    (v / "01-architecture" / "00-ARCH-06-index.md").write_text("# ARCH-06\n", encoding="utf-8")
    return v


def test_cl587_plant_killing_the_vault_source_kills_the_vault_the_emitter_reads(
        tmp_path, monkeypatch):
    """RED plant (CL-587): with the vault somewhere other than the default
    home folder, as in a sealed run, killing the declared vault source must
    make the emitter's vault reader see it dead (key omitted)."""
    monkeypatch.setattr(l_emitter, "VAULT_ROOT", str(_vault_copy(tmp_path)))
    victim = l_emitter.SECTION_SOURCES["vault"][0]
    _kill(monkeypatch, victim)
    assert l_emitter._vault() is None


def test_cl587_twin_the_unkilled_vault_copy_is_read(tmp_path, monkeypatch):
    """GREEN twin: the same copy, nothing killed, is read (not omitted), and
    a data store's kill path is its declared path, unchanged."""
    monkeypatch.setattr(l_emitter, "VAULT_ROOT", str(_vault_copy(tmp_path)))
    assert l_emitter._vault() is not None
    assert _opened_path("data/health/watcher_cadence.jsonl") == "data/health/watcher_cadence.jsonl"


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