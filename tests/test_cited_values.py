"""I51 HC-ARCH-DRIFT (2026-10-05): a constant that claims its value from a
cited owner, checked against that owner's text. Two-way: each condition
that must raise has a twin that must not."""
from adaptive_apex.health import cited_values as C

REG = {"R-CL-16": "The drawdown limit is CALCULATED, never chosen.",
       "R-KILL-4": "KC4 at alpha 0.05 with 10,000 resamples.",
       "R-KILL-2": "KC4's level is to be ruled.",
       "R-EST-9": "statsmodels becomes a test-side oracle, not production."}
MASTER = {"rules": {"H19": {"basis": "weighted sums are gameable (ambiguity 0.20)"},
                    "H2_power_target": {"value": "power 0.80 at MinTRL lengths"},
                    "H33": {"value": "recurrence escalation"},
                    "H31": {"value": "estate-wide false-alarm budget per week (initial 3)"}}}


def _owners(tmp_path, ledger=""):
    arch = tmp_path / "01-architecture"
    arch.mkdir(exist_ok=True)
    (arch / "S46-probability.md").write_text("# 46\n\n## 46.5\n\nA base of 500 runs against a 90% threshold.\n",
                                             encoding="utf-8")
    return C.Owners(REG, MASTER, str(tmp_path), ledger)


def _pairs(tmp_path, src, ledger=""):
    return C.pairs_in("m.py", src, _owners(tmp_path, ledger))


def test_a_claimed_value_the_owner_does_not_state_is_unbacked(tmp_path):
    src = "#: H19's threshold, reused: a goal whose ambiguity exceeds 0.10 is refused.\nAMBIGUITY_FLOOR = 0.10\n"
    (p,) = _pairs(tmp_path, src)
    assert (p.state, p.owner) == ("UNBACKED", "H19")


def test_the_same_claim_with_the_value_the_owner_states_agrees(tmp_path):
    src = "#: H2's power target, named not re-derived: 0.80.\nH2_POWER = 0.80\n"
    (p,) = _pairs(tmp_path, src)
    assert p.state == "AGREE"


def test_a_citation_for_context_with_no_claim_is_silent(tmp_path):
    src = "#: The window H33's escalation reads; see learning_health.\nWINDOW = 14\n"
    (p,) = _pairs(tmp_path, src)
    assert p.state == "SILENT"


def test_a_declared_basis_is_not_a_claim_on_the_owner(tmp_path):
    src = "#: 1236 bars, measured on the series; above R-CL-16's floor of nothing chosen.\nDEPTH = 1236\n"
    (p,) = _pairs(tmp_path, src)
    assert p.state == "SILENT"


def test_a_superseded_owner_cited_beside_the_agreeing_one_is_not_a_finding(tmp_path):
    src = "#: KC4's ruled level. R-KILL-4, which answers R-KILL-2: 0.05.\nKC4_LEVEL = 0.05\n"
    states = {p.owner: p.state for p in _pairs(tmp_path, src)}
    assert states == {"R-KILL-4": "AGREE", "R-KILL-2": "AGREE"}


def test_a_claim_about_another_figure_far_away_is_not_this_constants(tmp_path):
    src = ("#: The power line read against H2's 0.80; " + "and so on " * 15
           + "which 3,300 bars do not reach.\nDEV_BARS = 3300\n")
    (p,) = _pairs(tmp_path, src)
    assert p.state == "SILENT"


def test_conversions_weeks_to_days_and_week_to_year_agree(tmp_path):
    m = {"rules": {"H33": {"value": "3 in a 4-week window"}, "H31": MASTER["rules"]["H31"]}}
    o = C.Owners(REG, m, str(tmp_path))
    a = C.pairs_in("m.py", "#: H33's window, ruled.\nWINDOW_DAYS = 28\n", o)
    b = C.pairs_in("m.py", "#: H31's budget, ruled.\nALARM_BUDGET_PER_YEAR = 156\n", o)
    assert a[0].state == "AGREE" and b[0].state == "AGREE"


def test_a_dated_quote_found_in_the_ledger_backs_the_value(tmp_path):
    src = ('#: Ruled by Hussain, 2026-08-07: "go with (b), 100 bound per probe" in place of §46.5.\n'
           "PROBE_LIMIT = 100.0\n")
    assert _pairs(tmp_path, src, ledger='he said "go with (b), 100 bound per probe" today')[0].state == "AGREE"
    assert _pairs(tmp_path, src, ledger="nothing quoted here")[0].state == "UNBACKED"


def test_a_section_of_another_document_is_never_read_as_arch06(tmp_path):
    src = "#: AMOS §46.5 states 2 — superseded, ruled 3.\nPERSIST = 3\n"
    (p,) = _pairs(tmp_path, src)
    assert p.state == "UNRESOLVED"


def test_a_titled_id_that_names_another_ruling_is_misnamed_and_a_matching_title_is_not():
    reg = {k: v.lower() for k, v in REG.items()}
    bad = C.misnamed_in("m.py", "#: **R-EST-9 — THE CALIBRATION HAIRCUT. Ruled 2026-08-25.**\n", reg)
    good = C.misnamed_in("m.py", "#: R-EST-9 — statsmodels as the test-side oracle\n", reg)
    clause = C.misnamed_in("m.py", "#: calibration under R-EST-9, ZERO new haircuts here\n", reg)
    assert [m.ruling for m in bad] == ["R-EST-9"] and good == [] and clause == []


def test_the_receipt_names_both_kinds_and_shadow_withholds_it(tmp_path):
    pairs = _pairs(tmp_path, "#: H19's threshold, reused: 0.10.\nAMBIGUITY_FLOOR = 0.10\n")
    mis = [C.Misnamed("m.py", 3, "R-EST-9", "THE CALIBRATION HAIRCUT")]
    r = C.receipt_from("2026-10-05", pairs, misnamed=mis)
    assert r.outcome == "AMBER" and "AMBIGUITY_FLOOR" in r.detail and "R-EST-9" in r.detail
    s = C.receipt_from("2026-10-05", pairs, shadow=True, misnamed=mis)
    assert s.outcome == "SKIPPED" and s.detail.startswith("SHADOW")
    assert C.receipt_from("2026-10-05", []).outcome == "GREEN"


# ---------------------------------------------------- CONFIG VALUES (L26 c) --
# Added 2026-10-14 (F25's fold). The lens read `.py` constants only, so the two
# money-path numbers in config/system.yaml had no pair at all.

COND_REG = dict(REG, **{"R-TRG-1": "the haircut moves from 0.5 to 0.75 only when the trigger holds; until "
                                   "then it stays at 0.5.",
                        "R-ALT-1": "a haircut is applied to the backtest edge."})


def _yaml(tmp_path, src, conditional=("R-TRG-1",)):
    o = C.Owners(COND_REG, MASTER, str(tmp_path), "", conditional=conditional)
    return C.yaml_pairs_in("config/x.yaml", src, o)


def test_a_yaml_value_is_classified_by_the_same_rule_as_a_constant(tmp_path):
    src = "gates:\n  # H2's power target, named not re-derived: 0.80.\n  h2_power: 0.80\n"
    (y,) = _yaml(tmp_path, src)
    (p,) = _pairs(tmp_path, "#: H2's power target, named not re-derived: 0.80.\nH2_POWER = 0.80\n")
    assert (y.state, y.name, y.line) == ("AGREE", "h2_power", 3) and p.state == y.state
    claim = "H19's threshold, reused: a goal whose ambiguity exceeds 0.10 is refused."
    bad = _yaml(tmp_path, f"# {claim}\nfloor: 0.10\n")
    (twin,) = _pairs(tmp_path, f"#: {claim}\nAMBIGUITY_FLOOR = 0.10\n")
    assert [b.state for b in bad] == ["UNBACKED"] == [twin.state]


def test_a_conditional_owner_never_agrees_and_backs_no_sibling(tmp_path):
    src = "econ:\n  # 0.5, R-ALT-1 - and R-TRG-1 gates 0.75.\n  haircut: 0.5\n"
    pairs = {p.owner: p.state for p in _yaml(tmp_path, src)}
    assert pairs == {"R-ALT-1": "SILENT", "R-TRG-1": "CONDITIONAL"}
    # the twin: the same text with the owner NOT conditional agrees, and backs its sibling
    twin = {p.owner: p.state for p in _yaml(tmp_path, src, conditional=())}
    assert twin == {"R-ALT-1": "AGREE", "R-TRG-1": "AGREE"}


def test_shapes_the_yaml_reader_does_not_read_yield_no_pair(tmp_path):
    for src in ("# H2's 0.80\nx: {h2_power: 0.80}\n", "# H2's 0.80\n- 0.80\n",
                "# H2's 0.80\nh2_power: '0.80'\n", "# H2's 0.80\n# h2_power: 0.80\n"):
        assert _yaml(tmp_path, src) == [], src
    assert _yaml(tmp_path, "h2_power: 0.80\n") == []          # no citation, no pair


def test_the_live_config_now_pairs_both_economics_rulings_and_the_haircut_is_conditional():
    """L26 (c)'s done-test on the real tree: both ids have a pair (there were
    none), and the haircut's conditional owner is never read as AGREE - its
    trigger measured TRUE on 2026-10-07 (ledger addendum 629), so an AGREE
    would certify the value that ruling now says should have moved."""
    pairs = [p for p in C.scan(".", roots=()) if p.path == "config/system.yaml"]
    owners = {p.owner for p in pairs}
    assert {"R-ECON-1", "R-ECON-2"} <= owners, owners
    hc = {p.owner: p.state for p in pairs if p.name == "edge_realization_haircut"}
    assert hc.get("R-ECON-2") == "CONDITIONAL", hc
    assert "AGREE" not in hc.values(), hc
