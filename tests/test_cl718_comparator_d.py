"""F183 / CL-718: the shadow challenge decides on comparator d, and records
what (a) would have chosen beside it, deciding nothing.

The ruling: ledger note 13089836 (2026-11-17, Hussain, "yes"). *"the shadow
challenge's comparator is d (the class-shrunk posterior pass rate), adopted
NOW, and beside every challenge the choice the pre-registered raw-yield
comparator (a) would have made is RECORDED, deciding nothing."* The design and
its break-test are research/R-CL718-comparator-d-build.md section 8.

Plants (RED on the unfixed tree) and their GREEN twins:
  * d refuses a crypto shadow that (a) promotes on raw hit yield; twin: d
    promotes an equity shadow whose judged passes beat the weakest's;
  * cold_start.seeded carries the pass fields; twin: the seed still adds its
    pseudo-evidence to looks, finds and spend only;
  * an old presence store (no n_passes) reads as UNMEASURED, never zero;
    twin: the recut counts "judged: PASSED" outcomes;
  * an (a)-only win writes no SHADOW_PROMOTION, so the next tick applies
    nothing; twin: a d win is applied at the next tick (F170 unchanged);
  * the shipped arithmetic equals the simulation's `_beats("d")`, which is
    where the ruled constants were chosen.
"""

from __future__ import annotations

import importlib.util
import json
import random
import sys
from pathlib import Path

from adaptive_apex.prospecting import focus_allocator as FA
from adaptive_apex.prospecting.attention_index import PatchEvidence
from adaptive_apex.prospecting.budget_governor import BudgetGovernor, Envelope
from adaptive_apex.prospecting.cold_start import seeded
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEntry,
    FabricEvent,
    FabricLedger,
)
from adaptive_apex.prospecting.presence import (
    PresenceRecord,
    load_records,
    patch_pass_counts,
    save_records,
)
from adaptive_apex.prospecting.presence_seeding import recut_from_bg_progress

REPO = Path(__file__).resolve().parents[1]
ZERO = {k: 0.0 for k in BUDGET_TYPES}


def _gov():
    return BudgetGovernor(Envelope.load(
        REPO / "data" / "prospecting" / "envelope_phase1.json"))


def _ev(pid, finds, passes, attempts, crowding=None):
    return PatchEvidence(patch_id=pid, looks=40, finds=finds, spend=10.0,
                         trials_in_cluster=0, crowding=crowding,
                         passes=passes, pass_attempts=attempts)


def _allocate(ledger, evidence, tick="t1", top_k=2):
    return FA.allocate_attention(
        evidence=evidence, governor=_gov(), spend_so_far=dict(ZERO),
        ledger=ledger, on="2026-11-17", tick_id=tick, top_k=top_k,
        rotation_seed=0)


def _rows(ledger, event):
    return [e for e in FabricLedger.read_all(ledger.path) if e.event is event]


def _crypto_shadow_world():
    """Two equity patches hold the focus; the crypto shadow fires its screen
    readily (finds 20 of 10 spend) and has never converted (0 of 900)."""
    return [
        _ev("equity/US/tech", 8.0, 4, 600),
        _ev("equity/US/health", 2.0, 3, 600),
        _ev("crypto/global/spot-route", 20.0, 0, 900, crowding=0.9),
    ]


def _equity_shadow_world():
    """The equity shadow converts (9 passes in 500) where the weakest focused
    crypto patch has none in 900: d promotes it."""
    return [
        _ev("equity/US/tech", 8.0, 4, 600),
        _ev("crypto/global/spot-route", 6.0, 0, 900),
        _ev("equity/EU/semis", 1.0, 9, 500, crowding=0.9),
    ]


# --- plant 1: d decides, (a) is recorded ----------------------------------

def test_plant_d_refuses_the_crypto_shadow_that_raw_yield_promotes(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    res = _allocate(ledger, _crypto_shadow_world())
    assert res.shadow == ("crypto/global/spot-route",)
    assert res.promoted is None
    assert _rows(ledger, FabricEvent.SHADOW_PROMOTION) == []
    (ch,) = _rows(ledger, FabricEvent.SHADOW_CHALLENGE)
    assert "comparator d" in ch.findings
    assert "does not beat" in ch.findings.split("comparator d", 1)[1].split(";")[0]
    # (a)'s choice is on the record, deciding nothing.
    assert "(a) raw yield, recorded, decides nothing: BEATS" in ch.findings


def test_twin_d_promotes_the_converting_equity_shadow(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    res = _allocate(ledger, _equity_shadow_world())
    assert res.shadow == ("equity/EU/semis",)
    assert res.promoted == "equity/EU/semis"
    assert res.displaced == "crypto/global/spot-route"
    (pr,) = _rows(ledger, FabricEvent.SHADOW_PROMOTION)
    assert "comparator d" in pr.findings
    (ch,) = _rows(ledger, FabricEvent.SHADOW_CHALLENGE)
    assert "comparator d: P(shadow > weakest)" in ch.findings
    assert "(a) raw yield, recorded, decides nothing: does not beat" in ch.findings


def test_the_challenge_row_carries_both_sides_counts_and_keeps_the_yield_substring(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    _allocate(ledger, _equity_shadow_world())
    (ch,) = _rows(ledger, FabricEvent.SHADOW_CHALLENGE)
    # research/measure_f183_comparators.py parses this substring.
    assert ch.findings.startswith("shadow yield 0.1000 vs weakest focused 0.6000")
    assert "shadow finds 1, 9 passes in 500 attempts" in ch.findings
    assert "weakest finds 6, 0 passes in 900 attempts" in ch.findings


# --- plant 2: the seed carries the pass fields ----------------------------

def test_plant_seeded_evidence_keeps_its_pass_counts():
    (ev,) = seeded([_ev("equity/US/tech", 3.0, 3, 100)])
    assert (ev.passes, ev.pass_attempts) == (3, 100)


def test_twin_the_seed_still_adds_only_to_looks_finds_and_spend():
    raw = _ev("equity/US/tech", 3.0, 3, 100)
    (ev,) = seeded([raw])
    assert ev.looks > raw.looks and ev.finds > raw.finds and ev.spend > raw.spend
    assert ev.trials_in_cluster == raw.trials_in_cluster


# --- plant 3: old stores are UNMEASURED; the recut counts passes ----------

def _record(**over):
    base = dict(family="momentum", instrument="AAPL", present=True, n_hits=2,
                n_attempts=5, first_attempt_on="2026-11-17",
                last_attempt_on="2026-11-17", data_snapshot_hash="sha256:x",
                tier="recut", statistic_basis="recut per the pre-registration")
    base.update(over)
    return PresenceRecord(**base)


def test_plant_an_old_store_row_without_n_passes_reads_as_unmeasured(tmp_path):
    p = tmp_path / "presence_records.json"
    save_records([_record()], p)
    payload = json.loads(p.read_text(encoding="utf-8"))
    for row in payload["records"]:
        row.pop("n_passes", None)       # a store written before CL-718
    p.write_text(json.dumps(payload), encoding="utf-8")
    (rec,) = load_records(p)
    assert rec.n_passes is None
    counts = patch_pass_counts(payload["records"], lambda inst: "equity/US/tech")
    assert counts == {"equity/US/tech": (None, 5)}


def test_twin_a_new_store_round_trips_n_passes_and_folds_per_patch(tmp_path):
    p = tmp_path / "presence_records.json"
    save_records([_record(n_passes=1),
                  _record(family="value", n_hits=1, n_attempts=4, n_passes=0)], p)
    recs = load_records(p)
    assert [r.n_passes for r in recs] == [1, 0]
    rows = json.loads(p.read_text(encoding="utf-8"))["records"]
    assert patch_pass_counts(rows, lambda inst: "equity/US/tech") == {
        "equity/US/tech": (1, 9)}


def test_one_unmeasured_record_makes_its_whole_patch_unmeasured():
    rows = [dict(tier="recut", instrument="A", n_attempts=3, n_passes=1),
            dict(tier="recut", instrument="B", n_attempts=4)]
    assert patch_pass_counts(rows, lambda inst: "p") == {"p": (None, 7)}


def test_a_pass_count_above_the_hits_is_refused():
    try:
        _record(n_hits=1, n_passes=2)
    except Exception as exc:  # noqa: BLE001 - PresenceMisuse
        assert "pass" in str(exc)
    else:
        raise AssertionError("n_passes > n_hits must be refused")


def test_the_recut_counts_judged_passed_outcomes(tmp_path):
    bg = tmp_path / "bg_progress.jsonl"
    rows = [
        {"cell": "AAPL|momentum|x", "outcome": "judged: PASSED all gates"},
        {"cell": "AAPL|momentum|x", "outcome": "judged: FAILED g3"},
        {"cell": "AAPL|momentum|x", "outcome": "screen: absent"},
        {"cell": "AAPL|momentum|x", "outcome": "pilot: queued"},
        {"cell": "AAPL|momentum|x", "outcome": "no data"},
    ]
    bg.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (rec,) = recut_from_bg_progress(bg, recut_on="2026-11-17")
    assert (rec.n_attempts, rec.n_hits, rec.n_passes) == (4, 3, 1)


# --- plant 4: an (a)-only win promotes nothing, next tick applies nothing --

def test_plant_an_a_only_win_is_never_applied_at_the_next_tick(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    _allocate(ledger, _crypto_shadow_world(), tick="t1")
    assert FA.pending_promotion(ledger.path) is None
    t2 = _allocate(ledger, _crypto_shadow_world(), tick="t2")
    assert t2.applied is None
    assert "crypto/global/spot-route" not in t2.focus


def test_twin_a_d_win_is_applied_at_the_next_tick(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    _allocate(ledger, _equity_shadow_world(), tick="t1")
    pending = FA.pending_promotion(ledger.path)
    assert pending is not None and pending.promoted == "equity/EU/semis"
    t2 = _allocate(ledger, _equity_shadow_world(), tick="t2")
    assert t2.applied == "equity/EU/semis" and "equity/EU/semis" in t2.focus


def test_an_unmeasured_side_promotes_nothing_and_says_so(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    world = _equity_shadow_world()
    world[2] = PatchEvidence(patch_id="equity/EU/semis", looks=40, finds=1.0,
                             spend=10.0, trials_in_cluster=0, crowding=0.9)
    res = _allocate(ledger, world)
    assert res.promoted is None
    (ch,) = _rows(ledger, FabricEvent.SHADOW_CHALLENGE)
    assert "comparator d: UNMEASURED" in ch.findings
    assert "no pass count" in ch.findings


# --- plant 5: the shipped arithmetic is the simulation's ------------------

def _sim():
    path = REPO / "scripts" / "mc_f183_shadow_comparator.py"
    spec = importlib.util.spec_from_file_location("_mc_f183_for_cl718", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class _St:
    def __init__(self, n, passes):
        self.n, self.passes = n, passes


def test_the_constants_are_the_simulations_ruled_ones():
    sim = _sim()
    assert FA.D_PRIOR_ATTEMPTS == sim.N0
    assert FA.D_PROB == sim.PROB


def test_the_shipped_verdict_equals_the_simulations_beats_d():
    sim = _sim()
    rng = random.Random(718)
    for _ in range(400):
        ns, nk = rng.randint(1, 3000), rng.randint(0, 3000)
        ps, pk = rng.randint(0, min(ns, 15)), rng.randint(0, min(nk, 15))
        rs = rng.choice([0.0, 0.0004, 0.0029, 0.0049, rng.random() * 0.01])
        rk = rng.choice([0.0, 0.0004, 0.0029, 0.0049, rng.random() * 0.01])
        w = {"cls": {"s": "cs", "k": "ck"}}
        st = _St({"s": ns, "k": nk}, {"s": ps, "k": pk})
        cr = {"cs": {"pass": rs}, "ck": {"pass": rk}}
        want = sim._beats("d", w, st, cr, 0.0, "s", "k")
        p = FA.d_probability(ps, ns, rs, pk, nk, rk)
        assert (p >= FA.D_PROB) == want, (ns, nk, ps, pk, rs, rk, p)


def test_the_class_rate_pools_measured_evidence_by_the_first_segment():
    ev = [_ev("equity/US/tech", 1.0, 2, 100), _ev("equity/EU/semis", 1.0, 1, 200),
          _ev("crypto/global/a", 1.0, 0, 50),
          PatchEvidence(patch_id="crypto/global/b", looks=1, finds=1.0,
                        spend=1.0, trials_in_cluster=0)]
    assert FA.class_pass_rates(ev) == {"equity": 3 / 300, "crypto": 0.0}


# --- the health readers name the comparator era ---------------------------

def _era_ledger(tmp_path):
    ledger = FabricLedger(tmp_path / "data" / "prospecting" / "fabric_ledger.jsonl")
    def ch(i, d):
        ledger.append(FabricEntry(
            entry_id=f"a{i}-shadow-x", event=FabricEvent.SHADOW_CHALLENGE,
            recorded_on="2026-11-17", occurred_at="2026-11-17", patch_id="x",
            findings=("shadow yield 1.0000 vs weakest focused 0.5000"
                      + ("; comparator d: P(shadow > weakest) 0.100 vs bar "
                         "0.80: does not beat" if d else ": BEATS"))))
    def pr(i):
        ledger.append(FabricEntry(
            entry_id=f"a{i}-promote-x", event=FabricEvent.SHADOW_PROMOTION,
            recorded_on="2026-11-17", occurred_at="2026-11-17", patch_id="x",
            displaced_patch_id="y", findings="promoted"))
    for i in range(4):          # (a) era: 4 challenges, 3 promotions
        ch(i, False)
        if i:
            pr(i)
    for i in range(4, 8):       # d era: 4 challenges, 0 promotions
        ch(i, True)
    return ledger


def test_h32_reports_the_d_era_share_with_the_a_era_beside_it(tmp_path):
    from adaptive_apex.health.learning_health import analyze_fabric_learning
    _era_ledger(tmp_path)
    receipts, stats = analyze_fabric_learning("2026-11-17", root=str(tmp_path))
    (imp,) = [r for r in receipts if r.question_id == "H32.fabric.improving"]
    # Changed 2026-12-24 (F283 / CL-1656, session A2): a win over the residual shadow reads SKIPPED,
    # UNMEASURED with its reason, never GREEN; the d-era and (a)-era shares this test pins are unchanged.
    assert imp.outcome == "SKIPPED" and "no-learning control" in imp.detail
    assert "comparator d" in imp.detail and "100%" in imp.detail
    assert "(a) era" in imp.detail and "25%" in imp.detail
    assert stats["incumbent_win_share"] == 1.0


def test_failure_learning_shadow_line_names_the_d_era(tmp_path):
    from adaptive_apex.reporting.failure_learning import shadow_line
    ledger = _era_ledger(tmp_path)
    rows = [json.loads(x) for x in Path(ledger.path).read_text(
        encoding="utf-8").splitlines() if x.strip()]
    line = shadow_line(rows)
    blob = json.dumps(line)
    assert "comparator d" in blob and "(a) era" in blob
