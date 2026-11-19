"""CL-766 (F06): the D1 gate measures its READER's own size, apart from the label's count.

The fault as logged said the D1 reader's pooled one-sided t-test runs above nominal with an exact look
count. Measured on this tree (research/R-CL766-reader-size.md): in both worlds it was read in, the reader
is exactly sized (946,855 slices; 0.049998 at the 5% level), and the 0.070 / 0.077 readings were the
Monte Carlo error of a 300-world cell. What the gate lacked was a way to TELL: an FWER above its bar read
the same whether the reader was oversized or the label undercounted. The size leg reads the reader's
per-slice p-values against an exact binomial bound at fixed levels, on the gate's own trials.

PLANT (RED on HEAD, where the gate has no size leg): the naive pooled member-day reader in a world whose
members share a date factor (rho 0.5) - an oversized reader the leg must catch.
TWIN (same world, same draws): the per-date reader - the leg must stay quiet.
"""
from __future__ import annotations

import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_f06_trial_slots as f06  # noqa: E402


def test_cl766_plant_naive_pooled_reader_with_a_shared_date_factor_is_caught():
    out = f06.reader_size_plant(7)
    assert out["world_has_dependence"], "the plant world must carry a shared date factor"
    assert out["naive"]["ok"] is False, out["naive"]


def test_cl766_twin_per_date_reader_on_the_same_world_is_quiet():
    out = f06.reader_size_plant(7)
    assert out["per_date"]["ok"] is True, out["per_date"]
    assert out["per_date"]["n"] == out["naive"]["n"] > 0


def test_cl766_d1_carries_the_size_of_its_real_reader(monkeypatch):
    monkeypatch.setattr(f06, "D1_WORLDS", 8)
    r = f06.d1_label_semantics(7, f06.D1_SHARES, f06.D1_MEAN_RUN)
    rs = r["reader_size"]
    assert rs["n"] > 1000 and rs["ok"] is True, rs
    assert set(rs["levels"]) == {str(a) for a in f06.READER_LEVELS}


def test_cl766_an_empty_reading_is_not_a_pass():
    out = f06.reader_size([])
    assert out["ok"] is False and out["n"] == 0


def test_cl766_an_exact_reader_passes_and_a_shifted_one_fails():
    rng = random.Random(766)
    exact = [rng.random() for _ in range(40000)]
    assert f06.reader_size(exact)["ok"] is True
    shifted = [p * 0.8 for p in exact]          # rejects 25% too often at every level
    assert f06.reader_size(shifted)["ok"] is False


def test_cl766_verdict_names_the_size_leg_and_its_plant():
    names = [n for n, _ in f06.verdict(_synthetic_res())[1]]
    assert any(n.startswith("D1 reader size seed 7") for n in names)
    assert any(n.startswith("P7 plant") for n in names)
    assert any(n.startswith("D1 reader twin per-date") for n in names)


def _synthetic_res():
    ok_size = {"ok": True, "n": 1, "levels": {}}
    d1 = {"fwer": {"AS-OF": 0.2, "DOMINANT": 0.7, "COMPOSITION": 0.05}, "mc_se_at_nominal": 0.0126,
          "reader_size": ok_size}
    c = {"exact": 1, "worlds": 1, "deterministic": 1, "partitioned_by_onc": 1, "P2_family_writer_caught": 1}
    e = {"ledgers": 0, "unintended_diffs": [], "labelled": 1, "label_targets": 1, "resolved_judge_trials": 1,
         "unclustered": 0, "scopes_consistent": True, "judged_rows": 0, "judged_consistent": True,
         "judged_unkeyed": [], "hold_registrations_excluded": [], "hold_rows_excluded": []}
    return {"d1": {"7": d1}, "c": {"7": c}, "real": {},
            "plants": {"P3_cluster_at_registration_refused": True, "P4_requested_method": "ONC",
                       "P4_method_ran": "NOMINAL", "P4_caught": True, "P5_hindsight_refused": True,
                       "J_missing_label_refused": True, "J_round_trip": True},
            "e": e, "e_plant": {"unclustered": 1, "scopes_consistent": False},
            "reader_plant": {"world_has_dependence": True, "naive": {"ok": False, "n": 1, "levels": {}},
                             "per_date": {"ok": True, "n": 1, "levels": {}}}}
