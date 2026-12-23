"""F149 / CL-1153 (R-CL1153-1, A') and CL-1274 (R-CL1274-1, E'), PROVISIONAL on the READY note
research/R-CL1153-1274-f149-held-asks.md. Plants RED on the code before this build; GREEN twins on the same path."""
import json

from adaptive_apex.governance import accepted_reds as AR
from adaptive_apex.governance import agent_roles as R

V1, V2 = "scripts/mc_rcl616_7_tracker.py", "scripts/mc_rcl616_7_tracker_v2.py"


def _out(fails, verdict=None):
    crit = {f"K{i}": {"pass": f"K{i}" not in fails} for i in range(1, 7)}
    return json.dumps({"criteria": crit, "verdict": verdict or ("RED" if fails else "GREEN")}, indent=1)


#: F118 / CL-1218 (2026-12-23): the A' entries as they stood under R-CL1153-1's interim, carried here because
#: the ruled option D retired both gates (`gate_retirement.RETIRED`) and removed them from `AR.ACCEPTED`
A_PRIME = {V1: AR.AcceptedRed("R-CL616-7", 1630, "2026-12-14", frozenset({"K5"}), "rcl616_7_tracker_json"),
           V2: AR.AcceptedRed("R-CL616-7", 1630, "2026-12-14", frozenset({"K1", "K4", "K5"}), "rcl616_7_tracker_json")}


def _judge(gate, out):
    return AR.judge(gate, {"verdict": "RED", "red_clauses": AR.red_clauses(gate, out, A_PRIME)}, A_PRIME)


# ------------------------------------------------------------------ CL-1153
def test_plant_the_recorded_reds_of_the_superseded_trackers_are_accepted():
    assert _judge(V1, _out({"K5"}))[0]
    assert _judge(V2, _out({"K1", "K4", "K5"}))[0]
    assert _judge(V2, _out({"K5"}))[0]                                  # a non-empty subset is inside the set


def test_twin_any_other_criterion_red_still_fails():
    ok, why = _judge(V1, _out({"K5", "K2"}))
    assert not ok and "K2" in why
    assert not _judge(V2, _out({"K3"}))[0]


def test_twin_a_verdict_that_disagrees_with_its_criteria_is_unreadable():
    assert AR.red_clauses(V1, _out(set(), verdict="RED"), A_PRIME) == [AR.UNREADABLE]
    assert AR.red_clauses(V1, _out({"K5"}, verdict="GREEN"), A_PRIME) == [AR.UNREADABLE]
    assert AR.red_clauses(V1, "no json at all", A_PRIME) == [AR.UNREADABLE]
    assert not _judge(V1, _out(set(), verdict="RED"))[0]


def test_the_entries_stand_on_the_ruled_ask_not_on_a_class_entry():
    """F118 / CL-1218 (2026-12-23): R-CL1153-1 RULED option D (addendum 1863): both gates are RETIRED on that
    ruling, and neither is accepted RED any longer, by entry or by class."""
    from adaptive_apex.governance import gate_retirement as GR
    for g in (V1, V2):
        e = GR.RETIRED[g]
        assert (e.authority, e.addendum, e.successor) == ("R-CL1153-1", 1863, "scripts/mc_rcl616_7_tracker_v3.py")
        assert g not in AR.ACCEPTED
    assert AR.READERS["rcl616_7_tracker_json"] is not None
    assert V1 not in AR.CLASS_ENTRIES and V2 not in AR.CLASS_ENTRIES


# ------------------------------------------------------------------ CL-1274
def test_plant_the_exposure_is_stated_from_the_record():
    e = R.vendor_exposure()
    assert set(e) == set(R.ROLES)
    assert all(x["fallback"] == R.OUTAGE_FALLBACK for x in e.values())
    assert R.blind_spot_shared(e)                                       # today: one vendor, held or tried
    held = {k for k, x in e.items() if x["models"]}
    assert held and all(x["single_vendor"] for k, x in e.items() if k in held)


def test_twin_a_second_vendor_holding_a_role_moves_the_exposure_by_itself():
    holder = R.vendor_exposure()["figure_checker"]["models"][0]
    rows = [q for q in R.QUALIFICATIONS if q.agent_role == "figure_checker" and q.model_id == holder]
    other = tuple(R.Qualification(**{**{f: getattr(q, f) for f in q.__dataclass_fields__}, "model_id": "gpt-5-codex"})
                  for q in rows)
    e = R.vendor_exposure(quals=tuple(R.QUALIFICATIONS) + other)
    assert e["figure_checker"]["vendors"] == ["anthropic", "openai"]
    assert not e["figure_checker"]["single_vendor"]
    assert not R.blind_spot_shared(e)


def test_an_unknown_model_id_is_never_guessed_a_vendor():
    assert R.vendor_of("claude-opus-5-5") == "anthropic"
    assert R.vendor_of("gpt-5-codex") == "openai"
    assert R.vendor_of("local-llama-4") == "unknown"
    assert R.vendor_of("") == "unknown"
