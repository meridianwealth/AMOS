"""CL-496 (F124): `_wilder_rsi` counts its 50 x n seed in bars that MOVE an
average, so a run of unchanged closes longer than the seed can no longer put
the window inside the run.

Research `research/R-CL496-wilder-seed.md`; gate `scripts/mc_cl496_wilder_seed.py`.
"""
from __future__ import annotations

import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs          # noqa: E402
import scripts.mc_cl496_wilder_seed as g          # noqa: E402


def _walk(seed, m=500, run_at=None, run_len=0):
    rnd, px, s = random.Random(seed), 80.0, []
    for i in range(m):
        if i == run_at:
            for _ in range(run_len):
                s.append((f"d{len(s):05d}", round(px, 4)))
        px *= 1 + rnd.gauss(0, 0.01)
        s.append((f"d{len(s):05d}", round(px, 4)))
    return s


def test_a_run_longer_than_the_seed_reads_full_history_wilder():
    s = _walk(1, run_at=250, run_len=3 * rs.WILDER_SEED_BARS * 2)   # 300 > 100
    o = g.oracle(s, 2)
    for i in range(3, len(s)):
        assert abs(rs._wilder_rsi(s, i, 2) - o[i]) <= 1e-9, i


def test_the_old_seed_rule_was_off_on_the_same_series():
    s = _walk(1, run_at=250, run_len=3 * rs.WILDER_SEED_BARS * 2)
    old, o = g._counted_all(50), g.oracle(s, 2)
    assert max(abs(old(s, i, 2) - o[i]) for i in range(3, len(s))) > 1.0


def test_a_series_with_no_unchanged_close_computes_exactly_as_before():
    rnd, px, s = random.Random(7), 50.0, []
    for i in range(700):
        px *= 1 + rnd.gauss(0, 0.01)
        s.append((f"d{i:04d}", px))                  # unrounded: no zero change
    old = g._counted_all(50)
    for n in (2, 7, 14):
        for i in range(n + 1, len(s), 5):
            assert rs._wilder_rsi(s, i, n) == old(s, i, n)


def test_the_exactness_claim_stands_only_inside_its_strike():
    src = (REPO / "scripts" / "run_specifications.py").read_text(encoding="utf-8")
    assert "~~That is exact to float precision for any n~~" in src
    assert "CL-496" in src and "research/R-CL496-wilder-seed.md" in src


def test_the_gate_declares_r24():
    sys.path.insert(0, str(REPO / "tools"))
    import r24_conformance as r24
    decl = r24.read_r24(str(REPO / "scripts" / "mc_cl496_wilder_seed.py"))
    assert r24.conforms(decl) == []


def test_the_gate_reads_green_on_a_small_planted_run():
    r = g.run_planted(9, 12, rs._wilder_rsi)
    assert r["worlds_off"] == 0, r
    assert g.run_planted(9, 12, g._counted_all(50))["worlds_off"] > 0
