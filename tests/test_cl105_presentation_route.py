"""CL-105 (F35-SITTING-RULING-ROUTE): the sitting's reader still modelled the route before Hussain's ruling of
2026-10-15 (ledger addendum 718). A provisional that is researched AND break-tested stands as built, IN FORCE,
AWAITING PRESENTATION, and reaches him through the assistant, presented in turn, never as a blocking ask. The
reader had no such standing: it asked a few provisionals on the phone as decisions, and the nightly I52 count
showed the rest in no reader at all. research/R-CL105-presentation-route.md is the reasoning.

Plants (RED before the build) and twins (the same path, healthy):
  * negation: a RULINGS line that only says NO ruling was self-resolved is not a provisional (addenda 910, 946,
    1167 quoted); twin: a self-resolution after an unrelated "not" in a parenthesis IS one (addendum 1090's form);
  * standing: a block that NAMES its break test (a gate script, a Break test section) is IN_FORCE; a bare
    "break-tested" word is UNTESTED (a claim is not a test);
  * route: an IN_FORCE provisional leaves the phone queue and is on the presentation list; an UNTESTED one
    stays asked; an OWED raise in the same addendum as an IN_FORCE provisional stays asked;
  * I52: an IN_FORCE provisional is in front of the assistant (visible), and an UNTESTED one waiting reads AMBER.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL  # noqa: E402
from adaptive_apex.health import governance_interval as GI  # noqa: E402

HEADER = ("# register\n\n| Seq | id | What | Owner | Tier | Workstream | Milestone | Blocked on | Done when | Status |\n"
          "|---|---|---|---|---|---|---|---|---|---|\n| G01 | CP-ONE | a build | engineering | 2 | cost | M14 | — | "
          "tests pass | OPEN |\n\n"
          "| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | "
          "Needs a ruling | Register row | Status |\n|---|---|---|---|---|---|---|---|---|---|\n")

# verbatim from the ledger (addenda 910, 946, 1167 and 1090)
NEG_910 = "RULINGS: none. Nothing was self-resolved: the rule rests on addendum 718."
NEG_946 = "RULINGS: none — no ruling was needed or self-resolved; NEW against ADMIN was settled by the rule pre-registered in the note's §3."
NEG_1167 = "RULINGS: none asked. No provisional was self-resolved. FILES: MILESTONE_LEDGER.md."
MADE_1090 = ("RULINGS: R-F89-1 (weekdays and the venue's own weekend stamps, not holidays) and R-F89-2 (seasonality "
             "hunted on daily bars only) self-resolved, researched and break-tested, sent to amos-assistant.")

TESTED = ("RULINGS: R-T-1 self-resolved under Hussain's delegation, IN FORCE, AWAITING PRESENTATION, sent to "
          "amos-assistant.\n\n**Break test** — `scripts/mc_t1_route.py`, GREEN, 4 of 4 plants RED.")
UNTESTED = "RULINGS: R-U-1 self-resolved under Hussain's delegation, break-tested, sent to amos-assistant."
MIXED = ("RULINGS: one RAISED for Hussain: whether the venue cap moves to 2%. R-M-1 self-resolved, IN FORCE.\n\n"
         "**Break test** — `scripts/mc_m1_cap.py`, GREEN.")


def _repo(tmp_path, blocks):
    r = tmp_path / "repo"
    r.mkdir()
    text = "".join(f"## Addendum {n} — x (2026-11-0{1 + i % 9})\n\nbody\n\n{line}\n\n"
                   for i, (n, line) in enumerate(blocks))
    (r / "MILESTONE_LEDGER.md").write_text(text, encoding="utf-8")
    (r / "data" / "health").mkdir(parents=True)
    for f in ("work_orders.jsonl", "closure_chain.jsonl"):
        (r / "data" / "health" / f).write_text("", encoding="utf-8")
    return str(r)


def _vault(tmp_path):
    d = tmp_path / "vault" / "05-build"
    d.mkdir(parents=True)
    (d / "open-items.md").write_text(HEADER, encoding="utf-8")
    (d / "health-checker-closure-build-order.md").write_text("# build order\n", encoding="utf-8")
    return str(tmp_path / "vault")


# ------------------------------------------------------------------ negation --

def test_plant_a_line_that_says_nothing_was_self_resolved_is_no_provisional():
    for line in (NEG_910, NEG_946, NEG_1167):
        assert GI.made_provisional(line.split(":", 1)[1]) is False, line


def test_twin_a_self_resolution_after_an_unrelated_not_is_a_provisional():
    assert GI.made_provisional(MADE_1090.split(":", 1)[1]) is True
    assert GI.made_provisional("none asked; R-X self-resolved, sent to amos-assistant.") is True


# ------------------------------------------------------------------ standing --

def test_plant_a_bare_break_tested_word_is_untested():
    assert GI.standing("## Addendum 9 — x\n\n" + UNTESTED) == GI.UNTESTED


def test_twin_a_named_break_test_is_in_force():
    assert GI.standing("## Addendum 9 — x\n\n" + TESTED) == GI.IN_FORCE


# ------------------------------------------------------------------ the route --

def test_plant_an_in_force_provisional_leaves_the_phone_queue_and_is_presented(tmp_path):
    repo, vault = _repo(tmp_path, [(600, TESTED), (601, UNTESTED)]), _vault(tmp_path)
    asked = {i.id for i in RL.queue(repo, vault)}
    shown = {p["id"]: p["standing"] for p in RL.presentation_list(repo, vault, run_on="2026-11-18")}
    assert "ADD-600" not in asked
    assert shown.get("ADD-600") == GI.IN_FORCE


def test_twin_an_untested_provisional_is_listed_untested_and_asked_only_where_it_was_asked(tmp_path):
    """Break-test finding (note section 12): the build only REMOVES asks. CL-196's pin holds a provisional is
    never newly asked; an UNTESTED one stays asked where the old reader asked it (612's "Raised for Hussain"
    form) and is otherwise on the presentation list as UNTESTED, never pushed to the phone."""
    asked_612 = ("RULINGS: Raised for Hussain — (a) `R-F21-1` on CL-94 is SELF-RESOLVED PROVISIONALLY, awaiting "
                 "his confirm.")
    repo, vault = _repo(tmp_path, [(600, TESTED), (601, UNTESTED), (612, asked_612)]), _vault(tmp_path)
    asked = {i.id.split(".")[0] for i in RL.queue(repo, vault)}
    shown = {p["id"]: p["standing"] for p in RL.presentation_list(repo, vault, run_on="2026-11-18")}
    assert "ADD-601" not in asked and shown.get("ADD-601") == GI.UNTESTED
    assert "ADD-612" in asked and shown.get("ADD-612") == GI.UNTESTED


def test_twin_an_owed_raise_beside_an_in_force_provisional_stays_asked(tmp_path):
    repo, vault = _repo(tmp_path, [(602, MIXED)]), _vault(tmp_path)
    items = [i for i in RL.queue(repo, vault) if i.id.startswith("ADD-602")]
    assert items and any("venue cap" in i.waits_on for i in items)


# ------------------------------------------------------------------ I52 --

def test_plant_i52_sees_an_in_force_provisional_as_presented_and_an_untested_one_as_amber():
    led = "## Addendum 600 — x (2026-11-01)\n\n" + TESTED + "\n\n## Addendum 601 — y (2026-11-02)\n\n" + UNTESTED + "\n"
    a = GI.assess("2026-11-18", build_order_text="", ledger_text=led, queue_items=[], tickets=[])
    rows = {r["id"]: r for r in a["rows"]}
    assert rows["ADD-600"]["standing"] == GI.IN_FORCE and rows["ADD-600"]["visible"]
    assert [r["id"] for r in a["untested"]] == ["ADD-601"]
    assert GI.receipt_from("2026-11-18", a).outcome == "AMBER"


def test_twin_i52_green_when_every_waiting_provisional_is_in_force():
    led = "## Addendum 600 — x (2026-11-01)\n\n" + TESTED + "\n"
    a = GI.assess("2026-11-18", build_order_text="", ledger_text=led, queue_items=[], tickets=[])
    assert a["untested"] == [] and a["invisible"] == []
    assert GI.receipt_from("2026-11-18", a).outcome == "GREEN"


# ------------------------------------------------------------------ blanket ratification --
# addendum 1096 (verbatim RULINGS line) and 722's header form; I52 read neither (note section 11)

BLANKET_1096 = ("RULINGS: every self-resolved provisional on the ledger through addendum 1095 RATIFIED by Hussain "
                "as built, *\"yes\"*, on the assistant's question; none self-resolved.")
BLANKET_722_HEAD = ("EVERY self-resolved provisional ruling on record RATIFIED by Hussain in one act: the self-resolved "
                    "rulings of 48 addenda from 581 to 712")


def test_plant_a_blanket_ratification_settles_every_provisional_at_or_before_its_bound():
    led = ("## Addendum 600 — x (2026-11-01)\n\n" + UNTESTED + "\n\n## Addendum 700 — y (2026-11-02)\n\n" + TESTED
           + "\n\n## Addendum 1096 — z (2026-11-06)\n\nbody\n\n" + BLANKET_1096 + "\n")
    a = GI.assess("2026-11-18", build_order_text="", ledger_text=led, queue_items=[], tickets=[])
    assert a["waiting"] == []
    assert GI.receipt_from("2026-11-18", a).outcome == "GREEN"


def test_twin_a_provisional_after_the_blanket_bound_still_waits():
    led = ("## Addendum 1096 — z (2026-11-06)\n\nbody\n\n" + BLANKET_1096 + "\n\n## Addendum 1100 — x (2026-11-07)"
           "\n\n" + TESTED + "\n")
    a = GI.assess("2026-11-18", build_order_text="", ledger_text=led, queue_items=[], tickets=[])
    assert [r["id"] for r in a["waiting"]] == ["ADD-1100"]


def test_plant_722s_header_form_bounds_at_its_enumerated_last_addendum():
    led = ("## Addendum 700 — x (2026-10-10)\n\n" + TESTED + "\n\n## Addendum 715 — y (2026-10-13)\n\n" + TESTED
           + "\n\n## Addendum 722 — " + BLANKET_722_HEAD + " (2026-10-15)\n\nbody\n\nRULINGS: one ruled by Hussain "
           "(every self-resolved provisional on record ratified); none asked; none self-resolved.\n")
    a = GI.assess("2026-11-18", build_order_text="", ledger_text=led, queue_items=[], tickets=[])
    assert [r["id"] for r in a["waiting"]] == ["ADD-715"]
