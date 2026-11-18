"""CL-840 (F142): the rule programme's hunt reader must not call an older, really-hunted family NOT HUNTED.

`loop_background` hunts a family missing from `KU_HYPS` on the known-known tier (the branch at the `tier =` line),
and `seasonality` is scoped by `family_scope.DAILY_ONLY_FAMILIES` and `OUT_OF_CLASS`, not the F04 tuple. Those two
owners belong to families the programme BUILT (`rule_library.CANDIDATES`), and only to them."""
from adaptive_apex.research import rule_library as rl
from adaptive_apex.research import rule_programme as rp


def test_an_older_hunted_family_declared_admitted_reads_hunted():
    """The PLANT: on HEAD before the fix this read 'not hunted: missing from loop_background.KU_HYPS, family_scope'."""
    assert "seasonality" not in rl.CANDIDATES
    assert rp.wiring_gaps("seasonality", ".") == []
    holds = rp.hunt_holds(rp.load("."), "2026-11-18", ".")
    assert "seasonality" not in holds, holds.get("seasonality")


def test_a_programme_family_still_owes_the_programme_owners(monkeypatch):
    """The GREEN TWIN, same reader: a family the programme built still owes the known-unknown tier and the F04 scope;
    take an admitted one out of KU_HYPS and the reader must name it."""
    import scripts.loop_background as lb
    fam = "abnormal_drop"
    assert fam in rl.CANDIDATES and rp.wiring_gaps(fam, ".") == []
    monkeypatch.setattr(lb, "KU_HYPS", {k: v for k, v in lb.KU_HYPS.items() if k != fam})
    assert "loop_background.KU_HYPS" in rp.wiring_gaps(fam, ".")


def test_an_older_family_missing_an_owner_every_hunted_family_needs_still_reads_not_hunted(monkeypatch):
    """The fix narrows only the two programme-only owners: an older family dropped from the loop's EFFECTS is not
    hunted, and the reader must still say so."""
    import scripts.loop_background as lb
    monkeypatch.setattr(lb, "EFFECTS", tuple((e, f) for e, f in lb.EFFECTS if f != "seasonality"))
    assert "loop_background.EFFECTS" in rp.wiring_gaps("seasonality", ".")
