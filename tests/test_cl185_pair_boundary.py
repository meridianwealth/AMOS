"""CL-185 (F62-BOUNDARY-OWNER-CALLERS): loop_kk_queue's pair screen split its
held-leg walk on the RAW common dates, while the same function's pilot, and every
other caller, splits the label-filtered sequence from WARMUP. Measured 2026-11-19
on the ISUS/BTC-USD proxies: the walk ended at 2024-02-27 (bar 1641) and the
pilot's development window at 2024-05-28 (bar 1704), 63 bars apart.
research/R-CL96-boundary-owner-callers.md is the basis.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated  # noqa: E402

KK = REPO / "scripts" / "loop_kk_queue.py"


def _bars_and_labels(n=900, gap_every=7):
    bars = [f"{2020 + i // 300:04d}-{1 + (i // 25) % 12:02d}-{1 + i % 25:02d}" for i in range(n)]
    bars = sorted(set(bars))
    labels = {d for i, d in enumerate(bars) if i % gap_every}      # some bars unlabelled
    return bars, labels


def test_plant_the_pair_walk_ends_where_the_pair_pilot_splits():
    import scripts.loop_kk_queue as kq
    bars, labels = _bars_and_labels()
    end = kq._pair_dev_end(bars, labels)
    # the pilot's own sequence, as _screen_carry builds it for the spawn
    pilot = [(bars[j], 0.0) for j in range(rs.WARMUP, len(bars)) if bars[j] in labels]
    assert end == boundary_for_dated(pilot).boundary_label
    # and it is NOT the raw-date split the walk used before
    assert end != bars[boundary_for_dated(bars).index]


def test_plant_no_raw_date_split_is_left_in_the_pair_screen():
    tree = ast.parse(KK.read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_screen_carry")
    raw = [c for c in ast.walk(fn) if isinstance(c, ast.Call)
           and getattr(c.func, "id", None) == "boundary_for_dated"
           and c.args and isinstance(c.args[0], ast.Name) and c.args[0].id == "bars"]
    assert not raw, "the walk splits on the raw common dates"
    assert "_pair_dev_end" in ast.unparse(fn)


def test_plant_with_every_bar_labelled_the_split_is_the_owners_rule_on_the_warm_sequence():
    import scripts.loop_kk_queue as kq
    bars, _ = _bars_and_labels()
    end = kq._pair_dev_end(bars, set(bars))
    warm = bars[rs.WARMUP:]
    assert end == warm[int(len(warm) * 0.75)]
