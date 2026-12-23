"""F70 / CL-1437: the seam witness reading reads a YOUNG raw split
ALREADY_ADJUSTED (`split_adjust.read_record` by `witness_seam`), a DECIDED
verdict, so the raw jump is served while the record reads as handled.

Reproduced on HEAD alone 2026-12-21 (session A7), `scripts/mc_f70_data_acts.py`
part_s7, LOCATED_STEP off: seed 20261219 6 rows (ratio 1.128, variants clean
and stale, (n, lag) = (1,0), (2,1), (3,2)), seed 20270105 3 rows, seeds
20261013, 20270106, 20270107 none. With LOCATED_STEP on (round 5d, built
PROVISIONAL 6ffc3806, R-CL1114-1 (a); its young-seam consult) 0 rows on all
five. The cure is therefore the switch R-CL1114-1 rules: no further mechanism
is built here, and the twin below says what is served live while it is off."""
import importlib.util
import pathlib

import pytest

from adaptive_apex.series import split_adjust as sa

ROOT = pathlib.Path(__file__).resolve().parents[1]
SEED = 20261219


def _gate():
    spec = importlib.util.spec_from_file_location(
        "mc_f70_cl1437", ROOT / "scripts" / "mc_f70_data_acts.py")
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


def _young_raw_already_adjusted(monkeypatch, on):
    from adaptive_apex.data_vendors import market_data as md
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", False, raising=False)
    monkeypatch.setattr(sa, "LOCATED_STEP", on)
    rows = _gate().part_s7(SEED)["rows"]
    return [r for r in rows if r["state"] == "RAW" and r["verdict"] == sa.ALREADY_ADJUSTED]


def test_plant_with_the_located_step_no_young_raw_split_reads_already_adjusted(monkeypatch):
    assert _young_raw_already_adjusted(monkeypatch, True) == []


def test_twin_while_the_step_is_off_the_young_seam_still_decides(monkeypatch):
    """Off (the live default until R-CL1114-1 is ruled): the defect is served.
    When the switch is turned on this twin is retired with it, deliberately.
    2026-12-22 (session A7): the switch is ON (ledger addendum 1845). Kept, not retired, so no test
    is lost (S2): it now reads the step switched off explicitly, which the monkeypatch below does."""
    hit = _young_raw_already_adjusted(monkeypatch, False)
    assert hit and {(r["ratio"], r.get("by")) for r in hit} == {(1.128, "witness_seam")}
