"""F25 / CL-115 — two rulings bound two money-path numbers and the register
held neither; and the check that should have found them looked in one of the
three places such citations live.

WHAT THE FAULT SAID, AND WHAT STATION 1 FOUND
==============================================
CL-115: *"Two rulings cited as binding in code and config have no ledger
entry, no register entry and no verbatim text."* Re-verified 2026-10-07 and
the row is overtaken in one respect and understated in another:

* **Overtaken** — both texts were ratified the morning of 2026-10-07 in the
  rulings sitting (ledger addendum 619 and the dated note under it), by
  adoption: *"adopt that line"* and *"adopt your recommendation"*. The row's
  own `Needs a ruling` cell now reads `no — BOTH GIVEN`. What was left is
  engineering's half, which the row names: register them.
* **Understated** — the row treats this as two missing entries. The reason
  they were missing for 47 days is that `ARCH.orphans`, the nightly receipt
  whose whole job is "a cited ruling id must exist in the register", scanned
  `adaptive_apex/health/*.py` plus `checkers/*.py` and nothing else. Both ids
  were cited from `config/system.yaml` and `adaptive_apex/runtime/`. The
  receipt read GREEN throughout. They were found by F21's station 1 widening
  that scan BY HAND. **Registering the two ids closes the instance and leaves
  the class exactly as it was**, which is why this file also pins the scope.

The station-1 question L10 earned — *does the green CHECK ask the same
question as the fault?* — answers NO here, and that is the gap R3 sends to a
build rather than to a note.

THE THIRD FINDING, PINNED HERE AND RAISED FOR HUSSAIN
======================================================
R-ECON-2 is a ratified conditional: the haircut moves 0.5 -> 0.75 *"only when
KC4 decides promotions to paper or live, not just library backtests"*.
Addendum 619's note recorded the trigger as NOT fired, and said in terms what
it had not checked: *"callers were read, not the flow — whether library-route
survivors are the only route into paper was not traced; if they are, the
trigger has effectively fired and this is the place to say so."*

Traced here. **The antecedent is TRUE**, and the note's own caller list was
three short. `test_r_econ_2s_trigger_condition_is_measured_true` is the
evaluation; `test_the_haircut_still_reads_point_five_which_is_the_raised_
finding` pins the consequence as UNAPPLIED. A money-path value is not
engineering's to move, so this file records the disagreement and changes
nothing — R4 clause (a): the contradiction IS the finding.

Research: `research/R-F25-cited-rulings.md`. Plants: `scripts/mc_f25_cited_
rulings.py`.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from adaptive_apex.governance.ruling_register import (
    RULINGS, RulingStatus, by_id)
from adaptive_apex.health.checkers.architecture import (
    EXEMPT_ORPHANS, ORPHAN_SCAN_GLOBS, SCAN_SELF, estate_orphan_citations,
    orphan_citations, scan_paths, stale_exemptions)

REPO = Path(__file__).resolve().parents[1]
LEDGER = REPO / "MILESTONE_LEDGER.md"


def _register_ids():
    return {r.ruling_id for r in RULINGS}


def _addendum_619() -> str:
    t = LEDGER.read_text(encoding="utf-8")
    return t[t.index("## Addendum 619"):t.index("## Addendum 620")]


def _ratified_blocks():
    """The two adopted blocks, unwrapped from the ledger's quote markers."""
    out = []
    for q in re.findall(r'^> \*\*"(.+?)"\*\*\s*$', _addendum_619(), re.S | re.M):
        out.append(re.sub(r"\s+", " ", q.replace("\n> ", " ")).strip())
    return out


# ═══════════════════════ the declared half: both rulings registered ════════


@pytest.mark.parametrize("ruling_id", ["R-ECON-1", "R-ECON-2"])
def test_the_cited_ruling_now_resolves(ruling_id):
    """CL-115's literal complaint: `ruling_register.by_id` returned NOTHING
    for either, so a reader resolving a ruling that binds a money-path number
    got nothing back."""
    r = by_id(ruling_id)
    assert r is not None, f"{ruling_id} is still absent — CL-115 is not closed"
    assert r.status is RulingStatus.IN_FORCE
    assert r.binds
    assert r.basis, "R1: a ruling whose grounds are unrecorded can only be re-litigated"


@pytest.mark.parametrize("ruling_id", ["R-ECON-1", "R-ECON-2"])
def test_the_registered_text_is_byte_equal_to_what_was_ratified(ruling_id):
    """**THE WHOLE POINT OF THE FAULT.** `text` is contractually VERBATIM,
    and the defect CL-115 names is a paraphrase standing in for a ruling
    (R-PS-1's shape). A transcription that is merely careful is not evidence;
    this compares the register's string against the ledger's own quote block
    character for character."""
    blocks = _ratified_blocks()
    assert len(blocks) == 2, (
        f"addendum 619 no longer yields two ratified quote blocks "
        f"({len(blocks)} found) — the texts this register entry claims to "
        "carry cannot be verified against their source")
    expected = blocks[0] if ruling_id == "R-ECON-1" else blocks[1]
    assert by_id(ruling_id).text == expected


@pytest.mark.parametrize("ruling_id", ["R-ECON-1", "R-ECON-2"])
def test_the_text_is_recorded_as_a_formulation_and_not_as_his_words(ruling_id):
    """He SAW these words and adopted them, which is stronger than R-COV-18
    (where the operator ratified a disposition in a sentence and never saw
    the wording) — and still not authorship. Recording them OPERATOR_VERBATIM
    would claim he wrote prose the session wrote, which is addendum 61's
    defect with a governance object's authority behind it."""
    r = by_id(ruling_id)
    assert r.text_provenance == "LEDGER_FORMULATION"
    assert "adopt" in r.ratified_by, (
        "the adoption is what makes this text ratified rather than drafted; "
        "`ratified_by` must say so, as R-KILL-7's entry does")


def test_the_decision_date_is_kept_and_is_not_the_adoption_date():
    """Two true dates, and picking either alone loses the other. The
    DECISIONS are 2026-08-21 and every citation in the estate says so; the
    TEXTS are 2026-10-07. Dating the entries 2026-10-07 would erase the date
    the estate cites; dating the texts 2026-08-21 would claim words existed
    when none did — which is the fault itself."""
    for rid in ("R-ECON-1", "R-ECON-2"):
        assert by_id(rid).ratified_on == "2026-08-21"
        assert "2026-10-07" in by_id(rid).ratified_by


def test_r_econ_1s_text_states_no_digit_which_is_a_declared_limit():
    """**A LIMIT, RECORDED RATHER THAN WORKED AROUND.** He asked for the
    ruling "in non technical line", so the ratified text says "four times",
    "half" and "twice over" and contains no numeral. `health/cited_values.py`
    answers "does the owner's text state the value the constant claims from
    it?" by looking for the value IN THE TEXT, and its docstring is explicit
    that it "does not read prose numbers in the owner ('three')".

    So R-ECON-1 is a ruling a HUMAN can check in one second and a MACHINE
    cannot check at all. Teaching the lens number-words so that this
    registration goes green would be changing a check to accommodate a build,
    which R3 forbids in terms. The limit is therefore pinned, not fixed, and
    the route out is a governance act: either the ruling gains a technical
    restatement, or the lens gains a stated number-word table — each its own
    act with its own ruling, and never in the same one as this build.
    """
    text = by_id("R-ECON-1").text
    assert not re.search(r"\d", text.replace("2026-08-21", "")), (
        "R-ECON-1's text now contains a digit. If a technical restatement "
        "was ratified, this limit is discharged — retire this test "
        "deliberately and say so in the ledger, rather than loosening it.")
    for word in ("four times", "half", "twice over"):
        assert word in text


# ═══════════════════════ the gap: the scan's scope ═════════════════════════


def test_the_old_scope_was_blind_to_both_ids_and_that_is_the_gap():
    """**THE FAULT'S MECHANISM, REPRODUCED.** Not an argument that the old
    scope was too narrow — the measurement. Both ids are cited from files the
    nightly never opened, so with those ids removed from the register the old
    scan still reports nothing while the new one reports both."""
    pretend_unregistered = _register_ids() - {"R-ECON-1", "R-ECON-2"}

    # The OLD scope, run through the same machinery so the comparison is
    # apples to apples. `SCAN_SELF` is excluded from both sides: this file's
    # own prose now names R-ECON-1 and R-ECON-2 while DOCUMENTING the fault,
    # and `architecture.py` sits inside the old health-package scope, so
    # counting a checker's description of a defect as a citation of it would
    # make the old scan look sighted for the wrong reason. Found by running
    # this test, which failed on exactly that.
    OLD_GLOBS = ("adaptive_apex/health/*.py",
                 "adaptive_apex/health/checkers/*.py")
    old, _ = estate_orphan_citations(pretend_unregistered, str(REPO),
                                     globs=OLD_GLOBS)
    assert not any(i.startswith("R-ECON") for i in old), (
        f"the health-package scope now sees {sorted(old)} — the premise of "
        "this fault has changed and the gap needs re-measuring, not "
        "re-asserting")

    new, _ = estate_orphan_citations(pretend_unregistered, str(REPO))
    assert set(new) == {"R-ECON-1", "R-ECON-2"}, new
    assert any(f.endswith("config/system.yaml") for f in new["R-ECON-1"]), (
        "config/ is the carrier the old scan's own regex would have matched "
        "but whose files it never opened; if it is out of scope again the "
        "widening has been undone")


def test_the_original_path_keyed_scan_is_untouched():
    """The widening ADDED a function; it did not change the old one. Three
    callers still pass `orphan_citations` an explicit path list —
    `tests/test_f21_governance_tooling.py`, `tests/test_health_judgment_
    checkers.py` and its own in-package users — and two concurrent sessions
    were told on 2026-10-07 that their callers were safe. This is that
    promise, checked rather than asserted."""
    p = REPO / "adaptive_apex/scenarios/apex_harness_m11.py"
    assert orphan_citations([str(p)], _register_ids() | {"R-RGM-4"}) == {}
    # It still reports path -> ids, and it still has NO exemption concept:
    # R-RGM-4 is genuinely absent from the register, so with the real id set
    # the path-keyed form names it. The exemption belongs to the estate-wide
    # question, not to a caller handing this function a path list — which is
    # why widening had to be a new function rather than a change to this one.
    assert orphan_citations([str(p)], _register_ids()) == {
        str(p): ["R-RGM-4"]}, (
        "the path-keyed form no longer reports path -> ids; a caller that "
        "indexes its result by path is now reading something else")


def test_the_estate_carries_no_orphan_citation_today():
    """The receipt's own question, at the scope it now runs."""
    orphans, _ = estate_orphan_citations(_register_ids(), str(REPO))
    assert orphans == {}, (
        f"ruling ids are cited but absent from the register: {orphans}. "
        "Either the citation is wrong or the ruling is owed its entry — the "
        "R-GOV-1 class. Resolve against the ledger before treating as either.")


def test_the_scan_reaches_every_place_a_citation_can_bind_behaviour():
    """A scope is only as good as what it opens. Pinned by COUNT and by
    CARRIER, because a glob can silently stop matching."""
    paths = scan_paths(str(REPO))
    assert len(paths) > 700, (
        f"the scan sees only {len(paths)} files; it saw 878 when CL-115 was "
        "folded. A glob has stopped matching.")
    for carrier in ("adaptive_apex/", "scripts/", "tools/", "config/"):
        assert any(p.startswith(carrier) for p in paths), carrier
    assert any(p.endswith(".yaml") for p in paths), (
        "config YAML is out of scope again — it is where this estate keeps "
        "its decision-path parameters, and it is where CL-115's own two "
        "citations lived")


def test_markdown_is_deliberately_out_of_scope():
    """**NOT AN OVERSIGHT, AND THE LIVE CASE IS NAMED.** The ledger, research
    notes and the vault cite rulings narratively, and a ratified ruling may be
    DELIBERATELY unregistered there: session `-f2` confirmed on 2026-10-07
    that R-F16-1..3 are ratified in addendum 625 and deliberately absent from
    the register under the sitting precedent of addendum 611. A
    markdown-scoped orphan check would call all three orphans and be WRONG,
    not merely noisy."""
    assert not any(p.endswith(".md") for p in scan_paths(str(REPO)))
    assert not any(g.endswith(".md") for g in ORPHAN_SCAN_GLOBS)


def test_the_scan_does_not_read_its_own_definitions():
    """`EXEMPT_ORPHANS`'s basis QUOTES the id it exempts. With this file in
    scope the exemption cites itself, stays 'earned' for ever, and
    `stale_exemptions` can never fire its no-longer-cited limb — the FSE 2025
    useless-suppression failure reintroduced inside the thing built to
    prevent it. Found by RUNNING the first form of the scan, not by reading
    it."""
    assert SCAN_SELF not in scan_paths(str(REPO))
    _, exempted = estate_orphan_citations(_register_ids(), str(REPO))
    assert SCAN_SELF not in exempted.get("R-RGM-4", []), (
        "the exemption is citing itself again")


# ═══════════════════════ the exemption, and its self-retirement ════════════


def test_the_one_exemption_is_earned_and_carries_its_record():
    """Sadowski et al. (ICSE 2015, grade A): an effective false positive is
    "any report from the tool where a user chooses not to take action", and
    above 25% "we may decide to turn the analyzer off immediately". The
    widened scan's only standing finding is one nobody will ever act on, so
    without this exemption it ships at a 100% effective false-positive rate
    and gets muted. The exemption must therefore exist — and must be
    JUSTIFIED, which is the half that rots when it is missing."""
    assert set(EXEMPT_ORPHANS) == {"R-RGM-4"}, (
        f"the exemption set has changed: {sorted(EXEMPT_ORPHANS)}. Each entry "
        "suppresses a governance question — adding one is a deliberate act "
        "that needs its own ledger basis, not a way to quieten a scan.")
    basis = EXEMPT_ORPHANS["R-RGM-4"]
    assert "addendum 244" in basis
    assert "DELIBERATE AND RECORDED" in basis, (
        "the exemption no longer quotes the record that makes the absence "
        "deliberate; an exemption whose basis is a summary is the paraphrase "
        "defect in a second place")

    # Whitespace-collapsed on both sides: the ledger hard-wraps at ~70
    # columns, so the quoted sentence is split mid-phrase on disk. Comparing
    # raw would fail on the line break rather than on the claim.
    ledger = re.sub(r"\s+", " ", LEDGER.read_text(encoding="utf-8"))
    assert ("the ids' absence from ruling_register.py is DELIBERATE AND "
            "RECORDED") in ledger, (
        "the quoted basis is no longer in the ledger — the exemption is "
        "standing on a citation that cannot be checked")


def test_the_exemption_is_live_today():
    assert stale_exemptions(_register_ids(), str(REPO)) == {}


def test_a_registered_id_retires_its_own_exemption():
    """Limb one of the self-retirement. Hu, Wang, Rubin & Pradel (FSE 2025,
    grade A) measured that "50.8% of all suppressions do not affect any
    warning and hence are practically useless" and that suppressions
    "continuously increase over time". An exemption that outlives its reason
    is that finding, so both reasons are checked rather than assumed."""
    stale = stale_exemptions(_register_ids() | {"R-RGM-4"}, str(REPO))
    assert "R-RGM-4" in stale and "now IN the register" in stale["R-RGM-4"]


def test_an_uncited_id_retires_its_own_exemption(tmp_path):
    """Limb two. A scope with nothing in it cites nothing, so the exemption
    suppresses nothing and must say so."""
    (tmp_path / "config").mkdir()
    stale = stale_exemptions(_register_ids(), str(tmp_path))
    assert "R-RGM-4" in stale and "no longer cited" in stale["R-RGM-4"]


def test_an_exemption_without_a_basis_is_refused():
    """An unjustified suppression is a hole, however well-meant."""
    stale = stale_exemptions(_register_ids(), str(REPO),
                             exempt={"R-RGM-4": "   "})
    assert "R-RGM-4" in stale and "no basis" in stale["R-RGM-4"]


def test_a_planted_orphan_is_caught_in_each_carrier(tmp_path):
    """**THE CONTROL.** Every assertion above passes on an estate that has no
    orphans, which is the shape this programme has found green four times
    over. So one is planted in each carrier the widening added, and the scan
    is required to find all four."""
    for rel in ("adaptive_apex/runtime/x.py", "scripts/y.py",
                "tools/z.py", "config/w.yaml"):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("# cites R-NOPE-9 which no register holds\n",
                     encoding="utf-8")
    (tmp_path / "notes.md").write_text("R-NOPE-8 narrative\n", encoding="utf-8")

    orphans, _ = estate_orphan_citations(_register_ids(), str(tmp_path))
    assert set(orphans) == {"R-NOPE-9"}, orphans
    assert len(orphans["R-NOPE-9"]) == 4, (
        f"only {len(orphans['R-NOPE-9'])} of 4 carriers reported: "
        f"{orphans['R-NOPE-9']}")
    assert "R-NOPE-8" not in orphans, "markdown was read"


# ═══════════════════════ R-ECON-2's trigger, evaluated ═════════════════════


def test_r_econ_2_is_a_ratified_conditional_not_an_open_question():
    """PENDING_TRIGGER means "NOT YET RATIFIED, AND NOT YET NEEDED — an open
    question". R-ECON-2 is ruled; only its consequent is conditional, which is
    R-COV-16's shape: IN_FORCE carrying a trigger_condition.

    `adaptive_apex/runtime/economics.py` has claimed since 2026-08-21 that
    R-ECON-2 "is PENDING_TRIGGER" — a register status asserted for a ruling
    the register did not hold at all."""
    r = by_id("R-ECON-2")
    assert r.status is RulingStatus.IN_FORCE
    assert r.trigger_condition, (
        "the condition is what makes this ruling checkable; without it the "
        "entry records a decision nobody can evaluate")
    assert "paper or live" in r.trigger_condition


def test_r_econ_2s_trigger_condition_is_measured_true():
    """**THE CONJUNCTION, ON ONE OBJECT.** R-EST-15's audit is the estate's
    record of what reading two clauses separately costs — it reported a
    condition TRUE by checking each limb against a different object. Both
    limbs are read here against the one path a strategy actually takes.

    Limb 1 — KC4 is a conjunct of the creation loop's `final_pass`.
    Limb 2 — the tester admits nothing that does not claim `final_pass`.

    Together: KC4 decides promotion to paper, not merely library backtests.
    """
    loop = (REPO / "scripts/loop_background.py").read_text(encoding="utf-8")
    assert "kc4 = rs.kc4_verdict(" in loop, (
        "the creation judge no longer calls kc4_verdict — limb 1 of "
        "R-ECON-2's condition must be re-measured, not assumed")
    assert 'final = state == "PASSED" and kc4' in loop, (
        "KC4 is no longer a conjunct of final_pass. If the judge was "
        "restructured the condition may now be FALSE, which would change "
        "what R-ECON-2 requires — re-measure and re-raise.")

    intake = (REPO / "adaptive_apex/testing/intake.py").read_text(encoding="utf-8")
    assert 'if not bool(feed_row.get("final_pass")):' in intake
    assert "nothing to admit" in intake, (
        "the tester no longer halts on a row without final_pass — limb 2 is "
        "broken and paper has a route that KC4 does not gate")


def test_the_haircut_still_reads_point_five_which_is_the_raised_finding():
    """**THIS TEST PINS A NON-CONFORMANCE ON PURPOSE, AND IT IS NOT A BUG.**

    R-ECON-2 is IN_FORCE, its antecedent is TRUE (above), and its consequent
    — the haircut at 0.75 — is NOT applied: `config/system.yaml` still reads
    0.5. A money-path parameter is a governance call and engineering does not
    take it, so the disagreement is RECORDED and nothing is moved.

    The estate's precedent for pinning a known, deliberate non-conformance is
    `test_the_undated_config_scalar_cannot_match_a_superseded_schedule`, whose
    own docstring says it should start failing and be retired deliberately.
    This is the same: **when Hussain rules, this test is what must be changed,
    in the same act that changes the value.** Until then it is the standing
    evidence that the question is open rather than forgotten.

    NOT settled here, and stated so the next reader does not take it as
    settled: whether 0.75 is the right number at all. Harvey & Liu's own
    published code computes the haircut as an OUTPUT of the multiple-testing
    correction, never a constant, and puts it ABOVE 50% below roughly 0.4
    Sharpe — so for a weak strategy 0.5 is already lenient. See
    research/R-F25-cited-rulings.md, leg 2.
    """
    cfg = yaml.safe_load((REPO / "config/system.yaml").read_text(encoding="utf-8"))
    haircut = cfg["gates"]["economics"]["edge_realization_haircut"]
    assert haircut == 0.5, (
        f"the haircut now reads {haircut}. If it was moved to 0.75 under "
        "R-ECON-2 then the ruling's consequent has been applied and this "
        "test has done its job — retire it in that same act, with the ledger "
        "entry that records the decision.")
    assert cfg["gates"]["economics"]["min_edge_to_cost"] == 2.0
