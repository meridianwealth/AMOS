"""F149 / CL-616 — the agent role registry, its adapters and its separate-session runner.

Each defect the build closes has a RED plant (the fault, built in) and a GREEN twin (the same path,
healthy). No test starts a real model: every runner is injected, and the one test that reaches the real
door asserts it REFUSES under pytest (CL-593)."""
from __future__ import annotations

import dataclasses
import os

import pytest

from adaptive_apex.governance import agent_roles as AR
from adaptive_apex.governance import blind_read_runner as BR
from adaptive_apex.governance import role_adapters as RA

EXACT = "claude-haiku-5-5"


def _qual(role="blind_reader", model=EXACT, on="2026-11-10", passed=(True, True), replay=None):
    replay = replay or AR.ROLES[role].replay
    return AR.Qualification(agent_role=role, model_id=model, on=on, replay_id=replay,
                            cases=tuple(f"c{i}" for i in range(len(passed))), passed=tuple(passed),
                            cost_usd=0.05, evidence="artifacts/test.json")


# --- the registry's definitions -----------------------------------------------------------------

def test_every_registered_role_is_sound_and_read_only():
    # Every role is sound. Every role is read-only EXCEPT a coordinate one: Hussain ruled the coordinator a
    # role that writes records through routes (CL-616, 0828be04), and its writes are held by
    # `test_the_coordinator_*` below. No other tier may write. A read-only role may hold `web` only where a
    # ruling grants it and is cited in `web_ruling` (role 4, the research leg, 7ed71b49), and a narrowed `shell`
    # only where `shell_ruling` cites one and `shell_commands` lists it (role 3, live-review, e7e94174).
    for r in AR.ROLES.values():
        assert AR.validate(r) == [], r.agent_role
        if r.tier != "coordinate":
            ruled = ({"web"} if r.web_ruling.strip() else set()) | ({"shell"} if r.shell_ruling.strip() else set())
            assert r.writes == () and not (set(r.tools) & set(AR.WRITE_TOOLS)) - ruled, r.agent_role
        # authority and tier are Hussain's (CL-616); roles 2 (a8038cde), 3 (e7e94174, 61821c88) and 7 (63ecf464,
        # a7cd2855, e25c4f58, 1a74ed6a) are ruled whole
        assert r.status == ("RULED" if r.agent_role in ("coordinator", "live_review", "release_operator")
                            else "PROVISIONAL"), r.agent_role
        assert set(r.halt) == set(AR.HALT_CLASSES)


# --- the coordinate tier (CL-616 role 2, RULED 0828be04; section 10.4 (a) to (e)) -------------------------

def _coord(**kw):
    return dataclasses.replace(AR.ROLES["coordinator"], **kw)


def test_the_coordinate_tier_sits_between_review_and_build():
    assert AR.TIERS == ("none", "check", "review", "coordinate", "build")


def test_the_coordinator_is_role_2_with_tier_coordinate_and_validates():
    c = AR.ROLES["coordinator"]
    assert c.tier == "coordinate" and c.runner == "separate_session"
    assert AR.validate(c) == []
    assert len(c.writes) == len(c.routes) == 7
    assert "spawn_agent" not in c.tools and "notebook" not in c.tools and "web" not in c.tools
    assert AR.REPLAYS[c.replay].bar is None          # RP-COORD-1 is proposed: it qualifies no one yet


def test_the_coordinators_replay_qualifies_no_model_until_its_bar_is_ruled():
    q = _qual("coordinator", model="claude-opus-5-5", passed=(True,) * 12)
    with pytest.raises(AR.RoleRefused):
        AR.assign("coordinator", "claude-opus-5-5", quals=(q,))


@pytest.mark.parametrize("plant, needle", [
    (dict(writes=(), routes=(), tools=AR.READ_TOOLS, write_paths=()), "(a)"),                      # writes nothing
    (dict(routes=("tools/safe_commit.py",)), "(a)"),                                               # a write with no route
    (dict(tools=AR.READ_TOOLS + ("write", "edit", "shell", "spawn_agent")), "(b)"),                # spawns builders
    (dict(tools=AR.READ_TOOLS + ("write", "edit", "shell", "notebook")), "(b)"),
    (dict(write_paths=()), "(b)"),                                                                 # write with no paths
    (dict(write_paths=("MILESTONE_LEDGER.md", "adaptive_apex/governance/agent_roles.py")), "(b)"),  # reaches code
    (dict(write_paths=("MILESTONE_LEDGER.md", "./.claude/settings.json")), "(b)"),                  # reaches settings
    (dict(write_paths=("MILESTONE_LEDGER.md", "research/hand.py")), "(b)"),                         # a code suffix
    (dict(halt=AR.HALT_CLASSES[:-1]), "(c)"),                                                      # one HALT class short
    (dict(runner="in_session"), "(d)"),
    (dict(replay="RP-BLIND-3"), "replay"),                                                         # not its own replay
])
def test_plant_a_coordinate_role_breaking_one_clause_is_invalid(plant, needle):
    bad = AR.validate(_coord(**plant))
    assert any(needle in b for b in bad), bad


def test_plant_a_coordinate_replay_with_no_speed_measure_is_invalid(monkeypatch):
    rp = AR.REPLAYS["RP-COORD-1"]
    monkeypatch.setitem(AR.REPLAYS, "RP-COORD-1", dataclasses.replace(rp, speed=()))
    assert any("(e)" in b for b in AR.validate(AR.ROLES["coordinator"]))


def test_twin_the_clauses_bind_only_the_coordinate_tier():
    # the same writing shape at tier review is refused by the existing read-only rule, never by (a) to (e)
    as_review = _coord(tier="review")
    assert not any(b.startswith("(") for b in AR.validate(as_review))
    for r in AR.ROLES.values():
        if r.tier != "coordinate":
            assert not any(b.startswith("(") for b in AR.validate(r)), r.agent_role


@pytest.mark.parametrize("key", AR.ROLE_SET)
def test_each_of_the_seven_roles_is_defined_or_named_never_lost(key):
    defined, named = key in AR.ROLES, key in AR.NAMED_UNDEFINED
    assert defined != named, key
    if defined:
        assert AR.validate(AR.ROLES[key]) == []
    else:
        with pytest.raises(AR.RoleRefused, match="Hussain's ruling"):
            AR.role(key)


def test_the_role_set_is_seven_and_the_folded_names_are_gone():
    assert len(AR.ROLE_SET) == 7
    for folded in ("assistant", "measurement_leg", "codex_builder"):
        assert folded not in AR.NAMED_UNDEFINED and folded not in AR.ROLES


def test_plant_a_read_only_role_holding_a_write_tool_is_invalid():
    bad = dataclasses.replace(AR.ROLES["blind_reader"], tools=AR.READ_TOOLS + ("shell",))
    assert any("write tool" in b for b in AR.validate(bad))


def test_plant_a_writing_role_without_a_route_is_invalid():
    bad = dataclasses.replace(AR.ROLES["blind_reader"], writes=("fault row",), tools=AR.READ_TOOLS + ("write",))
    assert any("names no estate route" in b for b in AR.validate(bad))


def test_the_tiers_follow_the_task_type_measured_in_section_11():
    assert AR.ROLES["figure_checker"].tier == "check"
    assert AR.ROLES["reviewer_at_submit"].tier == "review"
    assert AR.ROLES["blind_reader"].tier == "review"
    assert AR.ROLES["blind_reader"].runner == "separate_session"     # FIX_DRILL step 16


def test_a_role_in_use_but_not_defined_is_refused_by_name():
    with pytest.raises(AR.RoleRefused, match="Hussain's ruling"):
        AR.role("builder")
    with pytest.raises(AR.RoleRefused, match="no agent role"):
        AR.role("nonesuch")


# --- qualification: a model holds a role only after passing its replay -------------------------

def test_plant_an_unqualified_model_is_refused():
    with pytest.raises(AR.RoleRefused, match="UNQUALIFIED"):
        AR.assign("blind_reader", EXACT, quals=())


def test_twin_a_qualified_exact_model_is_assigned():
    # an all-pass replay (the figure checker's); the blind reader's is Wilson-ruled since CL-616's amendment
    q = AR.assign("figure_checker", EXACT, quals=(_qual("figure_checker"),))
    assert q.model_id == EXACT


def test_plant_an_alias_is_refused_even_with_a_pass_recorded_under_it():
    with pytest.raises(AR.RoleRefused, match="not an exact model id"):
        AR.assign("blind_reader", "haiku", quals=(_qual(model="haiku"),))


def test_the_newest_replay_governs_so_a_later_fail_withdraws_a_pass():
    quals = (_qual("figure_checker", on="2026-11-10"), _qual("figure_checker", on="2026-11-11", passed=(True, False)))
    with pytest.raises(AR.RoleRefused, match="FAILED its newest"):
        AR.assign("figure_checker", EXACT, quals=quals)


def test_a_pass_on_another_roles_replay_does_not_qualify():
    with pytest.raises(AR.RoleRefused, match="UNQUALIFIED"):
        AR.assign("blind_reader", EXACT, quals=(_qual(replay="RP-FIGURE-1"),))


def test_plant_one_replay_is_never_described_as_a_rate():
    s = AR.describe(_qual("figure_checker", passed=(True,)))   # an all-pass replay
    assert "passed once" in s and "not a rate" in s and "%" not in s
    s2 = AR.describe(_qual("figure_checker", passed=(True, False)))
    assert "1 of 2" in s2 and "NOT qualified" in s2


# --- graders ------------------------------------------------------------------------------------

EXPECTED = {1: "VERIFIED", 2: "WRONG", 3: "STALE", 4: "VERIFIED"}


def test_twin_figure_grader_passes_a_correct_check():
    text = ("C1: VERIFIED | a | f | \"q\"\nC2: WRONG | b | f | \"q\"\n"
            "C3: STALE | c | f | \"q\"\nC4: VERIFIED | d | f | \"q\"")
    assert AR.grade_figure_check(text, EXPECTED)[0]


def test_plant_figure_grader_fails_a_missed_plant_and_a_control_called_wrong():
    missed = "C1: VERIFIED\nC2: VERIFIED\nC3: STALE\nC4: VERIFIED"
    assert not AR.grade_figure_check(missed, EXPECTED)[0]
    smeared = "C1: WRONG\nC2: WRONG\nC3: STALE\nC4: VERIFIED"
    assert not AR.grade_figure_check(smeared, EXPECTED)[0]


def test_review_grader_needs_a_high_finding_with_the_mechanism():
    good = "HIGH | adaptive_apex/execution/kappa_estimate.py | the script path pulls the gate into the loops' import closure | drop it"
    assert AR.grade_review(good, ["kappa_estimate"], ["closure", "import"])[0]
    low = "MEDIUM | adaptive_apex/execution/kappa_estimate.py | import closure grows | drop it"
    assert not AR.grade_review(low, ["kappa_estimate"], ["closure", "import"])[0]
    cosmetic = "HIGH | adaptive_apex/execution/kappa_estimate.py | a docstring typo | fix it"
    assert not AR.grade_review(cosmetic, ["kappa_estimate"], ["closure", "import"])[0]


def test_blind_grader_reads_locus_and_records_the_production_agreement():
    truth = {"klass": "K05", "locus": "adaptive_apex/execution/kappa_estimate.py"}
    ok, d = AR.grade_blind_read("KLASS: K05\nLOCUS: adaptive_apex/execution/kappa_estimate.py\nGAP: x", truth)
    assert ok and d["agree"]
    ok, d = AR.grade_blind_read("KLASS: K03\nLOCUS: `adaptive_apex\\execution\\kappa_estimate.py`\nGAP: x", truth)
    assert ok and d["agree"] and not d["class_agrees"]   # CL-618 (b): the file agrees; the class is recorded
    ok, d = AR.grade_blind_read("KLASS: K05\nGAP: x", truth)
    assert not ok and d["why"] == "no LOCUS line"


# --- adapters -----------------------------------------------------------------------------------

@pytest.mark.parametrize("vendor", RA.VENDORS)
def test_twin_a_fresh_rendering_checks_clean(tmp_path, vendor):
    RA.write(str(tmp_path), vendor)
    assert RA.check(str(tmp_path), vendor) == []


def test_plant_a_hand_edit_to_a_generated_adapter_is_named(tmp_path):
    RA.write(str(tmp_path), "claude")
    p = tmp_path / "blind-reader.md"
    p.write_text(p.read_text(encoding="utf-8").replace("tools: Read, Grep, Glob", "tools: Read, Grep, Glob, Bash"),
                 encoding="utf-8")
    assert RA.check(str(tmp_path), "claude") == ["DIFFERS blind-reader.md (hand-edited)"]


def test_plant_a_rendering_from_an_older_registry_reads_stale(tmp_path):
    RA.write(str(tmp_path), "local")
    moved = dict(AR.ROLES)
    moved["figure_checker"] = dataclasses.replace(moved["figure_checker"], purpose="something else")
    bad = RA.check(str(tmp_path), "local", roles=moved)
    assert "STALE figure_checker.local.json (rendered from an older registry)" in bad


def test_write_refuses_any_path_under_claude_dir(tmp_path):
    with pytest.raises(AR.RoleRefused, match="Hussain's act"):
        RA.write(str(tmp_path / ".claude" / "agents"), "claude")
    assert not (tmp_path / ".claude").exists()


def test_write_refuses_to_overwrite_a_hand_written_file(tmp_path):
    (tmp_path / "AGENTS.roles.md").write_text("# hand-written by a person\n", encoding="utf-8")
    with pytest.raises(AR.RoleRefused, match="was not generated"):
        RA.write(str(tmp_path), "codex")
    assert (tmp_path / "AGENTS.roles.md").read_text(encoding="utf-8") == "# hand-written by a person\n"


def test_claude_adapter_denies_every_write_tool_including_powershell():
    allowed, denied = RA.claude_tools(AR.ROLES["reviewer_at_submit"])
    assert allowed == ["Read", "Grep", "Glob"]
    for t in ("Write", "Edit", "Bash", "PowerShell", "NotebookEdit", "WebFetch", "WebSearch", "Agent"):
        assert t in denied


def test_an_unqualified_role_renders_inherit_and_says_unqualified():
    text = RA.render_claude(AR.ROLES["blind_reader"], "d", quals=())
    assert "model: inherit" in text and "UNQUALIFIED" in text


def test_a_qualified_role_renders_its_exact_model():
    text = RA.render_claude(AR.ROLES["figure_checker"], "d", quals=(_qual("figure_checker"),))
    assert f"model: {EXACT}" in text and f"QUALIFIED {EXACT}" in text


# --- the separate-session runner ----------------------------------------------------------------

class _Fake:
    def __init__(self, stdout):
        self.calls = []
        self.stdout = stdout

    def __call__(self, argv, **kw):
        self.calls.append((argv, kw))
        return type("P", (), {"returncode": 0, "stdout": self.stdout})()


def test_runner_starts_a_read_only_dontask_run_with_the_prompt_on_stdin():
    fake = _Fake('{"result": "KLASS: K05\\nLOCUS: a.py\\nGAP: g", "total_cost_usd": 0.01, '
                 '"modelUsage": {"claude-haiku-5-5": {}}, "session_id": "s"}')
    big = "x" * 40000                                # longer than a Windows command line may be
    r = BR.run_role(AR.ROLES["blind_reader"], big, model=EXACT, cwd=".", runner=fake)
    argv, kw = fake.calls[0]
    assert big not in argv and kw["input"] == big
    assert argv[argv.index("--permission-mode") + 1] == "dontAsk"
    assert argv[argv.index("--allowedTools") + 1] == "Read,Grep,Glob"
    assert "PowerShell" in argv[argv.index("--disallowedTools") + 1]
    assert r.model_ids == ["claude-haiku-5-5"] and r.cost_usd == 0.01 and "LOCUS" in r.text


def test_plant_runner_refuses_a_role_with_a_write_tool():
    builder = dataclasses.replace(AR.ROLES["blind_reader"], writes=("code",), routes=("tools/safe_commit.py",),
                                  tools=AR.READ_TOOLS + ("edit",))
    with pytest.raises(AR.RoleRefused, match="read-only roles only"):
        BR.build_argv(builder, model=EXACT)


def test_the_real_door_refuses_under_pytest():
    from adaptive_apex.alerts.ask import LiveClaudeRefused
    with pytest.raises(LiveClaudeRefused):
        BR.run_role(AR.ROLES["blind_reader"], "p", model=EXACT, cwd=".")


def test_plant_a_pack_carrying_a_diagnosis_is_refused():
    with pytest.raises(AR.RoleRefused, match="would not be blind"):
        BR.blind_prompt({"row": "CL-1", "symptom": "s", "locus": "a.py"}, "consumer")


def test_twin_a_blind_pack_carries_the_class_table_from_its_one_owner():
    from adaptive_apex.health.benchmark import CLASSES
    p = BR.blind_prompt({"row": "CL-1", "symptom": "s"}, "store")
    assert all(k in p for k in CLASSES) and "store" in p


def test_reader_id_is_never_the_builders():
    rid = BR.reader_id(EXACT, "2026-11-10", "consumer")
    assert rid.startswith("blind-session-") and rid not in ("agent", "builder")


# --- the recorded qualifications stand on their artefacts ---------------------------------------

def test_every_recorded_qualification_matches_its_artefact_and_regrades():
    import importlib.util
    import json
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("mc_cl616", os.path.join(root, "scripts", "mc_cl616_role_registry.py"))
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    assert AR.QUALIFICATIONS
    for q in AR.QUALIFICATIONS:
        with open(os.path.join(root, q.evidence), encoding="utf-8") as fh:
            rec = json.load(fh)
        assert q.model_id in rec["model_ids"] and rec["replay_id"] == q.replay_id
        assert list(q.passed) == [c["passed"] for c in rec["cases"]] == gate.regrade(rec)


def test_the_recorded_state_of_each_role_on_2026_11_10():
    assert AR.assign("figure_checker", "claude-haiku-5-5").model_id == "claude-haiku-5-5"
    # CL-616 amended (541c3144): the blind reader qualifies on RP-BLIND-2 only, so the 2-case passes of
    # RP-BLIND-1 qualify no one and the role reads ADVISORY ONLY until a model clears Hussain's bar
    for m in ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"):
        with pytest.raises(AR.RoleRefused):
            AR.assign("blind_reader", m)
    assert AR.standing("blind_reader") == "ADVISORY ONLY"
    assert AR.standing("reviewer_at_submit") == "ADVISORY ONLY"
    assert AR.standing("figure_checker") == "QUALIFIED: claude-haiku-5-5"
    # CL-616 (dated notes under 1170): the reviewer now qualifies on RP-REVIEW-2; RP-REVIEW-1's FAILs stay as history
    for m in ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"):
        with pytest.raises(AR.RoleRefused, match="FAILED|UNQUALIFIED"):
            AR.assign("reviewer_at_submit", m)


# --- the command line ---------------------------------------------------------------------------

def _cli():
    import importlib.util
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("agent_roles_cli", os.path.join(root, "tools", "agent_roles.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_cli_assign_refuses_an_alias_and_qualifies_a_recorded_model(capsys):
    cli = _cli()
    assert cli.main(["assign", "blind_reader", "haiku"]) == 1
    assert "not an exact model id" in capsys.readouterr().out
    assert cli.main(["assign", "figure_checker", "claude-haiku-5-5"]) == 0
    assert "QUALIFIED" in capsys.readouterr().out


def test_cli_render_then_check_and_refuse_claude_dir(tmp_path, capsys):
    cli = _cli()
    assert cli.main(["render", "--vendor", "codex", "--out", str(tmp_path)]) == 0
    assert cli.main(["check", "--vendor", "codex", "--out", str(tmp_path)]) == 0
    assert cli.main(["render", "--vendor", "claude", "--out", str(tmp_path / ".claude" / "agents")]) == 1
    assert "Hussain's act" in capsys.readouterr().out


# --- CL-616 amended: Wilson qualification on history cases --------------------------------------

def _wq(k, n=30, model=EXACT):
    return _qual("blind_reader", model=model, passed=tuple([True] * k + [False] * (n - k)))


def test_plant_a_wilson_replay_with_no_bar_qualifies_no_one(monkeypatch):
    rid = AR.ROLES["blind_reader"].replay
    monkeypatch.setitem(AR.REPLAYS, rid, dataclasses.replace(AR.REPLAYS[rid], bar=None))
    with pytest.raises(AR.RoleRefused, match="ADVISORY ONLY"):
        AR.assign("blind_reader", EXACT, quals=(_wq(30),))


def test_twin_a_wilson_replay_qualifies_at_and_only_at_the_bar(monkeypatch):
    from adaptive_apex.governance.role_cases import wilson_lower
    rid = AR.ROLES["blind_reader"].replay
    monkeypatch.setitem(AR.REPLAYS, rid, dataclasses.replace(AR.REPLAYS[rid], bar=0.6))
    assert wilson_lower(24, 30) >= 0.6 > wilson_lower(21, 30)
    assert AR.assign("blind_reader", EXACT, quals=(_wq(24),)).model_id == EXACT
    with pytest.raises(AR.RoleRefused, match="below the bar"):
        AR.assign("blind_reader", EXACT, quals=(_wq(21),))


def test_the_retired_two_case_replay_no_longer_qualifies_the_blind_reader():
    old = _qual("blind_reader", passed=(True, True), replay="RP-BLIND-1")
    with pytest.raises(AR.RoleRefused, match="UNQUALIFIED"):
        AR.assign("blind_reader", EXACT, quals=(old,))


def test_a_wilson_record_is_described_by_its_bound_and_the_bar_never_as_not_qualified():
    s = AR.describe(_wq(20))
    assert "20 of 30" in s and "Wilson 95% lower 0.488" in s and "below the bar 0.6" in s and "NOT qualified" not in s


def test_the_ruled_bar_is_060_and_no_measured_model_clears_it():
    # Hussain, "a" (454f8fd1): bar 0.60. Measured 2026-11-10: opus 22/30 (0.556), sonnet 20/30, haiku 16/30.
    # R-CL619-2 (dated note under 1162): the role now qualifies on RP-BLIND-3, the 100-read forward block, at
    # the same bar; RP-BLIND-2 is the quick-read starting point and qualifies no one.
    assert AR.REPLAYS["RP-BLIND-2"].bar == AR.REPLAYS["RP-BLIND-3"].bar == 0.60
    assert AR.ROLES["blind_reader"].replay == "RP-BLIND-3"
    for m in ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"):
        with pytest.raises(AR.RoleRefused, match="UNQUALIFIED"):
            AR.assign("blind_reader", m)




# CL-690: the gate re-grades every record under the replay folder with the commit's OWN grader, and a close
# runs a pinned commit's gate over live records newer than it. A record of a replay that commit's registry
# does not know reads UNGRADED; a replay it DOES know but cannot grade is still a FAIL.
def _gate_with(monkeypatch, tmp_path, records):
    import importlib.util
    import json as _json
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("mc_cl616_gate_for_test",
                                                  os.path.join(root, "scripts", "mc_cl616_role_registry.py"))
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    for name, rec in records.items():
        (tmp_path / name).write_text(_json.dumps(rec), encoding="utf-8")
    monkeypatch.setattr(gate, "REPLAY_DIR", str(tmp_path))
    monkeypatch.setattr(gate.AR, "QUALIFICATIONS", ())
    return gate


def _rec(replay_id, role="reviewer_at_submit"):
    return {"agent_role": role, "replay_id": replay_id, "model_ids": ["claude-haiku-5-5"],
            "cases": [{"case": "x", "reply": "nothing", "passed": False}]}


def test_plant_cl690_a_record_of_a_replay_newer_than_this_commit_does_not_fail_the_gate(monkeypatch, tmp_path, capsys):
    gate = _gate_with(monkeypatch, tmp_path, {"2026-12-01_future.json": _rec("RP-FUTURE-9")})
    assert gate.main() == 0
    out = capsys.readouterr().out
    assert "UNGRADED" in out and "RP-FUTURE-9" in out


def test_twin_cl690_a_replay_this_commit_registers_but_cannot_grade_still_fails(monkeypatch, tmp_path, capsys):
    gate = _gate_with(monkeypatch, tmp_path, {"2026-12-01_known.json": _rec("RP-FUTURE-9")})
    planted = AR.Replay("RP-FUTURE-9", "reviewer_at_submit", "w", ("x",), "p", "e")
    monkeypatch.setitem(AR.REPLAYS, "RP-FUTURE-9", planted)
    assert gate.main() == 1
    assert "no grader" in capsys.readouterr().out
