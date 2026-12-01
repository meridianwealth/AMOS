"""F10 / CL-1006 (R-CL1006-1 part C+S, PROVISIONAL): a derived cost figure's
VINTAGE is pinned, and a check reads a moved vintage as STATE, a rule move on
unchanged bytes as FAIL, and an append after a closed window as PASS.

The plants are the pre-registered events of research/R-CL1006-1-calibration-
bytes-ask.md section 5 (N append, R revision inside the window, M rule move),
on a planted Roll world in a temporary cache. On HEAD before this build the
module does not exist, and the gate's I5 read the revision as FAIL, the same
verdict as a rule move.
"""
from __future__ import annotations

import random
from dataclasses import replace
from datetime import date, datetime, timedelta

import pytest

from adaptive_apex.research import calibration_pins as cp
from adaptive_apex.research import cell_cost as cl

SYM = "ZZPIN.US"
AS_OF = date(2026, 9, 22)
CONST_RT = 2 * 5.51 / 1e4          # the knowledge gate's CONSTANT_RT


def _bars(seed: int, spread_bps: float = 50.0, start=datetime(2025, 9, 23, 14, 30)):
    """A Roll world: efficient price a random walk, each close half a spread
    from it on a random side; 26 bars a regular-session day, weekdays only."""
    rng = random.Random(seed)
    px, out, t = 40.0, [], start
    while t.date() < date(2026, 10, 20):
        if t.weekday() < 5:
            for k in range(26):
                px *= 1 + rng.gauss(0, 0.0004)
                side = 1 if rng.random() < 0.5 else -1
                close = px * (1 + side * spread_bps / 2e4)
                out.append([(t + timedelta(minutes=15 * k)).strftime("%Y-%m-%d %H:%M"), close])
        t += timedelta(days=1)
    return out


def _write(tmp_path, rows):
    p = tmp_path / f"{SYM.replace('.', '_')}_15m.csv"
    p.write_text("date,value\n" + "".join(f"{d},{v:.6f}\n" for d, v in rows), encoding="utf-8")
    return str(tmp_path)


def _observe(cache):
    pin = cp.observe(SYM, AS_OF, recorded_on="2026-12-01", cache_dir=cache, equity_rt=CONST_RT)
    assert pin is not None and pin.digest
    return pin


def _read(pin, cache, derive=cl.derive_us_equity):
    d = derive(SYM, as_of=pin.as_of, equity_rt=CONST_RT, cache_dir=cache)
    return cp.read_leg(pin, d, cp.window_fingerprint(SYM, pin.as_of, cache))


def test_plant_a_vendor_revision_inside_the_closed_window_reads_state_with_both_digests(tmp_path):
    rows = _bars(1006)
    cache = _write(tmp_path, rows)
    pin = _observe(cache)
    rng = random.Random(7)
    inside = [i for i, (d, _v) in enumerate(rows) if d[:10] < AS_OF.isoformat()]
    for i in rng.sample(inside, len(inside) // 10):          # q = 0.10, the prereg's middle
        rows[i] = [rows[i][0], rows[i][1] * (1 + rng.choice((-1, 1)) * 0.004)]
    _write(tmp_path, rows)
    word, what = _read(pin, cache)
    now = cp.window_fingerprint(SYM, AS_OF, cache)
    assert word == cp.STATE, what
    assert pin.digest in what and now.digest in what and now.digest != pin.digest
    assert cp.verdict([cp.PASS, word]) == cp.STATE          # never PASS


def test_twin_an_append_after_the_closed_window_reads_pass(tmp_path):
    rows = _bars(1006)
    cache = _write(tmp_path, rows)
    pin = _observe(cache)
    last = datetime.strptime(rows[-1][0], "%Y-%m-%d %H:%M")
    rows += [[(last + timedelta(days=1, minutes=15 * k)).strftime("%Y-%m-%d %H:%M"), 41.0]
             for k in range(52)]
    _write(tmp_path, rows)
    word, what = _read(pin, cache)
    assert word == cp.PASS, what


def test_plant_a_rule_move_on_unchanged_bytes_reads_fail_never_state(tmp_path):
    cache = _write(tmp_path, _bars(1006))
    pin = _observe(cache)

    def shifted(symbol, *, as_of, **kw):       # the prereg's M: a window shifted 30 days
        return cl.derive_us_equity(symbol, as_of=as_of - timedelta(days=30), **kw)

    word, what = _read(pin, cache, derive=shifted)
    if cp.reproduces(pin, shifted(SYM, as_of=AS_OF, equity_rt=CONST_RT, cache_dir=cache)):
        pytest.skip("this world's shift reproduces within 0.01 bps (the prereg's I2 2.67%)")
    assert word == cp.FAIL and "the rule moved" in what, what


def test_an_unpinned_registered_figure_reads_state_only_on_a_recorded_move(tmp_path):
    cache = _write(tmp_path, _bars(1006))
    seen = _observe(cache)
    off = (seen.spread or 0.0) + 5.0
    moved = cp.Pin(SYM, AS_OF, "THIN_ROLL", off, None, None, "2026-09-22", "registry v1", "a recorded move")
    bare = replace(moved, moved=None)
    assert _read(moved, cache)[0] == cp.STATE
    assert _read(bare, cache)[0] == cp.FAIL


def test_an_unreadable_series_reads_unmeasured_and_the_verdict_fails(tmp_path):
    pin = cp.Pin(SYM, AS_OF, "THIN_ROLL", 50.0, "0" * 16, 1, "2026-12-01", "observed")
    word, what = _read(pin, str(tmp_path))
    assert word == cp.UNMEASURED and "ZZPIN_US_15m.csv" in what
    assert cp.verdict([cp.STATE, word]) == cp.FAIL


def test_the_pin_reads_exactly_the_rows_the_derivation_consumes(tmp_path):
    cache = _write(tmp_path, _bars(1006))
    path = cl._cache_file(SYM, "15m", cache)
    assert [v for _d, v in cl.window_rows(path, AS_OF, "value")] == cl._read_window(path, AS_OF, "value")


def test_every_registered_v1_row_of_the_knowledge_gate_has_a_pin():
    import importlib.util
    import pathlib
    p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "mc_f10_cost_knowledge_and_bounds.py"
    spec = importlib.util.spec_from_file_location("_kg_cl1006", p)
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    pinned = {(x.symbol, x.case, x.spread) for x in cp.REGISTERED_V1}
    assert set(g.REGISTERED_US) == pinned
    # each registered symbol also carries an observed vintage, so the rule stays under test
    assert {x.symbol for x in cp.OBSERVED} >= {s for s, _c, _x in g.REGISTERED_US}
