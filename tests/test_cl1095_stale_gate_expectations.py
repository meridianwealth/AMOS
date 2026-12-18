"""F118 / CL-1095 (session A4, 2026-12-18; research/R-CL1095-red-gates-routed.md).

Three gates read RED on every promotion because a RULED build changed the shipped code they score and the gate
was not carried: mc_cl140 (R-CL774-1 (d) Rd-1, 907e1dab), mc_cl741 (R-CL741-1 option (c'), 9a0f7d2c) and
mc_cl875 (R-CL875-1 option r, 1c9c9874). Each repair keeps the gate's pre-registered question on the shipped path.

PLANTS fail on b9d6feca (the gates as they were); TWINS hold on both. The gates' own artifacts are not written
here: each test calls the gate's functions, never its main."""
import importlib.util
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _gate(name):
    spec = importlib.util.spec_from_file_location(f"_{name}", os.path.join(ROOT, "scripts", f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ mc_cl140
def test_plant_cl140_ruled_worlds_agree_with_the_shipped_discipline():
    """The twin of leg 1 finds NOTHING on the shipped holdout_discipline once the worlds carry Rd-1's target
    block; on b9d6feca it found 41-46 per seed, and leg 1b could not reach RETRY_ALLOWED."""
    m = _gate("mc_cl140_holdout_discipline")
    for seed in (7, 11):
        out = m.leg1(m.discipline_worlds(seed))
        assert not out["twin_findings"], out["twin_findings"][:3]
        assert out["anti_vacuity"]["ok"], out["anti_vacuity"]
        assert all(n > 0 for n in out["plants"].values()), out["plants"]


def test_plant_cl140_gate_rows_carry_moments_and_an_own_inf_minTRL_retries_at_the_target():
    """The gate's rows carry Rd-1's moments (b9d6feca's _row could not), a row without them reads UNDECIDABLE,
    and an own MinTRL of inf retries at the target block plus the embargo, not one bar sooner."""
    m = _gate("mc_cl140_holdout_discipline")
    hd = m.hd
    rows = [m._row("2026-01-01", False, 800, 100.0, 10, moments=None)]
    assert hd.decide(hd.read_prior(rows), new_observations=10 ** 9).decision == hd.UNDECIDABLE
    rows = [m._row("2026-01-01", False, 800, float("inf"), 10)]
    assert hd.decide(hd.read_prior(rows), new_observations=800 + 109).decision == hd.FAIL_OF_RECORD_STANDS
    assert hd.decide(hd.read_prior(rows), new_observations=800 + 110).decision == hd.RETRY_ALLOWED


# ------------------------------------------------------------------ mc_cl741
def _cl741_row(m, median, p90):
    return {"run_on": "2026-12-18", "venue": "ibkr", "instrument": None, "source": "plant", "measured": True,
            "median_spread_bps": median, "p90_spread_bps": p90, "two_sided": 50, "samples": 50}


def test_plant_cl741_arm_a_is_the_median_alone_and_arm_c_reads_both():
    """A row whose median matches the registered spread and whose p90 does not: arm a (the pre-build reader)
    reads EQUAL, arm c reads STATISTIC_DEPENDENT. On b9d6feca arm a was the shipped reader on the row as written,
    which already reads c', so arm a read STATISTIC_DEPENDENT and the plant arm vanished."""
    m = _gate("mc_cl741_undeclared_statistic")
    reg = m.CR.build_default_registry()
    target = m.undeclared_target(reg)
    reg_bps = target.spread_bps
    row = dict(_cl741_row(m, reg_bps, reg_bps * 3), venue="ibkr", instrument=target.instrument_id, source="quote sample")
    a, c = m.read_arms(row, "2026-12-18", reg)
    assert (a, c) == ("EQUAL", "STATISTIC_DEPENDENT")


def test_twin_cl741_the_shipped_reader_is_arm_c():
    """The shipped reader on the row as written gives arm c's verdict: what 9a0f7d2c shipped, as ruled."""
    m = _gate("mc_cl741_undeclared_statistic")
    reg = m.CR.build_default_registry()
    target = m.undeclared_target(reg)
    reg_bps = target.spread_bps
    for med, p90 in ((reg_bps, reg_bps), (reg_bps, reg_bps * 3), (reg_bps * 3, reg_bps * 4)):
        row = dict(_cl741_row(m, med, p90), venue="ibkr", instrument=target.instrument_id, source="quote sample")
        shipped = m.VF.drift_vs_registry([row], on="2026-12-18", registry=reg)[0]["status"]
        assert shipped == m.read_arms(row, "2026-12-18", reg)[1]


# ------------------------------------------------------------------ mc_cl875
def test_plant_cl875_o0_is_the_pre_build_map_and_the_run_is_not_void():
    """o0 is the shipped map less the three ruled keys; with it no seed reads VOID and r holds. On b9d6feca o0
    was the shipped map, which IS r since 1c9c9874, so G1 and G2 could not both hold and every seed read VOID."""
    m = _gate("mc_cl875_1_gics_vintage")
    from adaptive_apex.compliance.ratio_screen import gic_exclusion
    known, names = m.load_names()
    pre = m.pre_build_exclusions()
    assert not set(m.O2_KEYS) & set(pre)
    run = m.run_seed(875, known, names, [], pre, gic_exclusion)
    assert not run["void"], run["plants"]
    assert run["options"]["r"]["holds"]
    assert "K1|2023" in run["options"]["o0"]["failing"]


def test_twin_cl875_the_shipped_map_as_o0_still_reads_void():
    """The guard that kept the gate honest still fires: hand it the SHIPPED map as o0 and G2 (the defect
    reproduces) fails, so the run is VOID, not a silent PASS."""
    m = _gate("mc_cl875_1_gics_vintage")
    from adaptive_apex.compliance.ratio_screen import GIC_EXCLUSIONS, gic_exclusion
    known, names = m.load_names()
    run = m.run_seed(875, known, names, [], dict(GIC_EXCLUSIONS), gic_exclusion)
    assert run["void"] and run["plants"]["G2_defect_reproduces"] is False
