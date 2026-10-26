"""F47 `HELD-BOOK-SERIES-KEY` (fault CL-147): the held book reads the research
series its own sibling module DECLARES, through one resolver.

THE GAP (R3). `t0_parity.SERIES_SPEC` declares, per registry instrument, the
research series a strategy is replayed on where it differs from the registry
key (ISUS -> SPY.US). Five consumers re-derived that lookup by hand; the held
book and the loop's forward-regime labels did not, so BH-ISUS-001 — admitted,
scored on SPY.US by the paper twin — was excluded as "no cached series for
'ISUS'", an absence that was really a lookup under the wrong key.

Pins, plant first: the declared series is FOUND (RED on the pre-fix tree); an
undeclared instrument resolves to itself byte-identically (the healthy twin);
an exclusion names the key it looked up AND the declaration, so the next
absence is diagnosable; the report says which members stand on a declared
proxy; the live book admits every declared, cached member; no member that was
already in the book moves (no-op proof on the real store); the forward-regime
labels use the same resolver; and the set of modules that read SERIES_SPEC by
hand does not grow.
"""

from __future__ import annotations

import ast
import json
import pathlib

from adaptive_apex.research import held_book as hb
from adaptive_apex.testing import t0_parity

REPO = pathlib.Path(__file__).resolve().parents[1]
CACHE = REPO / "data" / "cache"


def _write_daily(cache: pathlib.Path, stem: str, n: int = 80) -> list:
    rows = [(f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}", 100.0 + i) for i in range(n)]
    with (cache / f"{stem}_daily.csv").open("w", encoding="utf-8") as fh:
        fh.write("date,value\n")
        for d, v in rows:
            fh.write(f"{d},{v}\n")
    return rows


# ---------------------------------------------------------------- the resolver

def test_research_symbol_reads_the_declaration_and_says_so():
    assert t0_parity.research_symbol("ISUS") == ("SPY.US", True)
    assert t0_parity.research_symbol("AMD.US") == ("AMD.US", False)


def test_plant_a_declared_series_is_found_under_its_declared_key(tmp_path):
    """RED on the pre-fix tree: ISUS read `ISUS_daily.csv`, which never existed."""
    rows = _write_daily(tmp_path, "SPY_US")
    rs = hb.load_research_series("ISUS", tmp_path)
    assert rs.symbol == "SPY.US" and rs.declared is True
    assert rs.rows == sorted(rows)


def test_twin_an_undeclared_instrument_resolves_to_itself_byte_identically(tmp_path):
    _write_daily(tmp_path, "AMD_US")
    rs = hb.load_research_series("AMD.US", tmp_path)
    assert rs.symbol == "AMD.US" and rs.declared is False
    assert rs.rows == hb.load_adjusted_series("AMD.US", tmp_path)


def test_an_absent_declared_series_names_both_keys_and_the_declaration(tmp_path):
    reg = [{"strategy_id": "B", "family": "buy_and_hold", "instrument": "ISUS"}]
    frozen = [{"strategy_id": "B", "family": "buy_and_hold", "params": {}}]
    book, excluded = hb.held_book_members(
        reg, frozen, {"B": (1.0, "")},
        series_of=lambda inst: hb.load_research_series(inst, tmp_path).rows,
        cost_of=lambda inst: 0.0005,
        symbol_of=lambda inst: t0_parity.research_symbol(inst))
    assert book == []
    why = excluded["B"]
    assert "no cached series" in why and "'ISUS'" in why and "'SPY.US'" in why
    assert "SERIES_SPEC" in why


# ---------------------------------------------------------------- the live store

def test_the_live_book_admits_every_declared_cached_member():
    book, report = hb.load_held_book(REPO)
    reg = [json.loads(l) for l in
           (REPO / "data/tester/registry.jsonl").read_text(encoding="utf-8").splitlines()
           if l.strip()]
    for row in reg:
        inst = row.get("instrument")
        sym, declared = t0_parity.research_symbol(inst or "")
        if declared and hb.load_adjusted_series(sym, CACHE):
            why = report["excluded"].get(row["strategy_id"], "")
            assert "no cached series" not in why, (row["strategy_id"], why)


def test_the_report_names_each_members_series_and_marks_a_declared_proxy():
    book, report = hb.load_held_book(REPO)
    series = report["series"]
    for sid, _rets, _w in book:
        assert sid in series
        s = series[sid]
        assert set(s) >= {"instrument", "series_symbol", "declared", "bars"}
        assert s["declared"] == (s["series_symbol"] != s["instrument"])
    isus = [v for v in series.values() if v["instrument"] == "ISUS"]
    if isus:
        assert isus[0]["series_symbol"] == "SPY.US" and isus[0]["declared"] is True


def test_no_member_already_in_the_book_moves():
    """The no-op proof on the real store: every member whose instrument is NOT
    declared is replayed from the identical series it was before the fix.

    *Dated note 2026-10-26 (CL-308, prod-8a):* since CL-308 the loader drops
    the returns station 1's defects made (`held_book.member_data`). A CLEAN
    member is still byte-identical to the full replay; a MASKED one must equal
    that same full replay minus exactly the dates its verdict drops — no more,
    no fewer, no value changed. The proof is unweakened for every bar the
    verdict keeps."""
    book, report = hb.load_held_book(REPO)
    reg = {json.loads(l)["strategy_id"]: json.loads(l) for l in
           (REPO / "data/tester/registry.jsonl").read_text(encoding="utf-8").splitlines()
           if l.strip()}
    frozen = {json.loads(l)["strategy_id"]: json.loads(l) for l in
              (REPO / "data/tester/t0_frozen.jsonl").read_text(encoding="utf-8").splitlines()
              if l.strip()}
    from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS, asset_class_of
    for sid, rets, _w in book:
        inst = reg[sid]["instrument"]
        if t0_parity.research_symbol(inst)[1]:
            continue
        old = hb.load_adjusted_series(inst, CACHE)
        ref, _ = hb.replay_daily_returns(frozen[sid]["family"], frozen[sid].get("params", {}),
                                         old, SIDE_COST_BY_CLASS[asset_class_of(inst)])
        verdict = (report.get("data") or {}).get(sid, {}).get("verdict", hb.CLEAN)
        if verdict == hb.CLEAN:
            assert rets == ref, sid
            continue
        if verdict == hb.REPAIRED:      # CL-40 changed the series, by ruling
            continue
        from adaptive_apex.research import gate_authority
        md = hb.member_data(inst, old, registry=gate_authority.load(str(REPO)))
        assert md.verdict == verdict and len(md.segments) == 1, (sid, verdict)
        assert rets == {d: v for d, v in ref.items() if d not in set(md.drop)}, sid


# ---------------------------------------------------------------- the one reader

def test_the_forward_regime_labels_use_the_same_resolver():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    i = src.index("def _forward_regime")
    body = src[i:src.index("\ndef ", i + 1)]
    assert "load_research_series(" in body
    assert "load_adjusted_series(" not in body


#: The modules that read `SERIES_SPEC` BY HAND, measured 2026-10-08 with this
#: test's own scan. Each re-derives `SERIES_SPEC.get(inst, {}).get("symbol",
#: inst)` or branches on membership; held_book did neither, which is CL-147.
#: A NEW consumer goes through `t0_parity.research_symbol` — the set may
#: shrink as consumers migrate, never grow.
#:
#: ~~{"adaptive_apex/health/watcher.py", "scripts/measure_strategy_metrics.py",
#: "scripts/mc_live_edge_monitor.py", "scripts/t0_parity_run.py",
#: "scripts/t1_paper_run.py"}~~ — SHRUNK TO EMPTY 2026-10-17 (CL-186, row L33's
#: unfinished (b), finished under ledger addendum 777): the five migrated to
#: `research_symbol` and, for the two daily runners' field override,
#: `t0_parity.series_spec`, each reading the same value as before.
HAND_READERS: set = set()


def test_the_set_of_hand_readers_of_the_declaration_does_not_grow():
    found = set()
    for root in ("adaptive_apex", "scripts", "tools"):
        for p in (REPO / root).rglob("*.py"):
            rel = p.relative_to(REPO).as_posix()
            if rel == "adaptive_apex/testing/t0_parity.py":
                continue
            try:
                tree = ast.parse(p.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError):
                continue
            if any(isinstance(n, ast.Name) and n.id == "SERIES_SPEC"
                   for n in ast.walk(tree)):
                found.add(rel)
    assert found <= HAND_READERS, sorted(found - HAND_READERS)
