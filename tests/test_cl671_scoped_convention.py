"""F17 / CL-671: a ruled convention VERSION keeps the cell's scope.

Before this fold `family_convention.convention` returned a ruled version's own
candidate and grid, while the cell's scope (`family_scope.cell_params`) reached
only the book through `apply_grid`. So the first v2 ruled for a scoped family
would have judged every cell on the library's baked instrument, and the
forward's derivation, which scopes v2 (`averaged_position.derived_params`,
CL-663), would then have refused each pass at intake.

The plants put a ruled v2 on every scoped family — the book's own candidate and
grid, baked instrument and all, which is exactly what a hand-written version
would carry — and read the creation side through the function the loop calls.
"""
from __future__ import annotations

import pathlib
import re

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import family_convention as fc
from adaptive_apex.research import family_scope as fs
from adaptive_apex.testing import averaged_position as ap

REPO = pathlib.Path(__file__).resolve().parents[1]
SYM = "ADBE.US"


def _interval(family: str) -> str:
    return "1h" if family in fs.INTRADAY_FAMILIES else "1d"


def _book(family: str):
    grid, cand = (fs._PRISTINE[family] if family in fs._PRISTINE else rs.GRIDS[family])
    return [dict(g) for g in grid], dict(cand)


def _scoped_families():
    return [f for f in fs.F04_FAMILIES
            if f in rs.GRIDS and fs.cell_params(f, SYM, _interval(f))]


def _planted_v2(families):
    out = {}
    for f in families:
        grid, cand = _book(f)
        out[f] = [{"version": 2, "candidate": cand, "grid": grid,
                   "ruling": "ADD-1", "effective": "2026-01-01"}]
    return out


SCOPED = _scoped_families()


def test_the_scoped_set_is_the_one_the_row_names():
    # the row names volume_spike, low_vol_rank, lead_lag, the intraday,
    # programme and range families; vrp_timing's scope is empty
    for f in ("volume_spike", "low_vol_rank", "lead_lag", "intraday_momentum",
              "opex_week", "nr7_close", "abnormal_drop"):
        assert f in SCOPED, f


@pytest.mark.parametrize("family", SCOPED)
def test_plant_a_ruled_v2_is_judged_on_the_cell_and_not_the_baked_instrument(family):
    iv = _interval(family)
    over = fs.cell_params(family, SYM, iv)
    versions = _planted_v2([family])
    conv = fs.cell_convention(rs, family, SYM, iv, versions)
    assert conv.version == 2
    assert {**conv.candidate, **over} == conv.candidate, conv.candidate
    for point in conv.grid:
        assert {**point, **over} == point, point


@pytest.mark.parametrize("family", SCOPED)
def test_plant_the_judge_and_the_forward_derive_the_same_v2_point(family):
    """What intake compares at admission (CL-663): the judged candidate against
    the forward's derivation. Unequal, every v2 pass is refused by name."""
    iv = _interval(family)
    versions = _planted_v2([family])
    judged = fs.cell_convention(rs, family, SYM, iv, versions).candidate
    derived = ap.derived_params({"family": family, "instrument": SYM, "interval": iv},
                                versions=versions)
    assert judged == derived


CELL_PATHS = ("judge_survivor", "cross_rule_pool", "run_cell_pipeline")


def _function_sources():
    import ast
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    return {n.name: ast.get_source_segment(src, n) for n in tree.body
            if isinstance(n, ast.FunctionDef) and n.name in CELL_PATHS}


def test_plant_every_cell_path_in_the_loop_reads_the_cell_convention():
    """The judge's grid, the cell's candidate and the cross-rule pool's
    candidates read `cell_convention`; none reads a version without the cell.
    `form_record` is per FAMILY, with no cell, and rightly reads it unscoped."""
    funcs = _function_sources()
    assert set(funcs) == set(CELL_PATHS)
    for name, body in funcs.items():
        assert not re.search(r"_fc_record\.convention\(", body), \
            f"{name} reads the convention without its cell's scope"
        assert "fs.scoped_candidate(" not in body, name
        assert "fs.cell_convention(" in body, name


def test_a_ruled_version_takes_the_scope_through_the_one_owner():
    family = "volume_spike"
    grid, cand = _book(family)
    versions = {family: [{"version": 2, "candidate": cand, "grid": grid,
                          "ruling": "ADD-1", "effective": "2026-01-01"}]}
    plain = fc.convention(family, {family: (grid, cand)}, versions)
    scoped = fc.convention(family, {family: (grid, cand)}, versions, over={"ticker": SYM})
    assert plain.candidate == cand                       # unchanged without a scope
    assert scoped.candidate == {**cand, "ticker": SYM}
    assert scoped.grid == tuple({**g, "ticker": SYM} for g in grid)
    assert scoped.source == plain.source and scoped.version == 2


# ------------------------------------------------------------------ twins
@pytest.mark.parametrize("family", SCOPED)
def test_twin_with_no_version_the_cell_reads_the_scoped_book_as_before(family):
    iv = _interval(family)
    over = fs.cell_params(family, SYM, iv)
    conv = fs.cell_convention(rs, family, SYM, iv, {})
    assert conv.version == 1
    assert conv.candidate == fs.scoped_candidate(rs, family, over)
    assert list(conv.grid) == fs.scoped_grid(rs, family, over)


def test_twin_an_unscoped_family_reads_exactly_what_it_read():
    for family in ("ts_momentum", "rsi_reversion", "rsi2_trend"):
        if family not in rs.GRIDS:
            continue
        conv = fs.cell_convention(rs, family, SYM, "1d", {})
        assert conv.candidate == rs.GRIDS[family][1]
        assert list(conv.grid) == list(rs.GRIDS[family][0])


def test_twin_a_stale_scope_left_on_the_grids_does_not_reach_another_cell():
    family = "volume_spike"
    try:
        fs.apply_grid(rs, family, {"ticker": "OTHER.US"})
        conv = fs.cell_convention(rs, family, SYM, "1d", {})
        assert conv.candidate["ticker"] == SYM
    finally:
        fs.apply_grid(rs, family, None)


def test_twin_the_live_record_has_no_version_so_nothing_moves_today():
    # ~~assert fc.read_versions(REPO) == {}~~ *(dated note, 2026-12-23, F67 / R-CL1131-1, session
    # A1:)* the record now carries the two versions Hussain RULED in ledger addendum 1926
    # (stoch_rsi, breakout), neither a scoped family, so no scoped cell's convention moves.
    live = fc.read_versions(REPO)
    assert set(live) == {"stoch_rsi", "breakout"}
    assert not set(live) & set(SCOPED)
