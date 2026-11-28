"""F149 / CL-616 role 4 of 7, the RESEARCH LEG, entered as Hussain ruled it ("yes", ledger 7ed71b49):
research/R-CL616-role-4-research-leg.md section 5, called BY NAME (`research-leg`) from ONE shared definition
file rendered from the registry, so a builder writes only the four-part brief.

Plants (RED before the entry): the role is defined, holds web and the read-only three and nothing else, and
renders as ONE file named research-leg.md. Twins: a read-only role holding web WITHOUT a cited ruling is still
invalid, and every other role renders unchanged in name.
"""
import dataclasses

from adaptive_apex.governance import agent_roles as AR
from adaptive_apex.governance import role_adapters as RA


def test_plant_the_research_leg_is_defined_and_sound():
    r = AR.role("research_leg")
    assert AR.validate(r) == []
    assert "research_leg" not in AR.NAMED_UNDEFINED
    assert r.writes == () and r.routes == ()
    assert set(r.tools) == set(AR.READ_TOOLS) | {"web"}
    assert set(r.halt) == set(AR.HALT_CLASSES)
    assert "7ed71b49" in r.web_ruling and "7ed71b49" in r.ruling


def test_plant_it_renders_as_one_file_called_research_leg_with_web_and_no_write():
    files = RA.render_all("claude", only=("research_leg",))
    assert list(files) == ["research-leg.md"]
    text = files["research-leg.md"]
    assert "\nname: research-leg\n" in text
    allowed, denied = RA.claude_tools(AR.ROLES["research_leg"])
    assert set(allowed) == {"Read", "Grep", "Glob", "WebFetch", "WebSearch"}
    assert {"Write", "Edit", "Bash", "PowerShell", "NotebookEdit", "Agent"} <= set(denied)
    assert "\nmodel: inherit\n" in text            # the caller's model, provisionally (no replay passed)


def test_plant_the_brief_carries_each_ruled_rule():
    b = AR.RESEARCH_LEG_BRIEF
    for phrase in ("ONE question", "never decide", "write nothing",
                   "the question", "what is ruled out", "checked first", "which decision",
                   "fetched in this run", "PRIMARY, ABSTRACT or SECONDARY", "addendum 411",
                   "verbatim", "scope", "argues the other way", "none found, searched:",
                   "second-hand", "unsourced:", "State no confidence", "Primary sources",
                   "no recommendation to adopt", "eight HALT classes"):
        assert phrase in b, phrase


def test_plant_its_replay_is_proposed_and_qualifies_no_model():
    r = AR.ROLES["research_leg"]
    rp = AR.REPLAYS[r.replay]
    assert r.replay == "RP-RES-1" and rp.agent_role == "research_leg"
    assert rp.rule == "wilson" and rp.bar is None
    assert r.status == "PROVISIONAL"               # tier, runner and replay are decisions 3 and 4, not ruled
    assert RA.qualified_model(r) is None


def test_twin_a_read_only_role_holding_web_without_a_ruling_is_invalid():
    bad = dataclasses.replace(AR.ROLES["blind_reader"], tools=AR.READ_TOOLS + ("web",))
    assert any("write tool" in x for x in AR.validate(bad))
    unruled = dataclasses.replace(AR.ROLES["research_leg"], web_ruling="")
    assert any("write tool" in x for x in AR.validate(unruled))


def test_twin_a_web_ruling_does_not_admit_any_other_write_tool():
    bad = dataclasses.replace(AR.ROLES["research_leg"], tools=AR.ROLES["research_leg"].tools + ("shell",))
    assert any("shell" in x for x in AR.validate(bad))


def test_twin_render_without_a_filter_still_renders_every_role():
    files = RA.render_all("claude")
    assert len(files) == len(AR.ROLES)
    assert "research-leg.md" in files and "blind-reader.md" in files
