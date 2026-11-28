"""F149 / CL-616 role 3 of 7, the MONITOR AND ANALYST (session live-review), entered as Hussain ruled it WHOLE:
the definition "yes" (ledger e7e94174), the tier review with the runner separate_session and the qualification
RP-MON-1 "yes" (ledger 61821c88); research/R-CL616-role-3-monitor-analyst.md sections 5 and 6.

THE GAP this closes, beside the entry: the ruled definition gives a READ-ONLY role "shell for read-only commands
only: the estate's own reporting scripts, git log and git show", and the registry could not say so. `validate`
refused every write tool on a read-only role except a cited `web`, so the role either could not be entered or
would be entered holding an unbounded shell. `AgentRole.shell_ruling` cites the ruling and `shell_commands`
names the commands; `validate` admits `shell` to a read-only role only with both, and refuses a command list
that names a write route.

Plants (RED before the entry): the role is defined, RULED, holds the read-only three plus web and shell, its
replay RP-MON-1 is registered with no bar, its brief carries the ruled rules, and its rendered file names the
narrowed shell. Twins: an uncited or unlisted shell is still refused, a listed write route is refused, a list
without the tool is refused, and the shell ruling admits no other write tool.
"""
import dataclasses

import pytest

from adaptive_apex.governance import agent_roles as AR
from adaptive_apex.governance import role_adapters as RA


def test_plant_live_review_is_defined_ruled_and_sound():
    r = AR.role("live_review")
    assert AR.validate(r) == []
    assert "live_review" not in AR.NAMED_UNDEFINED
    assert r.writes == () and r.routes == ()
    assert set(r.tools) == set(AR.READ_TOOLS) | {"web", "shell"}
    assert set(r.halt) == set(AR.HALT_CLASSES)
    assert (r.tier, r.runner, r.replay, r.status) == ("review", "separate_session", "RP-MON-1", "RULED")
    assert "e7e94174" in r.ruling and "61821c88" in r.ruling
    assert "e7e94174" in r.web_ruling and "e7e94174" in r.shell_ruling


def test_plant_its_shell_is_the_ruled_read_only_commands():
    cmds = AR.ROLES["live_review"].shell_commands
    assert "git log" in cmds and "git show" in cmds
    assert "tools/log_fault.py --draft" in cmds            # it DRAFTS fault rows; the coordinator writes the door
    assert any("reporting scripts" in c for c in cmds)
    assert not any("--write" in c for c in cmds)


def test_plant_its_replay_rp_mon_1_is_registered_with_no_bar():
    rp = AR.REPLAYS["RP-MON-1"]
    assert rp.agent_role == "live_review" and rp.rule == "wilson" and rp.bar is None
    assert "61821c88" in rp.evidence
    for leg in ("10 planted faults", "5 healthy twins", "20 questions"):
        assert leg in rp.what, leg
    assert RA.qualified_model(AR.ROLES["live_review"]) is None
    with pytest.raises(AR.RoleRefused):
        AR.assign("live_review", "claude-opus-5-5")


def test_plant_the_brief_carries_each_ruled_rule():
    b = AR.LIVE_REVIEW_BRIEF
    for phrase in ("read-only window", "write nothing in the repository or the vault", "--draft",
                   "coordinator, who writes the door", "its source in the same breath", "unsourced:",
                   "a hypothesis, never a cause", "one alternative", "do not watch", "the checker or the alert rules",
                   "neither present nor take rulings", "exact words", "eight HALT classes",
                   "git log", "git show", "reporting scripts"):
        assert phrase in b, phrase


def test_plant_it_renders_as_live_review_md_naming_the_narrowed_shell():
    files = RA.render_all("claude", only=("live_review",))
    assert list(files) == ["live-review.md"]
    text = files["live-review.md"]
    assert "\nname: live-review\n" in text and "\nmodel: inherit\n" in text
    allowed, denied = RA.claude_tools(AR.ROLES["live_review"])
    assert set(allowed) == {"Read", "Grep", "Glob", "WebFetch", "WebSearch", "Bash", "PowerShell"}
    assert {"Write", "Edit", "NotebookEdit", "Agent"} <= set(denied)
    assert "shell read-only: git log; git show" in text


def test_twin_a_read_only_shell_needs_a_cited_ruling_and_a_command_list():
    lr = AR.ROLES["live_review"]
    assert any("write tool" in x for x in AR.validate(dataclasses.replace(lr, shell_ruling="")))
    assert any("names no commands" in x for x in AR.validate(dataclasses.replace(lr, shell_commands=())))
    bad = dataclasses.replace(AR.ROLES["blind_reader"], tools=AR.READ_TOOLS + ("shell",))
    assert any("write tool" in x for x in AR.validate(bad))


@pytest.mark.parametrize("cmd", ["git commit", "git checkout master", "tools/safe_commit.py --session X",
                                 "tools/log_fault.py --draft d.json --write", "tools/record_ruling.py",
                                 "git stash --all", "tools/close_queue.py submit F1"])
def test_twin_a_listed_write_route_is_refused(cmd):
    lr = AR.ROLES["live_review"]
    bad = dataclasses.replace(lr, shell_commands=lr.shell_commands + (cmd,))
    assert any("writes" in x for x in AR.validate(bad)), cmd


def test_twin_a_command_list_without_the_shell_tool_is_refused():
    bad = dataclasses.replace(AR.ROLES["research_leg"], shell_commands=("git log",))
    assert any("does not hold shell" in x for x in AR.validate(bad))


def test_twin_the_shell_ruling_admits_no_other_write_tool():
    lr = AR.ROLES["live_review"]
    for t in ("write", "edit", "notebook", "spawn_agent"):
        assert any(t in x for x in AR.validate(dataclasses.replace(lr, tools=lr.tools + (t,)))), t


def test_twin_roles_without_a_shell_render_unchanged_in_their_tools():
    allowed, _ = RA.claude_tools(AR.ROLES["research_leg"])
    assert set(allowed) == {"Read", "Grep", "Glob", "WebFetch", "WebSearch"}
    assert "shell read-only" not in RA.render_all("claude", only=("research_leg",))["research-leg.md"]
