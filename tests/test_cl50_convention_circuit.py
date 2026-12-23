"""F17 / CL-50 (R-CL50-1, RULED in ledger addendum 1075): the next spawn reads one
versioned convention record, a yearly check raises a proposal, and nothing is applied."""
import json
import pathlib

import pytest

from adaptive_apex.alerts import rules
from adaptive_apex.research import family_convention as fc
from adaptive_apex.research.trial_registry import Trial, TrialType, read, register, resolve

REPO = pathlib.Path(__file__).resolve().parents[1]
BOOK = {"k": "book"}
OTHER = {"k": "other"}
GRIDS = {"f": ([BOOK, OTHER], BOOK)}


def pooled(diffs, *, first=2021):
    a, b = fc.key_of(BOOK), fc.key_of(OTHER)
    return {a: {first + i: 0.0 for i in range(len(diffs))},
            b: {first + i: d for i, d in enumerate(diffs)}}


def test_version_one_is_the_book_for_every_family():
    import scripts.run_specifications as rs
    versions = fc.read_versions(REPO)
    # ~~assert versions == {}~~ *(dated note, 2026-12-23, F67 / R-CL1131-1, session A1:)* Hussain
    # RULED R-CL1131-1 (ledger addendum 1926), and its two hand-written version-2 entries are the
    # record's only versions; tests/test_cl1131_ruled_versions.py pins their contents. Every other
    # family is still version 1, the book.
    ruled = {"stoch_rsi", "breakout"}
    assert set(versions) == ruled, "a later version needs Hussain's ruling and this pin's dated note"
    assert all(e["ruling"] == "ADD-1926" for f in ruled for e in versions[f])
    for fam, (grid, cand) in rs.GRIDS.items():
        if fam in ruled:
            continue
        c = fc.convention(fam, rs.GRIDS, versions)
        assert (c.version, c.candidate, list(c.grid)) == (1, cand, list(grid))


def test_the_loop_reads_no_bare_book_candidate():
    hub = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "rs.GRIDS[family][1]" not in hub and "rs.GRIDS[fam][1]" not in hub


def test_a_family_with_no_convention_is_refused():
    with pytest.raises(fc.FamilyConventionMisuse):
        fc.convention("nothing", GRIDS, {})


@pytest.mark.parametrize("entry", [
    "{version: 2, candidate: {N: 2}, grid: [{N: 2}], effective: 2027-01-01}",
    "{version: 2, candidate: {N: 2}, grid: [{N: 2}], ruling: yes, effective: 2027-01-01}",
    "{version: 3, candidate: {N: 2}, grid: [{N: 2}], ruling: ADD-1, effective: 2027-01-01}",
    "{version: 2, candidate: {N: 2}, ruling: ADD-1, effective: 2027-01-01}",
])
def test_a_version_without_a_ruling_or_its_fields_is_refused(entry):
    with pytest.raises(fc.FamilyConventionMisuse):
        fc.load_versions(f"versions:\n  f:\n    - {entry}\n")


def test_a_ruled_version_is_what_the_next_spawn_carries():
    v = fc.load_versions("versions:\n  f:\n    - {version: 2, candidate: {k: other}, "
                         "grid: [{k: other}], ruling: ADD-9, effective: 2027-01-01}\n")
    c = fc.convention("f", GRIDS, v)
    assert (c.version, c.candidate, c.effective) == (2, OTHER, "2027-01-01")


def test_the_rule_marks_only_at_the_ruled_bar():
    high = fc.revalidate_scores(pooled([.1, .11, .09, .1, .1]), fc.key_of(BOOK), 2026)
    assert high["state"] == fc.MARKED and high["t"] >= fc.BAR_T and high["best"] == fc.key_of(OTHER)
    low = fc.revalidate_scores(pooled([.1, -.05, .1, -.05, .1]), fc.key_of(BOOK), 2026)
    assert low["state"] == fc.QUIET


def test_the_current_convention_being_best_is_quiet():
    r = fc.revalidate_scores(pooled([-.1, -.1, -.1, -.1, -.1]), fc.key_of(BOOK), 2026)
    assert (r["state"], r["best"]) == (fc.QUIET, fc.key_of(BOOK))


def test_the_window_is_five_complete_years_and_none_before_the_version():
    assert fc.window(2026, None) == [2021, 2022, 2023, 2024, 2025]
    assert fc.window(2026, "2023-06-01") == [2024, 2025]
    r = fc.revalidate_scores(pooled([.1] * 5), fc.key_of(BOOK), 2026, "2023-06-01")
    assert r["state"] == fc.SHORT


def test_the_due_rule():
    y = 2026
    a = {"family": "a", "year": y, "trigger": "yearly", "state": "QUIET"}
    assert fc.choose_due(["a", "b"], [], y) == ("a", "yearly")
    assert fc.choose_due(["a", "b"], [a], y) == ("b", "yearly")
    both = [a, dict(a, family="b")]
    assert fc.choose_due(["a", "b"], both, y) is None
    assert fc.choose_due(["a", "b"], both, y + 1) == ("a", "yearly")
    assert fc.choose_due(["a", "b"], [dict(a, state="RAISED"), both[1]], y) == ("a", "yearly")


def test_a_fade_goes_first_once_a_year_and_a_none_fade_triggers_nothing():
    y = 2026
    read = [{"family": f, "year": y, "trigger": "yearly", "state": "QUIET"} for f in "ab"]
    fade = {"b": {"whole_family_fade": True}}
    assert fc.choose_due(["a", "b"], read, y, fade) == ("b", "fade")
    assert fc.choose_due(["a", "b"], read + [{"family": "b", "year": y, "trigger": "fade", "state": "QUIET"}], y, fade) is None
    assert fc.choose_due(["a", "b"], read, y, {"b": {"whole_family_fade": None}}) is None


def _estate(tmp_path, n=10):
    pool = tmp_path / "data" / "trials" / "kc4_pool.jsonl"
    pool.parent.mkdir(parents=True)
    (tmp_path / "data" / "loop_state").mkdir(parents=True)
    for i in range(n):
        tid = f"S{i}"
        register(pool, Trial(trial_id=tid, date="2026-01-01", trial_type=TrialType.SWEEP_VARIANT,
                             family="f", instrument_bar_size=f"P{i}.US 1d",
                             basis="a planted sweep member for this test"))
        resolve(pool, tid, date="2026-01-01", result_summary="dev Sharpe 0.01 over 2000 bars")
    return pool, tmp_path / "data" / "loop_state" / fc.RECORD_NAME


def _kw(tmp_path, data, rule):
    pool, record = _estate(tmp_path)
    return dict(repo=tmp_path, grids=GRIDS, single={"f": rule}, warmup=60, pool_path=pool,
                record_path=record, load=lambda s: data.get(s), versions={})


def test_the_step_raises_a_proposal_and_applies_nothing(tmp_path):
    import scripts.mc_cl50_convention_circuit as g
    data = {f"P{i}.US": g._series(100 + i) for i in range(10)}

    # F199 / CL-851 (a, ruled): a rule is handed a stepping view and cannot read series[i+1]. The
    # fixture's edge, a deliberate peek that makes OTHER worth MARKING, therefore comes from a
    # date-keyed lookup of the test's own data, outside the view. The assertions are unchanged.
    nxt = {}
    for ser in data.values():
        for (d0, c0), (_d1, c1) in zip(ser, ser[1:]):
            nxt[(d0, c0)] = c1

    def rule(series, i, params, pos):
        if params["k"] == "book":
            return 1
        d, c = series[i]
        n = nxt.get((d, c))
        return 1 if n is None else (1 if n > c else 0)
    kw = _kw(tmp_path, data, rule)
    row = fc.step(run_on="2026-06-01", **kw)
    assert row["state"] == fc.MARKED and row["applied"] is False
    assert [t.trial_id for t in read(kw["pool_path"]) if t.trial_type is TrialType.PHASE_RE_RULING] == [row["proposal_id"]]
    assert fc.convention("f", GRIDS, fc.read_versions(tmp_path)).candidate == BOOK
    assert not (tmp_path / fc.CONFIG_REL).exists(), "nothing here writes the record"
    cands, _ = rules.convention_proposals(str(tmp_path))
    assert [c.tier for c in cands] == ["P1"] and row["proposal_id"] in cands[0].key
    assert "Nothing has changed" in " ".join(cands[0].lines)
    # read again a year on: the same proposal is not a second trial
    again = fc.step(run_on="2027-06-01", **kw)
    assert again["state"] == fc.MARKED
    assert sum(t.trial_type is TrialType.PHASE_RE_RULING for t in read(kw["pool_path"])) == 1


def test_a_decided_proposal_stops_paging(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "data" / "loop_state").mkdir(parents=True)
    pid = "CONVENTION-PROPOSAL-F-V1-AAAA"
    row = {"family": "f", "state": fc.MARKED, "proposal_id": pid, "t": 4.0, "best": "x", "years": [2025]}
    (tmp_path / "data" / "loop_state" / fc.RECORD_NAME).write_text(json.dumps(row) + "\n", encoding="utf-8")
    assert len(rules.convention_proposals(str(tmp_path))[0]) == 1
    (tmp_path / fc.CONFIG_REL).write_text(
        f"versions: {{}}\ndecided:\n  - {{proposal_id: {pid}, ruling: ADD-9, decision: declined}}\n", encoding="utf-8")
    assert rules.convention_proposals(str(tmp_path))[0] == []


def test_too_few_instruments_reads_short_and_writes_no_trial(tmp_path):
    kw = _kw(tmp_path, {}, lambda *a: 1)
    row = fc.step(run_on="2026-06-01", **kw)
    assert row["state"] == fc.SHORT and "below" in row["reason"]
    assert not any(t.trial_type is TrialType.PHASE_RE_RULING for t in read(kw["pool_path"]))


def test_a_rule_that_needs_more_than_closes_reads_unmeasured_and_never_raises(tmp_path):
    import scripts.mc_cl50_convention_circuit as g
    data = {f"P{i}.US": g._series(i) for i in range(10)}

    def rule(series, i, params, pos):
        raise KeyError("panel")
    row = fc.step(run_on="2026-06-01", **_kw(tmp_path, data, rule))
    assert row["state"] == fc.UNMEASURED and "panel" in row["reason"]


def test_a_broken_pool_is_a_raised_row_and_is_retried(tmp_path):
    pool, record = _estate(tmp_path)
    pool.write_text("not json\n", encoding="utf-8")
    kw = dict(repo=tmp_path, grids=GRIDS, single={"f": lambda *a: 1}, warmup=60, pool_path=pool,
              record_path=record, load=lambda s: None, versions={})
    assert fc.step(run_on="2026-06-01", **kw)["state"] == "RAISED"
    assert fc.choose_due(["f"], fc.read_record(record), 2026) == ("f", "yearly")


def test_the_step_chooses_one_family_only(tmp_path):
    pool, record = _estate(tmp_path)
    grids = {"f": GRIDS["f"], "g": GRIDS["f"]}
    kw = dict(repo=tmp_path, grids=grids, single={"f": lambda *a: 1, "g": lambda *a: 1}, warmup=60,
              pool_path=pool, record_path=record, load=lambda s: None, versions={})
    fc.step(run_on="2026-06-01", **kw)
    assert [r["family"] for r in fc.read_record(record)] == ["f"]


def test_member_year_sharpes_holds_from_the_bar_after_the_decision():
    series = [(f"2020-01-{i:02d}" if i < 32 else f"2020-02-{i - 31:02d}", 100.0 + i) for i in range(1, 300)]
    series = [(f"2020-{(i // 28) % 12 + 1:02d}-{i % 28 + 1:02d}", p) for i, (_, p) in enumerate(series)]
    long_only = fc.member_year_sharpes(series, lambda *a: 1, {}, 5, cost=0.0)
    flat = fc.member_year_sharpes(series, lambda *a: 0, {}, 5, cost=0.0)
    assert long_only[2020] > 0
    assert flat[2020] == 0.0


def test_the_measurement_is_committed_beside_the_gate():
    d = REPO / "research" / "f17_measurements"
    for name in ("m2b_persistence.py", "m2c_persistence.py", "m9b_rolling.py", "pooled_member_years.json"):
        assert (d / name).exists(), name
