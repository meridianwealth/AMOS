"""The creation-loop spec must parse, and its family claims must match the checklist.

**THE GAP THIS CLOSES, NAMED BEFORE THE BUILD (R3).** On 2026-08-27 the spec
said `E15a's ten` and listed `[ratio, threshold_macro]` as carrying no
convention. Both were false and had been for a day:

* `event` was ratified as the ELEVENTH family on 2026-08-26 (ledger addendum
  84, "E15a eleventh family, `event`") and implemented the same day as
  `run_specifications.event_window`.
* `ratio`'s convention was ruled on 2026-08-26 (ledger addendum 83) from
  Gatev, Goetzmann & Rouwenhorst (2006), so it is no longer `SPEC SILENT`.

The code had both. The ledger had both. The spec and the checklist's own
summary paragraph had neither. **Nothing noticed, because nothing read the
spec** — it could not even be parsed (five bare scalars carried a colon-space,
which YAML reads as a nested mapping), so no tool could have checked it.

**WHAT THIS DOES THAT A READING WOULD NOT.** A human comparing the two
documents catches a disagreement on the day they look. This fails the moment
either side moves, which is when the drift is cheap. That is the difference
between a check and a mechanism, and it is why the gap is closed here rather
than by re-reading the spec more carefully.

**WHY THE CHECKLIST IS THE AUTHORITY AND THE SPEC IS NOT.** The checklist's
family section carries each convention's parameters and its R1 provenance;
E15a was ratified there. The spec's `family_count` exists only so that a change
to the number is visible in the spec's own history. Where they disagree the
checklist wins, and this module asserts that direction rather than merely
asserting equality — an equality check would let a wrong number in the
authoritative document be "confirmed" by a matching wrong number in the
derived one.

**WHAT THIS DOES NOT CHECK.** That a convention is *correct*, or that its
citation supports it. Those are R1 questions for a reader; nothing mechanical
reaches them. It also does not check the spec against the CODE's family
grids — `run_specifications.GRIDS` holds 26 rule implementations, which is a
different and larger set than E15a's eleven CONVENTIONS, and conflating them
would assert a relationship that does not exist.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

REPO = Path(__file__).resolve().parents[1]
SPEC = REPO / "amos_creation_loop_v21.yaml"
CHECKLIST = REPO / "Strategy-Intake-Feasibility-Checklist.md"
GLOSSARY = REPO / "amos_creation_loop_glossary.md"

#: `### 7. `vol_target` — inverse-volatility weighting` and its ten siblings.
#: Anchored on the numbered heading because the checklist uses that form for
#: the family sections and nowhere else.
FAMILY_HEADING = re.compile(r"^### (\d+)\.\s+`([a-z_]+)`", re.MULTILINE)

#: A family section that declines to carry a convention says so in these words.
NO_CONVENTION = "**NO CONVENTION."


def _spec() -> dict:
    return yaml.safe_load(SPEC.read_text(encoding="utf-8"))


def _family_sections() -> dict[str, str]:
    """Each family's name mapped to its section body, in checklist order."""
    text = CHECKLIST.read_text(encoding="utf-8")
    hits = list(FAMILY_HEADING.finditer(text))
    assert hits, "no numbered family headings found in the checklist"
    out = {}
    for n, hit in enumerate(hits):
        end = hits[n + 1].start() if n + 1 < len(hits) else len(text)
        out[hit.group(2)] = text[hit.start():end]
    return out


def _conventions_node() -> dict:
    return next(n for n in _spec()["nodes"] if n["id"] == "family_conventions")


# ------------------------------------------------------------------ it parses

def test_the_spec_parses_at_all():
    """**The check that had to come first.** Every other assertion here is
    unreachable while the file cannot be loaded, and it could not be loaded
    for the whole of v22's life."""
    spec = _spec()
    assert isinstance(spec, dict), "the spec did not load as a mapping"
    for required in ("meta", "nodes", "edges"):
        assert required in spec, f"the spec lost its {required!r} section"


def test_every_node_carries_an_id_and_a_label():
    missing = [n for n in _spec()["nodes"] if not n.get("id") or not n.get("label")]
    assert not missing, f"nodes without an id or a label: {missing}"


def test_every_edge_names_nodes_that_exist():
    """An edge to a node that does not exist is a diagram that cannot be drawn.

    `judge.g4`, `judge.g3` and `judge.g5` address a gate inside the judge, so
    the node part is taken before the dot.
    """
    spec = _spec()
    ids = {n["id"] for n in spec["nodes"]}
    dangling = []
    for edge in spec["edges"]:
        for endpoint in edge[:2]:
            if str(endpoint).split(".")[0] not in ids:
                dangling.append((endpoint, edge))
    assert not dangling, f"edges naming unknown nodes: {dangling}"


# ------------------------------------------------- the family count and its list

def test_the_family_count_matches_the_checklist():
    """The checklist is the authority; the spec's number must follow it."""
    ratified = _family_sections()
    claimed = _conventions_node()["family_count"]
    assert claimed == len(ratified), (
        f"the spec claims {claimed} families and the checklist ratifies "
        f"{len(ratified)}: {sorted(ratified)}. The checklist is the "
        "authority — E15a was ratified there and each entry carries its own "
        "R1 provenance. Correct the spec, not the checklist.")


def test_the_families_without_a_convention_are_exactly_those_the_checklist_marks():
    """`SPEC SILENT` is a governance state, and the spec re-routes budget on it.

    A family wrongly listed here has its exploration budget re-routed away for
    no reason; a family wrongly absent gets spawned with no convention to
    supply the gaps.
    """
    silent = {name for name, body in _family_sections().items()
              if NO_CONVENTION in body}
    claimed = set(_conventions_node()["no_convention_families"])
    assert claimed == silent, (
        f"the spec lists {sorted(claimed)} as carrying no convention; the "
        f"checklist marks {sorted(silent)}. `ratio` moved out of this set on "
        "2026-08-26 when its convention was ruled, and the spec did not "
        "follow for a day.")


def test_every_family_named_as_silent_actually_exists():
    """A re-route target that is not a family is a budget share going nowhere."""
    families = set(_family_sections())
    claimed = set(_conventions_node()["no_convention_families"])
    assert claimed <= families, (
        f"the spec names {sorted(claimed - families)} as families without a "
        f"convention, and the checklist has no such family: {sorted(families)}")


def test_the_event_family_is_present_and_records_that_its_effect_has_decayed():
    """**The one family whose citation the literature has since overturned.**

    `event` cites Shleifer (1986) for downward-sloping demand curves. Greenwood
    & Sammon, *The Disappearing Index Effect*, Journal of Finance (2025),
    measure the S&P addition abnormal return falling 7.4% in the 1990s to 0.8%
    in the last decade — statistically indistinguishable from zero. The estate
    has already reproduced that null: S210 died at KC4 with p=0.1453.

    A convention may absolutely be built on a decayed effect — that is a
    pre-registered experiment, and the loop grades it E. What is not
    acceptable is carrying the 1986 citation without the 2025 one, because a
    reader would take the family for a confirmation rather than a test.
    """
    sections = _family_sections()
    assert "event" in sections, (
        "the `event` family was ratified 2026-08-26 (ledger addendum 84) and "
        "is implemented as run_specifications.event_window, but the checklist "
        "carries no section for it")
    body = sections["event"]
    assert "Shleifer" in body, "the event convention lost its primary source"
    assert "Greenwood" in body or "Disappearing Index" in body, (
        "the event family cites Shleifer (1986) without the replication that "
        "measured the effect to zero. The counter-evidence is what makes this "
        "family grade E rather than a confirmation.")


# ------------------------------------------------------- ids and stale claims

def test_an_id_the_register_owns_is_flagged_where_the_spec_reuses_it():
    """**A PLAN MAY NOT QUIETLY REUSE A RATIFIED RULING'S ID.**

    Found 2026-08-27: the spec's running list opens with `R-EST-3: three
    approaches to regime use`, and `R-EST-3` is already ratified, in force and
    implemented as something else entirely — the four-conjunct state-count
    diagnostic, with R-EST-10 and R-EST-11 ratified as two of its thresholds.

    The harm today is bounded, because every citation of R-EST-3 in CODE
    resolves to the registered meaning. The harm tomorrow is not bounded, which
    is why this fails rather than merely being noted: a reader resolving the
    id lands on the wrong ruling, and the register is the thing that is
    supposed to make a ruling findable.

    This does not demand a renumbering — that is a governance act, and two
    append-only addenda already cite the suffixed ids. It demands only that the
    collision be declared where the ids are used.

    **RESOLVED PROPERLY 2026-08-27, and the test relaxes to match — deliberately
    and in one direction only.** Hussain ratified a forward mapping (ledger
    addendum 98): the chain takes its own family, `R-CL`, and the old ids remain
    valid AS DECLARED ALIASES. So an id appearing in the form `R-CL-nn (alias
    R-EST-3x)` is no longer an undeclared reuse — it is the ratified
    relationship, stated at the point of use, which is exactly what this test
    demanded. A bare reuse with no `alias` marker and no warning block still
    fails.
    """
    from adaptive_apex.governance.ruling_register import RULINGS

    registered = {r.ruling_id for r in RULINGS}
    text = SPEC.read_text(encoding="utf-8")
    running = text.split("rulings_in_chat_running_list:")[-1]

    # **ONLY THE SUBJECT OF AN ENTRY COUNTS, NOT EVERY MENTION.** An entry that
    # CITES `R-KILL-3` is doing the right thing — the spec should name in-force
    # rulings by their real ids, and a test that flagged citations would push
    # the spec toward naming none. The defect is an id standing AS THE SUBJECT
    # of a loop entry while the register owns it for something else, which is
    # precisely what `R-EST-3: three approaches to regime use` was.
    subjects = set(re.findall(r"^\s*-\s+\"?(R-[A-Z]{2,4}-\d+)\b", running, re.MULTILINE))

    # A subject id is legitimate when the REGISTER'S OWN ENTRY for it is a
    # creation-loop ruling — that is, the register and the spec agree on what
    # the id names. The R-CL entries all carry that in their basis, written by
    # the addendum-98 mapping. `R-EST-3`'s entry does not: it is the
    # state-count diagnostic, and a spec entry claiming that id would be the
    # exact defect this test was built for.
    by_id = {r.ruling_id: r for r in RULINGS}
    undeclared = {
        rid for rid in subjects & registered
        if "Creation-loop ruling" not in by_id[rid].basis
        and not re.search(rf"alias {re.escape(rid)}\b", running)
    }
    if not undeclared:
        return
    assert "id_collision_warning" in text or "ID COLLISION" in text, (
        f"the spec's running list reuses registered ruling ids {sorted(undeclared)} "
        "without declaring them as aliases and without a collision warning. The "
        "registered meaning binds; a plan that reuses an id must say so where "
        "the id is used — either `R-CL-nn (alias R-OLD-n)` per ledger addendum "
        "98, or an explicit warning block.")


def test_the_spec_does_not_still_call_the_kill_criteria_unverified():
    """The spec listed KC2, KC3 and KC5 as having unknown definitions.

    All five are in `strategy_testing/kill_criteria.py` sourced to §6, and KC4
    and KC5 now carry ratified methods (R-KILL-1/4 and R-KILL-6/7). CLAUDE.md's
    own rule is to check the code before treating a document claim as fact
    about it; this pins the direction so the claim cannot come back.
    """
    unverified = " ".join(str(x) for x in _spec()["meta"]["unverified_in_code"])
    assert "kill_criteria.py" in unverified or "KC" not in unverified, (
        "the spec still lists the kill criteria as unverified in code. They "
        "are defined in strategy_testing/kill_criteria.py and their methods "
        "are ratified — R-KILL-1 and R-KILL-4 for KC4, R-KILL-6 and R-KILL-7 "
        "for KC5.")


# ------------------------------------------------------------------- glossary

def test_every_node_has_a_canonical_label_in_the_glossary():
    """The glossary's own closing rule: a component is named there BEFORE it
    appears anywhere else. `controls`, `holdout`, `embargo` and friends are
    glossary entries without being nodes, which is the allowed direction."""
    glossary = GLOSSARY.read_text(encoding="utf-8")
    missing = [n["id"] for n in _spec()["nodes"]
               if f"`{n['id']}`" not in glossary]
    assert not missing, (
        f"nodes with no canonical label in the glossary: {missing}. The "
        "glossary's last line requires the label to exist before the "
        "component appears in any other file.")
