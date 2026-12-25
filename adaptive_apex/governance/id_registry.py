r"""Which register issued this id — the namespace registry for build-order items.

REG-40's row states the gap as *"Item ids collide across three build orders —
namespacing required or 'item 11' stays ambiguous"*, pinned by **"no two
registers may issue the same id"**.

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** nothing declares which id spaces exist, who may issue
into each, or that an id is never reassigned — and, measured while building
this, **nothing declares where a register issues an id at all**, so a machine
cannot tell an issuance from a citation.

**What the system does today in its absence:** a reader resolves a bare id in
whichever file they happen to be reading. Two defects are on the record:

  * open-items' namespaced row `38` **collided with legacy #38** and was
    struck the same day it was written — *"the exact hazard REG-40 names, hit
    inside the hour by the row that named it"* (`open-items.md`, the struck
    row under the superseded namespaced table).
  * `REG-35c` named its blocker as *"items 33 and 34"* un-namespaced. In
    open-items ids 33/34 are retired rows about scorecard columns that no
    longer exist, so **a reader resolving them locally concludes REG-35c has
    no blocker** (ledger addendum 412 §2(iii)).

**WIDER THAN THE ROW STATES, MEASURED 2026-09-25.** The collision is not only
across files. `cost-and-paper-build-order.md` carries at least two bare
integer spaces of its own: build items (1-39, issued by headings) and a
defects table whose rows are numbered 1-14 — and defect 1 cites *"build item
10"*, so both spaces are live in one file at once.

WHAT THIS MECHANISM DOES THAT THE PIN DOES NOT REQUIRE
========================================================
The pin is satisfied by a uniqueness assertion alone. Three things here are
not required by it, and each closes part of the gap the pin does not reach:

  1. **It RESOLVES.** `resolve("33")` returns every space that issues 33, with
     the row. The defect's cost was never the collision itself; it was a
     reader resolving locally and getting a confident wrong answer.
  2. **It records STRUCK issuances as issued.** A struck id is never
     available for reuse. That is RFC 8141 Section 5's uniqueness clause —
     *"never assigned to more than one resource and never reassigned to a
     different resource"* — made mechanical, and the struck `38` row is the
     estate's own evidence for why.
  3. **It detects an unresolvable citation** — a reference to an id no
     register issues. That is the failure mode that made "items 33/34" read
     as no blocker at all.

IT DETECTS AND REPORTS; IT NEVER AMENDS
=========================================
**No vault row is renamed by this module, and none should be.** The register
is governance. Declaring that open-items' legacy `38` belongs to a space
called `LEG` is a statement about how to READ the file, not an edit to it.
Same pattern, same reason, as `tests/test_register_size_conformance.py`:
two places state one fact, neither may silently win, and a third thing checks
they agree.

A DECLARED SITE THAT NO LONGER PARSES RAISES
==============================================
Every issuance site declares the exact table header it reads. If a register's
shape changes, `RegisterShapeChanged` is raised rather than an empty result
returned. A parser that silently finds nothing would report zero collisions
and read as a pass — the shape the handover names as *"test a probe on a case
where it MUST fire before trusting its zero"*.

THE RESEARCH THIS RESTS ON, GRADED
====================================
**[A] RFC 8141 Section 5** (IETF standards track; consensus process plus
decades of deployment, not an empirical replication — the qualification is
stated rather than implied). Three properties a namespace must guarantee:
*uniqueness* (above), *consistent assignment* — "assigned by an organization
or created in accordance with a process or algorithm that is always followed"
— and *common definition*: "there are clear definitions for the syntax of
names within the URN namespace and for the process of assigning or creating
them". The remedy is stated outright: *"using different NIDs for different
collections of names ensures that no two URNs will be the same for different
resources."* The estate held none of the three.

**[A] ARK / NAAN and shoulders** (California Digital Library; deployed across
national libraries). It reconciles the two halves that otherwise conflict:
the PREFIX partitions assignment authority — shoulders *"divide your ARKs
across autonomous projects or divisions, which prevents independent
assignment operations from creating duplicate ARKs"* — while the NAME part
stays opaque: *"the Name part ... shall contain no widely recognizable
semantic information (to the extent possible)."*

**[A, AND IT ARGUES THE OTHER WAY] Berners-Lee, "Cool URIs don't change"
(W3C).** Against encoding meaning in an identifier at all: *"URIs change when
there is some information in them which changes."* On ownership — *"authorship
can change with new versions. People quit organizations and hand things on"* —
and on organisational subdivision, that it *"will be impossible to change
without destroying many many links"*.

**WHERE THEY DISAGREE, AND THE RECONCILED DECISION.** Cool URIs refutes the
estate's implicit convention, which derives a prefix from the FILE that holds
the row. `REG-37` is blessed to merge the three files into one register; on
the day it lands, a prefix naming a file names nothing. Addendum 412 already
committed the milder form by repairing an ambiguity with a FILE PATH. So the
prefix here names an **issuing space**, never a file or a location, and a
space outlives the file it currently lives in. ARK supplies the rest: prefix
for authority, opaque local part, never reassigned.

**THE COMPETING DESIGN, BREAK-TESTED AND REJECTED.** The obvious alternative
is `REG-37`'s endpoint — merge to one register, one global counter, no
namespaces. It fails on its own terms: a merge must renumber the colliding
tokens, and every one of them is cited by dated addenda in an append-only
ledger that may not be rewritten. Renumbering therefore either silently
changes what a historical citation resolves to, which is the reassignment
RFC 8141 prohibits, or it requires a permanent legacy-to-new map, which is a
namespace under another name. **The global counter does not remove the
namespace; it hides it in a migration table.** Keeping the ids and declaring
the spaces is forced, not preferred. Nothing here pre-empts `REG-37`: after a
merge the one register still issues under prefixes, and the prefixes still
disambiguate every historical citation.

HOME: `governance/`
---------------------
Beside `ruling_register.py`, which already carries the estate's namespaced-id
precedent — `RULING_ID = re.compile(r"^R-[A-Z]{2,4}-\d+$")`. Build-order ids
follow the same shape and always did; what was missing is the declaration of
which prefixes exist and the check that two spaces have not issued one token.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Iterable, Optional


class SpaceStatus(Enum):
    """Whether a space may still issue new ids.

    A CLOSED space is not a dead one — its ids stay resolvable forever. It is
    a space no longer accepting issuances, so a new local part appearing in it
    is a defect rather than a row.
    """

    OPEN = "OPEN"
    CLOSED = "CLOSED"


class IssuanceState(Enum):
    """ACTIVE or STRUCK — and STRUCK is still ISSUED.

    RFC 8141 Section 5: a name is *"never reassigned to a different
    resource"*. The estate's own evidence for why this matters is the struck
    `38` row, whose whole content is the record of a token that was reused.
    """

    ACTIVE = "ACTIVE"
    STRUCK = "STRUCK"


@dataclass(frozen=True)
class Namespace:
    """A declared id space. The prefix names the AUTHORITY, never a file.

    `authority` answers "who may issue into this?" — the question RFC 8141
    Section 5.1 puts on a namespace manager. `note` carries why the space
    exists, so a reader is never left inferring it from the prefix's letters,
    which is the inference Cool URIs warns goes stale.
    """

    prefix: str
    title: str
    authority: str
    status: SpaceStatus
    note: str


#: THE DECLARED SPACES. Adding one is a deliberate act; a prefix, once here,
#: is never reassigned to a different space even if its space is retired.
#:
#: Provenance of every row (R1): each prefix below is **derived from the
#: register as it stands**, not chosen. REG / CP / HC / M14 / GOV are the
#: prefixes the live `Seq` table already issues. LEG and RET are declared
#: here for spaces that issue bare integers and have never named themselves —
#: they are a way to READ those files, and no row in either file is renamed.
NAMESPACES: tuple[Namespace, ...] = (
    Namespace(
        prefix="REG",
        title="Register and process items",
        authority="engineering, via the live register",
        status=SpaceStatus.OPEN,
        note="The 35-37 and 40 series: how the register itself is kept. "
             "Derived from the live table, which already issues REG-35a "
             "through REG-40.",
    ),
    Namespace(
        prefix="CP",
        title="Cost-and-paper build items",
        authority="engineering, via the live register",
        status=SpaceStatus.OPEN,
        note="Both the named rows (CP-SESSION, CP-XRP) and the historical "
             "bare items 31-34 of the cost-and-paper build order.",
    ),
    Namespace(
        prefix="HC",
        title="Health-checker items",
        authority="engineering, via the live register",
        status=SpaceStatus.OPEN,
        note="The 39 and 41 series plus the named rows HC-CAP and HC-DQ-*.",
    ),
    Namespace(
        prefix="M14",
        title="Milestone-14 items",
        authority="engineering, via the live register",
        status=SpaceStatus.OPEN,
        note="Issued both by the live table and by m14-stage1-items.md, "
             "which is where M14-38 is stated at length.",
    ),
    Namespace(
        prefix="GOV",
        title="Governance questions and ratifications",
        authority="Hussain; engineering may raise but never resolve",
        status=SpaceStatus.OPEN,
        note="The X group. CLAUDE.md's standing rule applies: where the plan "
             "flags a governance call, implement the default and surface it.",
    ),
    Namespace(
        prefix="CR",
        title="Creation-loop fault folds",
        authority="engineering, via the live register",
        status=SpaceStatus.OPEN,
        note="The register rows the fault log's clusters become — one row per "
             "MECHANISM (the Where cell's owner module plus the gap the rows "
             "name), issued under Seq L01, L02, ... by the fold sessions of "
             "2026-10-05 onward (vault 05-build/fault-build-order.md is the "
             "method's VIEW). Every CL id a row carries is mapped to it in "
             "CL_DISPOSITION below, pinned both ways by "
             "tests/test_one_register.py.",
    ),
    Namespace(
        prefix="CL",
        title="The fault log's own ids",
        authority="the fault log table; faults are logged there, work is "
                  "registered in the Seq table",
        status=SpaceStatus.OPEN,
        note="The `Open items in the creation loop` table at the END of "
             "open-items.md — 89 rows on 2026-10-05, every id written "
             "qualified and bold (**CL-01**). OPEN because faults keep being "
             "logged (CL-90 will come); it issues FAULT ids and never work, "
             "which is why its site is declared separately from the live "
             "register's and why a CL id resolves to a register row only "
             "through CL_DISPOSITION.",
    ),
    Namespace(
        prefix="CPB",
        title="Cost-and-paper build order, its own numbering",
        authority="closed — new rows go to the live register, namespaced",
        status=SpaceStatus.CLOSED,
        note="Items 1-39 and their sub-items in "
             "cost-and-paper-build-order.md: 31-39 by section heading, "
             "1-30 by the four readiness tables, 32a-32d and 33a-33e by "
             "their parent's own table. **WRITTEN INTO THE VAULT FILE "
             "2026-09-26, unlike LEG and RET** — those two are a statement "
             "about how to read a file, while this file's ids are now "
             "qualified at source, so its bare census is empty. It is "
             "distinct from CP: CP "
             "is the live register's cost-and-paper WORKSTREAM prefix, and "
             "CPB is one file's historical numbering, which the live "
             "register split across REG, HC, GOV and CP by subject. "
             "**Declared rather than derived, because deriving it was "
             "measured wrong:** the derivation resolved this file's item 35 "
             "(the routing item) to legacy #35, a different item, since the "
             "live register issues REG-35a..e and never a bare REG-35. That "
             "is the REG-35c defect reproduced by the tool built to catch "
             "it, and it is why `candidates_for` below never collapses to "
             "one answer.",
    ),
    Namespace(
        prefix="LEG",
        title="The original numbered register (legacy)",
        authority="closed — no new rows",
        status=SpaceStatus.CLOSED,
        note="open-items.md's bare-integer table. DECLARED HERE, NOT IN THE "
             "VAULT: this prefix is how to read those rows, not a rename of "
             "them. 18 rows remain, pending the governance-owned audit "
             "(GOV-AUDIT).",
    ),
    Namespace(
        prefix="RET",
        title="Retired rows",
        authority="closed — retirement is an append to retired-items.md",
        status=SpaceStatus.CLOSED,
        note="Bare integers in retired-items.md. Same space as LEG "
             "historically; kept distinct because a retired id and a live id "
             "must not both answer to one token.",
    ),
)

NAMESPACE_BY_PREFIX = {n.prefix: n for n in NAMESPACES}

#: A qualified id: PREFIX-local. The shape matches `ruling_register.py`'s
#: `R-[A-Z]{2,4}-\d+` family deliberately — one convention, not two.
QUALIFIED = re.compile(r"^(REG|CPB|CP|HC|M14|GOV|LEG|RET|CR|CL)-(.+)$")

#: A bare local part as the registers actually write them: 38, 35a, 39f.
BARE_LOCAL = re.compile(r"^\d{1,3}[a-z]?$")


class RowShapeUnknown(Exception):
    """A row whose width differs from its header's: no cell can be located.

    L08 `CR-ROW-SHAPE` (fault CL-107). Raised by `Issuance.cell` rather than
    returning a value from a shifted index. The sibling of
    `RegisterShapeChanged` one level down: that one says the TABLE is not the
    shape declared, this one says a ROW is not.
    """


class RegisterShapeChanged(RuntimeError):
    """A declared issuance site no longer parses.

    Raised rather than returning nothing. A silent empty parse reports zero
    collisions, which reads exactly like a clean register.
    """


@dataclass(frozen=True)
class Site:
    """A declared place where one register issues ids.

    **The header is declared in full and matched exactly.** That is what
    separates an issuance from a citation, and it cannot be done by shape
    alone: `cost-and-paper-build-order.md` carries four tables headed `#`
    whose first column holds CITATIONS of build items, and a fifth headed `#`
    whose rows are defect ordinals running 1-14 — a third space again. A
    heuristic over "a column called #" reads all three as issuances, which is
    how the first measurement of this gap over-counted.
    """

    register: str
    kind: str                       # "table" | "heading"
    header: Optional[tuple]         # exact cells, for a table site
    id_column: int                  # 0-based, for a table site
    heading_pattern: Optional[str]  # for a heading site
    default_prefix: Optional[str]   # where a BARE local part belongs
    closed: bool                    # may this site still issue new ids?
    what: str                       # what this site issues, in words

    @property
    def key(self) -> str:
        return f"{self.register}::{self.what[:40]}"


#: A HEADING ISSUES AN ITEM; A HEADING THAT CITES ONE DOES NOT.
#:
#: Both clauses below were added after the first measurement over-counted, and
#: each names the case that forced it:
#:
#:   * `\bitem\s` and not `\bitems?\s` — `## FIRST — items 35 AND 36 go above
#:     everything` is an argument ABOUT two items, not the section that issues
#:     either. It read as a second issuance of 35.
#:   * `^##\s` and not `^#{2,4}\s` — `#### DATED REVERSAL ... item 37's
#:     RECOMMENDATION IS WRONG` is a dated note inside item 37's own section.
#:     It read as a second issuance of 37.
#:   * `(?!')` — the possessive in that same heading.
#:
#: **Neither clause was tuned to turn a check green.** Both correct a parser
#: that read a citation as an issuance, which is a defect in the measurement;
#: the collisions the corrected parser reports are MORE, not fewer.
#: **THE OPTIONAL `CPB-` IS WHY ADDENDUM 429 WAS REVERTED RATHER THAN
#: FINISHED.** That transformation qualified the headings while these two
#: patterns still required a bare number, so the parser silently stopped
#: seeing the ids at all — the silent-empty failure this module's own
#: docstring refuses. A qualified heading and a bare one must resolve to the
#: SAME item, because that is what a prefix does: it qualifies an id, it
#: never reassigns it (RFC 8141 Section 5).
#: **The prefix is INSIDE the capture group, and that is not cosmetic.** With
#: it outside, `_qualify` received a bare number from a heading that was
#: already qualified, so `qualified_at_source` read False and the bare census
#: still counted it — the file would have been fully namespaced and the
#: ratchet would have reported no progress at all. Caught by running the
#: index after qualifying, not by reading the patch.
ITEM_HEADING = r"^##\s.*?\bitem\s+((?:CPB-)?\d{1,3}[a-z]?)\b(?!')"

#: A sub-item heading states its own id first: `### 35a. THE BUILDABLE PART`.
SUBITEM_HEADING = r"^#{3,4}\s+((?:CPB-)?\d{1,3}[a-z])\.\s"

#: THE DECLARED ISSUANCE SITES — RFC 8141 Section 5's third property, which
#: the estate did not have: "clear definitions for the syntax of names ...
#: and for the process of assigning or creating them."
#:
#: Every header below was read off the file on 2026-09-25 and is asserted, not
#: guessed: a site whose header is absent raises `RegisterShapeChanged`.
#: The fault log's exact header, read off the file 2026-10-05 (ten cells).
FAULT_LOG_HEADER = ("ID", "Fault", "Where", "What happens today",
                    "Evidence (measured / quoted)", "Why it matters", "Owner",
                    "Needs a ruling", "Register row", "Status")

ISSUANCE_SITES: tuple[Site, ...] = (
    Site(
        register="open-items.md",
        kind="table",
        # `Order` added 2026-10-02 and re-read off the file, per the
        # `RegisterShapeChanged` guard's own instruction. It is the COMPOUNDING
        # BUILD ORDER, GENERATED by `tools/register_order.py` and never
        # hand-edited: `DONE` for a settled row, an integer for a live one.
        #
        # **`id_column` moved 1 -> 2 with it.** `Order` sits immediately after
        # `Seq`, so `id` shifted right; leaving the index at 1 would have this
        # tool read ORDER NUMBERS as ids, which is a worse failure than the
        # raise that caught the change.
        header=("Seq", "Order", "id", "Item", "Owner", "Status", "Blocked on",
                "Tier", "Workstream", "Milestone", "Pinned by", "Verified by",
                "Source"),
        id_column=2,
        heading_pattern=None,
        default_prefix=None,        # this table issues QUALIFIED ids only
        closed=False,
        what="the live register — the only table that governs",
    ),
    Site(
        register="open-items.md",
        kind="table",
        header=("#", "Item", "Owner", "Blocks / target", "Status"),
        id_column=0,
        heading_pattern=None,
        default_prefix="LEG",
        closed=True,
        what="the legacy bare-integer register, below the history line",
    ),
    Site(
        register="open-items.md",
        kind="table",
        header=("id", "Item", "Owner", "Status", "Blocked on", "Readiness",
                "Workstream", "Milestone", "Pinned by", "Verified by",
                "Source"),
        id_column=0,
        heading_pattern=None,
        default_prefix=None,
        closed=True,
        what="the superseded namespaced table — it holds the STRUCK 38 row, "
             "which is the estate's own record of a reused token",
    ),
    Site(
        register="retired-items.md",
        kind="table",
        header=("#", "Item", "Owner", "Blocks / target", "Status"),
        id_column=0,
        heading_pattern=None,
        default_prefix="RET",
        closed=True,
        what="retired rows, four tables of one schema",
    ),
    Site(
        register="cost-and-paper-build-order.md",
        kind="heading",
        header=None,
        id_column=-1,
        heading_pattern=ITEM_HEADING,
        default_prefix="CPB",
        closed=True,
        what="build items, issued by their own section headings",
    ),
    Site(
        register="cost-and-paper-build-order.md",
        kind="heading",
        header=None,
        id_column=-1,
        heading_pattern=SUBITEM_HEADING,
        default_prefix="CPB",
        closed=True,
        what="build sub-items (35a, 39f), issued by sub-section headings",
    ),
    Site(
        register="cost-and-paper-build-order.md",
        kind="table",
        header=("#", "Step", "State", "Why this order"),
        id_column=0,
        heading_pattern=None,
        default_prefix="CPB",
        closed=True,
        what="ordered sub-steps issued inside a parent item's own table "
             "(32a-32d), which have no heading of their own",
    ),
    # ------------------------------------------------------------------
    # THE FOUR READINESS TABLES — declared 2026-09-26, and their absence
    # was the whole of the REG-35c defect still being LIVE.
    #
    # Only items 31-39 carry section headings, so before these five sites
    # the index could see **nine** build items and NOTHING ELSE from this
    # file. Measured the same day: `--check 10` returned only `RET-10`
    # (retired-items.md's F3-4 gate-evidence row), `--check 16` only
    # `LEG-16`, `--check 28` only `LEG-28`. **A reader resolving "item 28"
    # got a confident wrong answer from a different register** — which is
    # the defect this module was built to end, surviving in the range the
    # module could not see.
    #
    # THE FOUR TABLES ARE ONE SPACE, AND IT IS `CPB`, NOT A NEW PREFIX.
    # Their tokens were minted twice historically — addendum 363 heads
    # steps 1-9 `### BUILD STEPS, in order`, while 10 and 16-30 are the
    # original queue's items — and **the file itself already conflates
    # them**: defect 3 reads "Closed by items 8-10", a range spanning
    # both mintings. Splitting them now would be a session deciding which
    # addendum owns each token, which is re-adjudication, not parsing. So
    # they are qualified under the one prefix the file already has, and
    # the conflation is recorded rather than resolved.
    Site(
        register="cost-and-paper-build-order.md",
        kind="table",
        header=("#", "Build", "Pinned by", "From"),
        id_column=0,
        heading_pattern=None,
        default_prefix="CPB",
        closed=True,
        what="READY NOW — items startable with no ruling and no login",
    ),
    Site(
        register="cost-and-paper-build-order.md",
        kind="table",
        header=("#", "Build", "Waiting on", "From"),
        id_column=0,
        heading_pattern=None,
        default_prefix="CPB",
        closed=True,
        what="items blocked on a named ruling",
    ),
    Site(
        register="cost-and-paper-build-order.md",
        kind="table",
        header=("#", "Build", "What the login unlocks", "From"),
        id_column=0,
        heading_pattern=None,
        default_prefix="CPB",
        closed=True,
        what="items blocked on the broker gateway login",
    ),
    Site(
        register="cost-and-paper-build-order.md",
        kind="table",
        header=("#", "Build", "Why it is blocked", "From"),
        id_column=0,
        heading_pattern=None,
        default_prefix="CPB",
        closed=True,
        what="items blocked on a re-scoring stage",
    ),
    Site(
        register="cost-and-paper-build-order.md",
        kind="table",
        header=("Step", "Cross", "From", "To", "Grade", "Why this order"),
        id_column=0,
        heading_pattern=None,
        default_prefix="CPB",
        closed=True,
        what="the fx sub-items 33a-33e, one cross per step",
    ),
    Site(
        register="m14-stage1-items.md",
        kind="heading",
        header=None,
        id_column=-1,
        heading_pattern=ITEM_HEADING,
        default_prefix="M14",
        closed=True,
        what="the environment-authority item, stated at length here and "
             "carried as a row in the live register",
    ),
    # ------------------------------------------------------------------
    # THE FAULT LOG — declared 2026-10-05 by the first fold session, and
    # APPENDED LAST deliberately: `tests/test_register_schema_conformance.py`
    # and `tests/test_one_register.py` key on `ISSUANCE_SITES[0]` as the live
    # register. It issues FAULT ids (CL-nn), never work: the table's own
    # preamble says "THIS IS NOT A SECOND REGISTER ... no build order, no
    # resolutions, no plans". Before this declaration `--check CL-37` printed
    # NOTHING ISSUES IT, so a register row citing a fault cited nothing (the
    # items-33/34 failure mode, measured 2026-10-05 in the fold plan).
    # OPEN because faults keep being logged; which register row owns a fault
    # is CL_DISPOSITION's to say, never the Site's. `default_prefix=None`
    # like the live register's: every fault id is written QUALIFIED
    # (**CL-37**), so a bare `37` here would be recorded under `?` and
    # caught by `bare_issuances_at_open_sites` — a site with a default
    # prefix is a bare-issuing site and must be closed
    # (`tests/test_id_registry.py`), which this one is not.
    Site(
        register="open-items.md",
        kind="table",
        header=FAULT_LOG_HEADER,
        id_column=0,                # the parser strips the bold
        heading_pattern=None,
        default_prefix=None,        # qualified ids only, as the live register
        closed=False,
        what="the fault log — issues fault ids, never work",
    ),
)

FAULT_LOG_SITE = ISSUANCE_SITES[-1]

SITE_BY_KEY = {s.key: s for s in ISSUANCE_SITES}

#: **TABLES THAT LOOK LIKE ISSUANCE SITES AND ARE NOT.** Declared so that a
#: future session extending `ISSUANCE_SITES` has to read the reason first,
#: rather than adding the two tables whose `#` column holds LOCAL ORDINALS in
#: their own sequence. Reading them would issue a `CPB-1` that is the relook's
#: first pin and a second `CPB-1` that is a disposition — two more meanings
#: for a token that already has too many.
#:
#: The proof they are ordinals and not ids is inside the second one: its
#: disposition 1 cites *"build item 10"*, so the row numbered 1 and the item
#: numbered 10 are in different spaces in the same cell.
NOT_ISSUANCE_TABLES: tuple[tuple, ...] = (
    ("#", "Pin", "Why"),                        # item CPB-31's eight pins
    ("#", "Defect", "Disposition", "From"),     # the fourteen dispositions
    ("Kind", "n", "What re-scoring it requires", "Who can score it"),
)

#: A `CPB` id's disposition: the register row that now owns it, or one of the
#: three literals below. **EVERY ACTIVE `CPB` ID MUST APPEAR HERE**, and any
#: register id named must resolve to a live row — asserted by
#: `tests/test_one_register.py`.
#:
#: WHY A MAP AND NOT A PREFIX RULE
#: ================================
#: `test_the_register_is_the_only_file_carrying_live_rows` filters strays to
#: prefixes whose space is OPEN. `CPB` is CLOSED, **so the build order could
#: hold every one of its live items outside the register and that test would
#: pass** — measured 2026-09-26, it held 26 of them. That is the fourth state
#: the test's own docstring says would reopen `REG-37`, in the one shape the
#: test could not see.
#:
#: A prefix rule cannot close it either way round: forbidding live ids in a
#: CLOSED space would flag all 47 of these, and `CPB-35` is not `REG-35` —
#: the live register issues `REG-35a..e` and never a bare `REG-35`, which is
#: the derivation this module already records as measured WRONG. The mapping
#: is the only thing that can be right, because the split was BY SUBJECT and
#: subject is not derivable from a number.
#:
#: WHAT THIS DOES THAT THE PIN DOES NOT REQUIRE
#: ==============================================
#: It makes the FOLD auditable in both directions: a build-order item with no
#: register row is caught, and a mapping pointing at a row that was later
#: renamed or retired is caught too. Neither is visible from either file.
FOLDED_HERE = "HISTORY"     #: a parent whose sub-items carry the work
FOLDED_STRUCK = "STRUCK"    #: struck in the build order; no row is owed
FOLDED_DONE = "DONE"        #: built and verified; the DONE index owns it

CPB_DISPOSITION: dict = {
    # the cost surface, addendum 363's steps, folded as a dependency chain
    "1–7": "CP-FEE-ADAPTERS CP-COST-CONFIG CP-FEE-STATE CP-SURFACE",
    "8–9": "CP-FABRIC-COST",
    "8–10": FOLDED_STRUCK,          # R6 closed; the live half moved to 8–9
    "10": "CP-PAPER-SIG",
    # the readiness remainder
    "16": "CP-ENV-DOTENV",
    "20": "CP-IBKR-QUOTE",          # already in the register, pre-fold
    "20b": "CP-FX-IDENTITY",
    "21": "CP-QUOTE-SIZE",
    "24": "CP-IMPACT-MEASURED",
    "25": "CP-BAND",
    "26": "CP-KRAKEN-TIER",
    "27": "CP-POSTONLY",
    "28": "CP-ASSET-CLASS",
    "29": "CP-PENDING-EXPIRY",
    "30": "CP-IMPACT-IMPORT",
    "31": "CP-RELOOK",
    # intraday
    "32": FOLDED_HERE,
    "32a": FOLDED_DONE,             # commit 9b0f0a2, addendum 383
    "32b": "M14-32b",
    "32c": "M14-32c",
    "32d": "CP-PROBE",
    # the fx re-registration
    "33": FOLDED_HERE,
    "33a": "CP-FX-MXNZAR",
    "33b": "CP-FX-CHFZAR",
    "33c": "CP-FX-CHFSGD",
    "33d": "CP-FX-CLASSCOST",
    "33e": "CP-FX-JUDGE",
    "34": "CP-RESCORE",
    # the process items, folded before this pass
    "35": FOLDED_HERE,
    "35a": "REG-35a",
    "35b": "REG-35b",
    "35c": "REG-35c",
    "35d": "REG-35d",
    "35e": "REG-35e",
    "36": FOLDED_HERE,
    "36a": "REG-36a",
    "36b": "REG-36b",
    "37": "REG-37",
    "37a": FOLDED_HERE,             # the routing collision, argued under 37
    "37b": "GOV-37b",
    "37c": "REG-37c",
    "38": "M14-38",                 # struck here, MOVED OUT as wrong register
    "39": FOLDED_HERE,
    "39a": "HC-39a",
    "39b": "HC-39b",
    "39c": "HC-39c",
    "39d": "HC-39d",
    "39e": "HC-39e",
    "39f": "HC-39f",
}

#: A `CL` (fault-log) id's disposition: the register row that carries the
#: work, or a literal. **EVERY ACTIVE `CL` ID THAT HAS BEEN FOLDED MUST APPEAR
#: HERE**, and any register id named must resolve to a live row — asserted by
#: `tests/test_one_register.py`. A fault not yet folded is ABSENT here and
#: that absence is the fold programme's remaining work, listed by
#: `tools/id_namespace.py --check CL-nn` as "logged, not yet folded" rather
#: than failed: the CPB fold mapped a CLOSED file in one act; this fold
#: proceeds one mechanism cluster per session (vault
#: 05-build/fault-build-order.md), so the ratchet is "the unfolded set may
#: only SHRINK" (`UNFOLDED_CL_BASELINE` in the test), not "must be empty".
#:
#: FOLDED_DONE here means built and verified with no register row owed —
#: CL-89's alerts layer, closed from the outbox's first delivered digest.
CL_DISPOSITION: dict = {
    # F12 ENSEMBLE-STATION (2026-10-20, session prod-2f, addendum 843; RULED
    # by Hussain in addendum 814): the station trades one averaged position
    # (CL-326), the creation judge judges it with the merge at 0.95 on the
    # development span (CL-51), and the ensemble arm reads it at registered
    # costs (CL-45)
    "45": "CR-ENSEMBLE-STATION",
    "51": "CR-ENSEMBLE-STATION",
    "326": "CR-ENSEMBLE-STATION",
    # F102 FORWARD-AVERAGED-TRADING (prod-2f, 2026-10-22): the forward stage
    # trades the station's averaged position (CL-348) - row L81, addendum 848.
    "348": "CR-FORWARD-AVERAGED-TRADING",
    # F14 VENDOR-FETCH-AND-TIME (prod-49, 2026-10-19): the fetch memory (CL-66),
    # the session-aware floor (CL-16), origin time and the ruled calendars
    # (CL-72), the aux producers (CL-10, CL-214) - row L75.
    "10": "CR-VENDOR-FETCH-AND-TIME",
    "16": "CR-VENDOR-FETCH-AND-TIME",
    "66": "CR-VENDOR-FETCH-AND-TIME",
    "72": "CR-VENDOR-FETCH-AND-TIME",
    "214": "CR-VENDOR-FETCH-AND-TIME",
    # F14 #2 FX ALIGNED CANDLE (prod-49, 2026-10-19): the estate's own FX daily
    # candle at the ruled 17:00 New York cutoff, and the vendor's clock read
    # from its own minutes (CL-327) - row L77.
    "327": "CR-FX-ALIGNED-CANDLE",
    # L28 — F01: the four built-and-never-called overfitting validators, wired
    # onto every judged row in SHADOW (addendum 639). Two of the five rows'
    # absence claims were FALSE (CL-28 has one caller, itself unwired; CL-29's
    # planted-leak gate exists and has been reporting weekly that the judge is
    # blind to the leak), and **CL-29 is NOT CLOSED by this fold** — PBO is
    # structurally blind to a holdout leak and the reading that is not
    # (the timing permutation, +1.326 sd) is measured on synthetic worlds
    # only. CL-29 stays here because the cluster is its record; its row says
    # NOT CLOSED in its own words and names what remains.
    "25": "CR-SELECTION-SHADOW",
    "26": "CR-SELECTION-SHADOW",
    "27": "CR-SELECTION-SHADOW",
    "28": "CR-SELECTION-SHADOW",
    "29": "CR-SELECTION-SHADOW",
    # L13 — the creation sweep's two stages, extracted and proved a
    # no-op in both modes (addendum 618)
    "19": "CR-SWEEP-STAGES",
    # L01 — the pilot's trade unit (addendum 580)
    "37": "CR-PILOT-TRADE-UNIT",
    "38": "CR-PILOT-TRADE-UNIT",
    # L02 — the point-in-time replay path and its two double-checks (addendum 581)
    "57": "CR-PIT-REPLAY",
    "58": "CR-PIT-REPLAY",
    "59": "CR-PIT-REPLAY",
    # F199 (2026-11-18, A1): CL-851 the stepping view, the same mechanism as L02 (5842831b; ledger addendum 1325;
    # vault 4633b4b2)
    "851": "CR-PIT-REPLAY",
    # L03 — one owner for §46.9's boundary and the stage contracts (addendum 584)
    "95": "CR-BOUNDARY-OWNER",
    "96": "CR-BOUNDARY-OWNER",
    # L04 — the in-progress bar: completeness declared at the fetch (addendum 588)
    "62": "CR-BARCLOSE-OWNER",
    "83": "CR-BARCLOSE-OWNER",
    # L05 — a door record states the comparison that produced it (addendum 589)
    "36": "CR-DOOR-SELF-STATING",
    "79": "CR-DOOR-SELF-STATING",
    # L06 — the series cache's pair, written under one lock (addendum 591)
    "61": "CR-CACHE-PAIR-WRITE",
    # L07 — the spawn's frozen provenance says what produced it (addendum 595)
    "80": "CR-SPAWN-PROVENANCE",
    "81": "CR-SPAWN-PROVENANCE",
    # the station-1 control: built (addenda 550, 564, 568, 569), closed 2026-10-05
    "89": FOLDED_DONE,
    # concurrent appends tear and lose rows (addendum 582's break test)
    "100": "HC-APPEND-ATOMIC",
    # the checker's unvetted component list (2026-10-05)
    "104": "HC-COMPONENT-VET",
    # the sitting cannot see self-resolutions (addendum 593): routing is the owner's
    "105": "GOV-DELEGATION-INTERVAL",
    # constants claiming values their cited owners do not state; R-EST-9 names two rulings (addendum 594)
    "106": "HC-ARCH-DRIFT",
    # L08 - a register row with an extra delimiter is read with its columns
    # shifted; logged by the fold's own station 2 being misled by it (addendum 599)
    "107": "CR-ROW-SHAPE",
    # three of the checker's own detectors raise false alarms (blind reads, addendum 598)
    "108": "HC-DETECTOR-REPAIR",
    "109": "HC-DETECTOR-REPAIR",
    "110": "HC-DETECTOR-REPAIR",
    # L09 — the screening CORE: the statistics a screen is made of, ONCE.
    # Measured 23 implementations of 11 concepts across three proof harnesses
    # and ZERO in the estate, of which only 1 of the 8 duplicated concepts is
    # behaviourally identical. CL-22 is the live mean comparison; CL-76 is the
    # module that replaces it. **CL-76's own row is in `MISSHAPED_ROWS` and
    # carries no "folded as" note** — it cannot be written safely and L08
    # refused mechanical repair on principle, so THIS MAP is the record of its
    # fold, which is what `tests/test_one_register.py` reads anyway.
    "22": "CR-SCREEN-CORE",
    "76": "CR-SCREEN-CORE",
    # I59 — the freeze path is written, honoured and observed by nothing.
    # Raised by Hussain in the 2026-10-06 sitting on `R-7`: "if a certain part
    # of the estate gets frozen i want the health checker to cleanly highlight
    # it", then "do we have the checker checking if a loop is frozen". Folded
    # onto `I59` rather than given its own row, because `I59` already owns the
    # same shape — the estate found something and did not tell the owner.
    "114": "HC-ZERO-TOLERANCE-RAISE",
    "115": "CR-GOV-CITED-RULINGS",   # F25, addendum 629
    # L10 / F21 — the governance tools' readings (addendum 612): a done-claim
    # read from prose, a reverted commit credited, a synthesised ledger
    # staged, three rulings unregistered. Each repairs a CHECK (R3).
    "12": "CR-GOV-READINGS",
    "101": "CR-GOV-READINGS",
    "103": "CR-GOV-READINGS",
    "111": "CR-GOV-READINGS",
    # CL-93 attaches to the row that already owns it (station 2's rule): the
    # age receipt is I52's, and X24 ratified the cap it waited on.
    "93": "HC-GOV-INTERVAL",
    # L11 — who reads the agent's work is Hussain's (R-F21-1 provisional).
    "94": "CR-INDEPENDENT-READER",
    # L12 / F16 — forward evidence read a loop cycle as a bar (CL-08) and a
    # stopped engine as a quiet strategy (CL-63); one reduction, one exposure
    # vocabulary, and the live lifecycle's unfilled-entry transition (addendum 613).
    "08": "CR-FORWARD-EXPOSURE",
    "63": "CR-FORWARD-EXPOSURE",
    # CL-480 (2026-11-02, session prod-e0, F16; RULED by Hussain, R-CL480-1
    # addendum 1021 and R-CL480-2 addendum 1023, built under addendum 1025):
    # the forward stage records what each holder leg first consumed and reads
    # every holder against today's cache in shadow (`holder_restatement`),
    # never re-judged; T0's window is CL-490, a ruling.
    "480": "CR-FORWARD-EXPOSURE",
    # CL-501 (2026-11-03, session prod-c5, F16#3, ledger addendum 1051): a
    # judgement day that held several vintages is an AMBIGUOUS anchor; the
    # restatement reading names every candidate and gives a history verdict
    # only where they agree (`holder_restatement.anchor_for` / `history_change`).
    "501": "CR-FORWARD-EXPOSURE",
    # F16 (2026-11-04, prod-49, addendum 1067): the paper twin's sub-day fill is timed in
    # seconds from the judge's delay, and every trade row names its decision bar
    "523": "CR-FORWARD-EXPOSURE",
    "525": "CR-FORWARD-EXPOSURE",
    # F16 (2026-11-04, prod-49, note under addendum 1067): a period's exposure word is read
    # across its cycles, and its score stays the last row's
    "545": "CR-FORWARD-EXPOSURE",
    # CL-490 (2026-11-03, session prod-c5, F16#3; RULED by Hussain as
    # R-CL490-1 addendum 1029 and R-CL490-2 addendum 1052; built under ledger
    # addendum 1053): T0's parity verdict covers every recorded signal, its
    # print domain (5 bp of price) declared and named on every row.
    "490": "CR-FORWARD-EXPOSURE",
    # CL-116 attaches to L12, the row that named it as open work (a): the
    # order-race classifier, fixed as its own CHECK-repair act (addendum 625).
    "116": "CR-FORWARD-EXPOSURE",
    # L17 / F18 — estate-wide statistical policy (addendum 614): MinTRL read in
    # its invariant (calendar) unit with NEVER apart from SHORT (CL-15), and a
    # dated outlier policy written before the model, in shadow (CL-97).
    # CL-128 and CL-129 are LOGGED by this fold, not folded.
    "15": "CR-STAT-POLICY",
    "97": "CR-STAT-POLICY",
    # CL-129 attaches to L17, the row that named it as open work (c): the
    # reach census records its POSITIVE list and the tree digest it read, and
    # every reader (the protocol lens, component vetting, the K17 planter)
    # reads it through `reach.verified_reach` — trusted while the digest
    # matches, recomputed when not, never "reached" by absence. Fixed as its
    # own CHECK-repair act 2026-10-07 (F30; research/R-F30-lens-reach-stale.md).
    "129": "CR-STAT-POLICY",
    # L19 / F23 — the live order path: refusals classified and never resent,
    # every order event journaled write-ahead, the Kraken venue contract and
    # the picture repaired toward the venue, the venue's mode / clock /
    # dead-man, the precision gate's stopping coefficient; CL-64's triangle
    # run before the build (addendum 615). CL-120..122 are LOGGED, not folded.
    "64": "CR-LIVE-ORDER-PATH",
    "67": "CR-LIVE-ORDER-PATH",
    "68": "CR-LIVE-ORDER-PATH",
    "70": "CR-LIVE-ORDER-PATH",
    "71": "CR-LIVE-ORDER-PATH",
    "73": "CR-LIVE-ORDER-PATH",
    # L14 / F20 - a check must be able to answer its own question (addendum of
    # 2026-10-07): the weekly pool proof read a concurrent append as a leak
    # (CL-88), the checker's own questions were never asked whether they can
    # come out the other way (CL-20), and four batch-station questions read
    # GREEN on a file's existence (CL-119, open on L14). CL-84, CL-90/91 and
    # CL-92 attach to the rows that had already fixed them. CL-118 is logged,
    # not folded: a different mechanism (unseeded spawn ids).
    "20": "CR-CHECK-CAN-ANSWER",
    "88": "CR-CHECK-CAN-ANSWER",
    "119": "CR-CHECK-CAN-ANSWER",
    # CL-118 attaches to L14, the row that named it as open work (c): the
    # counterfactual re-judge names each spawn by its cell, never by a salted
    # hash and a pid, and hands its rows back in order - fixed as its own act
    # 2026-10-07 (F31; research/R-CL118-rejudge-spawn-ids.md).
    "118": "CR-CHECK-CAN-ANSWER",
    # CL-134, CL-118's sibling found by its grep, attaches to L14 the same way:
    # the decay gate and the remediation-authority sim seeded from the salted
    # builtin hash(); both now draw the same streams in every interpreter, and
    # `adaptive_apex/governance/salted_hash_scan.py` makes every builtin hash()
    # call carry a reason - fixed as its own act 2026-10-08 (F37;
    # research/R-CL134-salted-hash-seeds.md).
    "134": "CR-CHECK-CAN-ANSWER",
    # CL-136, found by CL-134's fix, attaches to L14 the same way: the decay
    # gate's shuffle-truth plant judged ONE shuffle against a 0.12 bar a correct
    # harness clears ~30% of the time; it is now K shuffles judged against the
    # closed-form Mann-Whitney null (`adaptive_apex/research/shuffle_control.py`),
    # and the row's own remedy, a calibrated one-shuffle bar, was refuted as blind
    # to a skipped shuffle - fixed as its own act 2026-10-08 (F39;
    # research/R-CL136-shuffle-plant-bar.md).
    "136": "CR-CHECK-CAN-ANSWER",
    "84": "HC-STALE-INPUT",
    "90": "HC-HARNESS-REPAIR",
    "91": "HC-HARNESS-REPAIR",
    "92": "HC-ARCH-DRIFT",
    # L18 / F11 — the regime modules re-measured from their own code; the
    # forecaster loses to climatology, its monitor gains a recording caller,
    # the nested station returns a record (addendum 616). CL-123 is LOGGED,
    # not folded; the station's call site is L21, blocked on F19.
    "04": "CR-REGIME-REACH",
    "05": "CR-REGIME-REACH",
    "52": "CR-REGIME-REACH",
    # L24 / F32 — the regime loops' lifecycle. Both loops had NEVER been under
    # the daemon manager (`git log -S` finds no commit for either name in it,
    # ever), so nothing ran them, nothing restarted them and nothing alarmed:
    # silent 36 and 42 days. Registering them in `daemon_manager.LOOPS` is the
    # alarm — `loop_alerts.daemon_liveness` iterates that one table and
    # `alerts/rules.daemons_down` raises P0 from it. Verified live: both now
    # RUNNING under the manager and a planted death raises two P0s.
    #
    # NOTE, and it supersedes the L18 clause above rather than editing it:
    # that comment reads "CL-123 is LOGGED, not folded", which was true when
    # the F11 fold wrote it earlier on 2026-10-07 and is no longer. Left
    # untouched because it is another session's line; this entry is the
    # record.
    "123": "CR-REGIME-LIFECYCLE",
    # CL-131 logged by the same cluster (addendum 626 §7), issued by the
    # F27 door, RULED by Hussain in session ("adopt it", addendum 633) and
    # built under this row (addendum 634): the two live call stores moved
    # under `data/` where the census already looks; the census was NOT
    # widened to `artifacts/`, which was the alternative he declined.
    "131": "CR-REGIME-LIFECYCLE",
    # L22 / F08 — the hunt BY SHAPE (addendum of 2026-10-07): CL-113's screen id
    # carries the RULE (one trial per rule, spelled once by
    # `edge_screen.screen_trial_id`); CL-77's hunt planned, run and closed per
    # phase with BHY over every look and draws sized to m (`shape_hunt`,
    # `look_ledger`, `shape_prior`); CL-21's finder as a module (`uu_finder`);
    # CL-34's proposer ledger (`mechanism_proposer`, budget PROVISIONAL — the
    # ruling is session 7d's sitting). CL-77's row is in MISSHAPED_ROWS and
    # carries no note: this map is the record of its fold, as for CL-76.
    "21": "CR-HUNT-BY-SHAPE",
    "34": "CR-HUNT-BY-SHAPE",
    "77": "CR-HUNT-BY-SHAPE",
    "113": "CR-HUNT-BY-SHAPE",
    # L23 / F28 — the live path's residue: a short entry is ADOPTED at what
    # filled on two identical reads, DUST below the venue's minimum, a re-read
    # only raises (CL-121, R-F28-1 provisional); one live runner per venue
    # account by a process-lifetime OS lock (CL-122, `runtime/account_lock.py`).
    "121": "CR-LIVE-PATH-RESIDUE",
    "122": "CR-LIVE-PATH-RESIDUE",
    # L25 / F27 — the fault log's INTAKE DOOR (CL-117): `tools/log_fault.py`
    # over `governance/fault_intake.py` validates a row against every reader of
    # the log, proposes clusters without picking one, issues the id INSIDE a
    # lock as max(issued + withdrawn) + 1, and writes the vault row, the
    # FAULT_CLASS entry and the cluster in one act. CL-124..127 are declared
    # WITHDRAWN there (`WITHDRAWN_FAULT_IDS`), never issued. CL-130..132 were
    # the first faults logged through it and are OPEN, in their own clusters.
    "117": "CR-FAULT-INTAKE",
    # F35 — the rulings sitting reads a fault row's `Needs a ruling` cell by its
    # STRUCTURE, not by `"YES" in needs.upper()` (CL-132): the lead word governs
    # (the door's convention), struck text is not the claim, a conditional is
    # WATCHED and never asked, an in-cell RULED retires only when the ledger
    # holds its addendum, and the evidence columns retire per column. Built on
    # CL-89's sitting, which is DONE, so no register row is owed
    # (research/R-CL132-sitting-ruling-route.md).
    "132": FOLDED_DONE,
    # F35 again — the sitting reads the LEDGER's RULINGS paragraph clause by
    # clause (CL-196): a leading "none" scopes over its own clause only
    # (ConText's rule), the whole paragraph is read, an enumerated raise is one
    # item per element, and the P1 RULING RAISED alert reads the same way.
    # Same done sitting, so no register row is owed (addendum 676,
    # research/R-CL196-ledger-raises.md).
    "196": FOLDED_DONE,
    # F35 a third time — a RULINGS cue before a colon governs every "; "-separated
    # item of its series (CL-231, the engineering half; the ruling half was
    # given 2026-10-14, "yes recreate"): 678's second question is its own
    # item (ADD-N.s2), a bracketed "; " stays inside its item, a clause named
    # as engineering's is NOT_HIS, a dash opens nothing. Same done sitting, so
    # no register row is owed (addendum 747,
    # research/R-CL231-series-scope.md).
    "231": FOLDED_DONE,
    # F35 a fourth time (2026-10-19, prod-07): the ledger's ruling and the
    # register's cell have ONE writer between them (CL-307, prod-f7's build of
    # addendum 782, closed here): the writer now commits a cell HEAD lacks even
    # when the working copy carries it, lands the vault commit through the
    # commit route, and reads a ruling recorded as a dated NOTE in one
    # structured shape; its first live run recorded the lagging cells. Same
    # done sitting, so no register row is owed
    # (research/R-CL313-ruling-anchor.md).
    "307": FOLDED_DONE,
    # F35, the same act — a ruling that names NO owner (a dated note under an
    # older addendum, or a RULINGS line naming a build and no row) is ANCHORED
    # by `ruling_record.anchors` to its row, ruling id, cluster, register row
    # or item, and the rest listed as RULED, OWNED BY NO ROW on the board and
    # the tickets tool until a dated note in the item form anchors each; the
    # door's draft for a new row is composed by the writer and refused until a
    # session fills the owner (CL-313). Same done sitting, so no register row
    # is owed (research/R-CL313-ruling-anchor.md).
    "313": FOLDED_DONE,
    # F74 (CL-239, session prod-f7, addendum 805) — every standing red now
    # has an OWNER by exact pytest node id (CL-317, CL-318, CL-320, CL-321,
    # CL-322, OPEN in F74, each naming its node so the F91 verifier reads it)
    # or is FIXED (the hash scan at f290a95, the decline pin at bb612fb, the
    # R-COV-18 record in addendum 805). No register row: an instance of the
    # verifier's rule, which F91 built.
    "239": FOLDED_DONE,
    # F74 — the scenario declines re-read against the eight modules arrived
    # since 2026-10-08, harvest NIL, VERIFIED_ON 2026-10-19 (bb612fb).
    "316": FOLDED_DONE,
    # F74 — R-COV-18's owed ledger record written (addendum 805) and the
    # register promoted to IN_FORCE on it; its trigger read reconciled with
    # the act's own note (R-F74-1; addendum 802 records its presentation)
    # and made checkable by a test.
    "319": FOLDED_DONE,
    # F74 — the stale-input scan sets aside, and names, a literal that is only a
    # WRITE target at its site (1847102); its one AMBER was a gate's fixture.
    "321": FOLDED_DONE,
    # F74 — R-F74-2, RULED by Hussain (addendum 808): P3.1 names CL-191 and
    # CL-305 is reclassed K17 -> K09; the K17 pin follows the CL-97 precedent.
    "318": FOLDED_DONE,
    # F74 — R-F74-4, RULED by Hussain (addendum 815): the cost-block loader
    # reconciles what it publishes against what it was given; a clash drop is
    # declared, a partial load is reported (1e09f73).
    "317": FOLDED_DONE,
    # F97 (CL-334, session prod-f7, addendum 817) — the scorecard workbook is
    # retired from the tester (RULED, addendum 810): T1 writes only its JSON
    # records, component 32 reads the forward lanes, a failing tester station
    # pages (R-F97-1), and the tester's in-place JSON rewrites are kill-safe
    # (R-F97-3, addendum 816). No register row: the retirement IS the fix.
    "334": FOLDED_DONE,
    # F98 / CL-336 (addendum 832): every in-place store write under the twelve
    # standing loops is written whole through durable_replace, and the census
    # (governance/store_write_census.py) pins it. No register row: the census
    # and the moved writers ARE the fix.
    "336": FOLDED_DONE,
    # F98 / CL-351 (addendum 847): the cache pair is never written in place -
    # a blocked publish defers through a redo journal the next reader or publish
    # finishes, a mixed pair is a miss, and the standing loops read the cache
    # with a share-delete opener (governance/cache_reader_census.py pins it).
    "351": FOLDED_DONE,
    # F98 / CL-438 (prod-49, 2026-10-29): the in-block ledger note writer
    # replaces the ledger by temp and rename inside the append lock, retries a
    # refused rename whole and never writes in place, and reads the write back.
    "438": FOLDED_DONE,
    # F74 — R-F74-3, RULED by Hussain (addendum 809): the availability reader
    # reads both writers' spellings, a plan refusal reads ENTITLEMENT, G01
    # re-affirmed on the 30-transient floor with a first-429 tripwire.
    "320": FOLDED_DONE,
    # F36 — the ledger stager names text that travels INSIDE an existing
    # addendum (a peer's dated note or struck correction), per block, beside
    # the new headings it already named (CL-133). Attaches to L10, the row
    # that built the stager; the proof is unchanged
    # (research/R-F36-stage-report-notes.md). CL-138 is LOGGED by this fold.
    "133": "CR-GOV-READINGS",
    # F41 — the shared heading grammar reads a heading whose NUMBER was
    # corrected in place (`## Addendum ~~315~~ 316`) as the replacing number,
    # so the ledger's second 316 is seen and ratcheted, not renumbered; any
    # other unreadable heading fails a gate (CL-138). Attaches to L10 beside
    # CL-133, whose real-history leg found it
    # (research/R-F41-struck-heading-parse.md).
    "138": "CR-GOV-READINGS",
    # F45 — the citation path test asks whether a cited file is one a clone
    # of the tree can carry (`citation_check.path_states`), not whether it
    # sits under a code root, so a tracked rulings-sitting script under
    # `artifacts/` resolves (CL-145); `resolve_code_path`, which the done
    # index credits by, is unchanged. Attaches to L10 beside CL-138, in the
    # same file (research/R-F45-citation-artifacts-path.md).
    "145": "CR-GOV-READINGS",
    # F44 — a correction carried in BOTH its forms (CL-144). The cause is
    # located by git, not by argument: a HEAD line re-spelled in place with no
    # strike read LOST to the stager, which was true, and was put back beside
    # its replacement (`bd78883`). The stager now REFUSES a merged correction,
    # read per block against HEAD and per run
    # (`adaptive_apex/governance/merged_correction.py`), and names a lost line
    # that was REPLACED so its refusal says strike, not restore; the nightly
    # records the same reading in SHADOW. Attaches to L10 beside CL-133 and
    # CL-138, the stager's other two (research/R-F44-ledger-correction-merged.md).
    "144": "CR-GOV-READINGS",
    # F51 — the generated `Order` column's writer changes the bytes of ONLY
    # the cells that move (CL-151): each line keeps its OWN ending, padding is
    # kept, nothing is written when nothing moves, and the write is proved,
    # taken under the fault door's lock and validated by a re-read. The row's
    # own remedy (`newline=""`) was REFUTED: `git checkout` writes the register
    # CRLF here, so it flipped every line the other way. Attaches to L10 with
    # the other register-tool repairs (research/R-CL151-register-order-eol.md).
    "151": "CR-GOV-READINGS",
    # F33 — ONE cross-asset panel (CL-130). The loop read a producer-less proxy
    # CSV whose units broke the estimator's own contract (DISLOCATION on 33.1%
    # of held-out days; `together` dead at 0.487..0.501). `PANEL-I1`, the
    # estimator's definition, is now contract-checked and produced under
    # `data/loop_state/`, its fit pinned; the CSV is retired and frozen
    # (`runtime/cross_asset_panel.py`, research/R-F33-cross-asset-panel.md).
    # CL-137 (the estimator's scales, F40) is LOGGED by this fold, not folded.
    "130": "CR-CROSS-ASSET-PANEL",
    # L30 - F40 `CROSS-ASSET-SCALES` (2026-10-08, session -86): CROSS-2 fits
    # the four logistic scales in each input's own Qn dispersion; the loop
    # keys its record on the estimator version. Its sibling, the same-day
    # rho_proxy, is LOGGED as CL-149 (F49), not folded.
    "137": "CR-CROSS-ASSET-SCALES",
    # L38 - F49 `SAME-DAY-RHO-PROXY` (2026-10-08, session -29): the loop reads
    # `PANEL-I2`, I1 with `rho_proxy` the MEAN of the same-day ratio over five
    # rows — chosen by a pre-registered rule on the fit span, the mean of
    # ratios over the ratio of sums MEASURED (8 of 8 worlds), DISLOCATION
    # flips 42 -> 18 held out. I2 is DERIVED from I1, which F33's and F40's
    # evidence still reads (research/R-F49-windowed-rho.md).
    "149": "CR-CROSS-ASSET-COMOVEMENT",
    # L29 - F24 `EVIDENCE-NOT-IN-THE-TREE` (addendum 640, and the dated note
    # under it: the Seq row is L29, not the L28 the block was composed with).
    # CL-60: three of the four cited measurements are now re-runnable with a
    # seed, an artifact and planted controls; the FOURTH was already done
    # (CL-57, `scripts/mc_pit_replay.py`), which is station 1's correction to
    # the row. CL-99: ONE of the three modules is wired - `series/provenance.py`
    # is reached through `series/cache_provenance.py` and the nightly receipt,
    # and the judge now reads the ruled family mechanism. The row stays here as
    # its own record: `hypothesis_registry.py` is an EXCLUSIVE file of F05 by
    # `tools/fold_clusters.py`'s own list, so wiring it would have taken
    # another cluster's ground, and the Seq row says so in its own words.
    "60": "CR-EVIDENCE-IN-TREE",
    "99": "CR-EVIDENCE-IN-TREE",
    # L32 - F01's REMAINDER (addendum 649, and the dated note under it: the
    # Seq row is L32, not the L31 the block was composed with — session -10
    # took L31 for `CR-TRUSTED-PREFIX` while 649 was being written, and the
    # apply script's own guard refused rather than overwrote it). The same
    # shape as addendum 640's L29/L28. CL-25..CL-29 were folded as L28
    # `CR-SELECTION-SHADOW`; these two were named OPEN there and are the
    # rest of the cluster. CL-140's two rulings were given by Hussain in
    # session on 2026-10-08 (addenda 642 and 643) and are now ENFORCED
    # rather than recorded: `research/holdout_discipline.py` makes the first
    # read the verdict of record, refuses to re-judge a pass at all, lets a
    # failed cell retry only past a MinTRL-sized block plus R-CL-17's
    # embargo measured between ADJACENT reads, counts an allowed retry as a
    # trial, and clamps a verdict to the record in one direction only.
    # Measured on the record: 2,261 of 5,461 judgements refused, the set of
    # passed CELLS unchanged at 15, the clamp moving nothing. CL-141 adds
    # the paper's own section 3.3 dominance over both comparison
    # distributions it names, leaving the mislabelled field and its pin
    # untouched. Logged, not fixed: CL-150 (F50) - nothing standing can act
    # on a pass the judge would have revoked, which is 643's own re-open
    # condition and Hussain's to rule.
    "140": "CR-HOLDOUT-DISCIPLINE",
    "141": "CR-HOLDOUT-DISCIPLINE",
    # F42 — a simulation's calibration constant is DERIVED from the measurement
    # of the book it simulates, in the statistic it consumes, and checked
    # (CL-139). The row's own remedy (rho 0.386-0.445, PR-matched to CL-18)
    # was refuted twice: CL-18 is one instrument's families, not the live book
    # (SCOPE), and a pooled series depends on the matrix only through its mean
    # pairwise rho (STATISTIC). The live book measures 0.051. Attaches to L29,
    # whose F24 measurement found it (`adaptive_apex/research/sim_calibration.py`,
    # research/R-F42-sim-calibration.md).
    "139": "CR-EVIDENCE-IN-TREE",
    # F43 — R-TB-4's trusted-prefix exclusion, ratified 2026-08-14, given its
    # CONSUMER at the loader the sweep actually uses (CL-142). Station 1 moved
    # the fix site: the row names `held_book.load_adjusted_series`, which
    # feeds g4's held book and the forward-regime weights and is NOT the
    # sweep's loader — that is `market_data.get_bars`. The exposure is 786
    # cache files rather than the row's 315, because the nightly census reads
    # only the two files the held book prefers and cannot see the intraday
    # cache at all (`adaptive_apex/series/trusted_series.py`,
    # research/R-CL142-trusted-prefix-at-the-sweep.md).
    "142": "CR-TRUSTED-PREFIX",
    # F47 — the held book reads the research series `t0_parity.SERIES_SPEC`
    # DECLARES for a registry instrument, through one resolver beside the
    # declaration (`t0_parity.research_symbol`, `held_book.
    # load_research_series`), and says per member which series it stands on
    # (CL-147). BH-ISUS-001 re-enters (3 -> 4 of 15); the forward-regime labels
    # had the same key defect and take the same resolver. The row's direction
    # claim was refuted: g4 RECORDS, and its change is candidate-dependent,
    # mean -0.016. The proxy's own fidelity is CL-164, logged, not folded
    # (research/R-CL147-held-book-series-key.md).
    "147": "CR-HELD-BOOK-SERIES",
    # F57 `ISUS-RESEARCH-PROXY` (2026-10-09, CL-164): `t0_parity.SERIES_SPEC`
    # now states its basis, its ROLE (SPY.US is the research object
    # BH-ISUS-001 was judged on, addendum 130) and the TRADE ROUTE it stands
    # in for (ISUS.LSE adjusted, GBX, account GBP); `testing/proxy_fidelity.py`
    # replays the real paper engine on both, in shadow, every tester cycle.
    # WHICH series T1 scores on is R-F57-1, HALT class 7, raised and not
    # taken (research/R-F57-isus-research-proxy.md).
    "164": "CR-ISUS-PROXY-FIDELITY",
    # F56 `DONE-CREDITED-TO-ANY-COMMIT` (2026-10-09, session -eb, CL-160):
    # `done_index` refuses credit for a claim naming a file NO commit has held
    # (five live rows read BUILT-AND-VERIFIED that way, four on the `346b10c`
    # WIP snapshot), prefers a same-day commit whose SUBJECT names the claim,
    # and records every credit's basis; TOUCH credits are listed, never
    # refused — a required link would refuse 56 of 160 real builds
    # (research/R-F56-done-credit.md).
    "160": "CR-DONE-CREDIT",
    # F02 `GATES-THAT-CANNOT-FAIL`, Seq L39 (2026-10-08). The four rulings of
    # addenda 621-623 BUILT exactly — g2 stamped a ranking score (CL-01);
    # seven doors with `drawdown_envelope` RETIRED, still computed, its
    # re-raise `R-CL-31` PENDING_TRIGGER (CL-02); the stale share in SHADOW on
    # every judged row (CL-03). CL-128's "never" branch declared with no
    # verdict moved; CL-165, found by the cluster's own gate, fixed; CL-13
    # asked of the REAL judge (`scripts/mc_f02_gates.py` leg J). CL-65 is NOT
    # disposed: its figures are derived, wired nowhere, and owed back to
    # Hussain (research/R-F02-gates-that-cannot-fail.md).
    "01": "CR-GATES-CAN-FAIL",
    "02": "CR-GATES-CAN-FAIL",
    "03": "CR-GATES-CAN-FAIL",
    "13": "CR-GATES-CAN-FAIL",
    "128": "CR-GATES-CAN-FAIL",
    "165": "CR-GATES-CAN-FAIL",
    # F27 — the cluster tool reports OPEN work: every display derives a
    # cluster's open rows from the live register (`open_in`, `rows_label`),
    # `waves()` stops counting folded rows' modules and DONE clusters, and
    # the ruled TIER_GATE is enforced at last (it was read by nothing). The
    # known-failure list is an attribution with a COMPUTED state in
    # `tools/known_failures.py` — FAILS / CHANGED / PASSES / FLAKY /
    # NOT_COLLECTED / UNVERIFIED — and the suite goes red the run a declared
    # failure turns green (CL-159; research/R-F27-CL159-cluster-status.md).
    "159": "CR-CLUSTER-STATUS",
    # CL-166 (2026-10-08, the rulings-sitting session, Hussain's "fix it
    # here"): `--check` reports a partly-folded cluster as open work and no
    # longer fails it; with it the intake rule (owner_module first in Where, a
    # `not_joined` reason per declined proposal). Attached to L34 beside
    # CL-159, whose open-rows derivation made the refusal's premise false
    # (research/R-CLUSTER-INTAKE.md).
    "166": "CR-CLUSTER-STATUS",
    # F55 — one LIVE work order per condition, held at the queue's admission
    # (`work_orders.admit_one_per_condition`, applied in `WorkOrderQueue`)
    # rather than by a one-off act (CL-158). Station 1 refuted the row's
    # mechanism: nothing was re-filed — the 80 duplicates were 80 of the 90
    # BLOCKED orders the I25 act's OPEN-only predicate skipped, re-opened by
    # I24's freshness rule. Attached to I25's own row; no new L-row
    # (research/R-F55-work-order-admission.md).
    "158": "HC-DUPLICATE-ORDERS",
    # F54 — a stage verdict read from a slot is a pass on a value and
    # UNMEASURED on a blank, never a loss (`stage_probers.py`: `regime_label`
    # is blank on all 167,455 trial events, CL-55), and the replay's stage
    # counts are re-read NIGHTLY by name (`REPLAY.moves`, `REPLAY.bottleneck`)
    # instead of by a 15/6/1 pin that failed 22 of 29 nights. The two that
    # moved fell OUT of the targeting table at K 120 -> 82: detection got
    # worse (CL-157; research/R-F54-opportunity-stage-moved.md).
    "157": "CR-OPPORTUNITY-STAGE",
    # F50 — the forward stage gets its STANDING JUDGE (CL-150): T-R7's
    # dial-crossed demote, R-CL-16's stop-out and T-R14's retire, wired into
    # the tester loop per addendum 651 and its dated note; the CUSUM leg left
    # UNWIRED because no in-control run length is ruled. CL-162: a falling
    # score's lesson names T-R14's re-check as its response, and decay is
    # filed only on a retirement the fresh-data edge check confirms
    # (testing/forward_judge.py, research/forward_edge_check.py,
    # research/R-F50-forward-judge.md).
    "150": "CR-FORWARD-JUDGE",
    # F48 — the ledger's commit path refuses an addendum whose cited evidence
    # the commit would not hold (CL-148): every cited repo-relative path in
    # the carried text, judged by the INDEX, the caller's own refused, a
    # peer's refused unless named, HEAD's own orphans named and never refused
    # (governance/ledger_stage.py `evidence_not_in_commit`,
    # research/R-F48-cited-evidence-unstaged.md).
    "148": "CR-GOV-READINGS",
    "162": "CR-FORWARD-JUDGE",
    # CL-169 (2026-10-09, logged into F50 by session -a1): an act decided after
    # the day's first hourly cycle never reached the verdict ledger. The
    # writer now appends a row SUPERSEDING the day's earlier row for a
    # strategy that acted; a hold never supersedes (testing/forward_judge.py
    # `write_verdicts`, research/R-F50-forward-judge.md §5c).
    "169": "CR-FORWARD-JUDGE",
    # CL-199 (2026-10-09, logged into F50 by the CL-172 break-test session,
    # folded by session -a1): the forward stop-out re-fitted R-CL-16 on the
    # path it judged and read the calculator's non-positive-mean refusal as
    # safe, so it could not retire a dead edge. It now reads the limit
    # RECORDED AT CREATION, and routes a refusal to the edge check where none is
    # recorded (R-F50-4, RULED with CL-172 — Hussain "yes", addendum 665's
    # dated note; compared as a compounded fraction, addendum 678;
    # testing/forward_judge.py `forward_stopout`,
    # research/R-CL199-forward-stopout.md).
    "199": "CR-FORWARD-JUDGE",
    # F52 — the run-room executor's access errors were Windows sharing
    # violations on `os.replace` of two git-TRACKED files (a `git hash-object`
    # loop fails 0.5% of replaces with the exact logged repr), logged by
    # `repr` without the path. Fixed by a POSIX rename + bounded retry
    # (`runtime/durable_replace.py`), readers that share DELETE, a guarded
    # lifecycle that never strands a run, and P1 escalation from the
    # executor's own fault log. Station 1 found the worse half the row did
    # not name: the tracked runs store was REWOUND by the 2026-10-03 stash
    # and a VERIFIED command was walked again; a write-ahead nonce journal
    # outside git closes it (`runtime/executor_record.py`). The general
    # class is CL-167, logged, not folded
    # (research/R-F52-executor-access-denied.md).
    "153": "CR-EXECUTOR-WRITES",
    # F53 MILESTONE-UNSCORED (2026-10-08, session -5b): nothing scored the
    # current milestone's seven done-measures. `health/milestone_score.py`
    # reads each from its own record as of run_on — MET, NOT_MET, or
    # UNMEASURED with the reason and the distance — nightly in shadow. The
    # row's "0 of 7" held in outcome and not in kind: one measured fail, six
    # unmeasured. D7's unproposed class is CL-168, logged, not folded
    # (research/R-F53-milestone-score.md).
    "154": "CR-MILESTONE-SCORE",
    # F20's last row (2026-10-09): component 41 graded the T1->T2 GATE's
    # outcomes as the promotion judge's verdicts on all four lenses (GREEN
    # 47/47). Its lenses now read the judge's own verdict ledger, stage record
    # and T2 status together, every clause plant-tested quiet and firing
    # (`health/promotion_judge_check.py`, research/R-CL163-promotion-judge-
    # check.md). The writer's same-day loss it reads is CL-169, logged into
    # F50, not folded.
    "163": "CR-CHECK-CAN-ANSWER",
    # CL-170, logged and fixed by the same F20 session: I09's remainder. The
    # telemetry periods (components 37/38/40/42) and the harness ledger's own
    # grounding (Q50.G1) were whole-population checks over a HEAD-capped read
    # of stores that outgrew it; HC.read_attest had named the ledger AMBER
    # since 2026-10-07. Both now stream (`rows_where` / `count_rows`).
    "170": "HC-READ-ATTEST",
    # F59 `CR-REGIME-PROPOSALS` (2026-10-09). D7 §4 grades TWO adaptation
    # classes Stage-1 shadow-testable and `research/shadow_proposals.py`'s own
    # docstring said D7 graded one — R4 clause (a) in pure form. The first
    # class now has a generator (`research/regime_proposals.py`): the live
    # calm/volatile boundary, a Markov-corrected unconditional-coverage
    # occasion at R-KILL-4's level, bounded by the parameter's own documented
    # purpose, with both forecast heads scorable from market data. Measure 7's
    # NO_INSTRUMENT is gone. The expanding estimation window is the measured
    # CAUSE and is logged as CL-171, not proposed.
    "168": "CR-REGIME-PROPOSALS",
    # F60 `CR-REGIME-WINDOW` (2026-10-09, session -86, addendum 679). The
    # live labeller's threshold sample was unbounded, against R-EST-5's
    # ratified window depth; it is now 1,008 bars, chosen by a pre-registered
    # minimax rule in simulation and confirmed on each series' last third,
    # and the labeller's version travels with every record that re-derives
    # it. The occasion test's size under long memory is CL-203 (F65), OPEN.
    "171": "CR-REGIME-WINDOW",
    # F22 `CR-HARNESS-HYGIENE` (2026-10-09, session -f2, addendum 681):
    # harnesses, tests and daemons that changed or missed what they measured.
    # A planted judge run is fenced (research/write_fence.py); every loop's
    # watch set holds package __init__ files and path-loaded tools/ files,
    # proved by an import oracle; build_l is pure of the emit counter and
    # _next_seq can no longer reset it (CL-201, found by station 1: the live
    # seq had fallen 27,759 -> ~9,920); the broker probe keeps every config
    # comment; the fx test asserts its relation; a gate run cannot replace the
    # record it is cited by (CL-204). The artifacts/ class is CL-205 (F66), OPEN
    # (research/R-F22-harness-hygiene.md).
    "85": "CR-HARNESS-HYGIENE",
    "86": "CR-HARNESS-HYGIENE",
    "102": "CR-HARNESS-HYGIENE",
    "112": "CR-HARNESS-HYGIENE",
    "156": "CR-HARNESS-HYGIENE",
    "201": "CR-HARNESS-HYGIENE",
    "204": "CR-HARNESS-HYGIENE",
    # F66 ARTIFACT-RECORDS-UNGUARDED (2026-10-12, session -eb): the artifacts
    # folder is append-only by standing rule and nothing watched it -- 27
    # committed records lost a word or were deleted in its history. The
    # nightly HC.arch.artifact_records reads every commit and the working
    # tree; gate_report.write_record stops a re-run replacing a record.
    "205": "CR-ARTIFACT-RECORDS",
    # F66 second fold (2026-10-14, session prod-8a, addendum 707). CL-232 -
    # a writer's working files live in `gate_report.ScratchRun`, outside the
    # repository, and a record set is published whole (`write_record_set`).
    # CL-235 - the in-place census counts write sites (`write_sites`).
    # CL-255, logged by this fold, stays OPEN in F66.
    "232": "CR-ARTIFACT-RECORDS",
    "235": "CR-ARTIFACT-RECORDS",
    # CL-262, CL-263 (2026-10-15, logged and FIXED under addendum 707's
    # ratification note): the fold's own new gate declared in
    # NON_RECORD_SITES; the gate's HEAD plant pinned to the pre-fold commit.
    "262": "CR-ARTIFACT-RECORDS",
    "263": "CR-ARTIFACT-RECORDS",
    # CL-255 (2026-10-15, F66's last row): the census reaches every directory,
    # the replacing forms the line patterns miss, argv record paths and
    # redirect-only gates (`gate_report.record_writers` / `redirect_records`).
    "255": "CR-ARTIFACT-RECORDS",
    # F58 TRACKED-LIVE-STORES (2026-10-12, session a1, addendum 687): the
    # ruled act — 151 live stores under data/ left git at their paths, D/E
    # history on evidence/live-stores; the residual guard refuses a loop
    # whose dedup store went backwards. CL-211, logged by this fold, OPEN.
    "167": "CR-LIVE-STORES",
    # F58's second fold (2026-10-14, session prod-07). CL-237 - the class
    # table drifted from the tree: `live_stores.drift` names it nightly
    # (ARCH.live_store_drift), the ignore block now takes stores born after
    # the act, and the four stores no rule claimed are classified from their
    # writers (R-CL237-1/2). CL-240 - the floor file is read and written only
    # under its lock, re-read inside the hold.
    "237": "CR-LIVE-STORES",
    "240": "CR-LIVE-STORES",
    # F58 follow-up (2026-10-15, session prod-07, addendum 719): CL-264 - a
    # deleted dedup or evidence store turned the drift receipt GREEN; logged
    # through the door and FIXED in the same build. CL-265 stays OPEN in F58.
    "264": "CR-LIVE-STORES",
    # CL-265 and CL-270, BUILT as Hussain ruled them in addendum 728 (session prod-07, addendum 731):
    # the ask rung rebuilt by replay under the ledgers' high-water mark, and a plant-caused
    # stand-down lifting after a clean 28-day window. One act with L52's, so folded here.
    "265": "CR-LIVE-STORES",
    "270": "CR-LIVE-STORES",
    # CL-253, BUILT as Hussain ruled it in addendum 734 (session prod-07, addendum 736): the dated
    # universe snapshots class E under one family ignore pattern. F58's last open row.
    "253": "CR-LIVE-STORES",
    # F10 LOOP-COST-INPUT (2026-10-12, session eb33a9, addendum 685): the
    # creation loop never asked the registry about an instrument the fabric
    # did not target and keyed its fallback on the universe bucket's name;
    # `research/cell_cost.py` prices registry-first through T2's own oracle.
    # CL-14 (RULED, the toll stays 1.0: its defect was this cost input) and
    # CL-152 (RULED a duplicate of G37) were closed by the sitting (665).
    # CL-207, logged by this fold, is left OPEN deliberately.
    "06": "CR-COST-INPUT",
    "09": "CR-COST-INPUT",
    "14": "CR-COST-INPUT",
    "17": "CR-COST-INPUT",
    "152": "CP-FEE-FLOOR",
    "198": "CR-COST-INPUT",
    # F46 REGISTER-SHAPE-UNWATCHED (2026-10-09, session -29, addendum 669):
    # nothing read the registers' shape. `governance/register_shape.py`
    # diagnoses it (re-rendered, residue, malformed), snapshots each SOUND
    # register every alerts cycle and restores row by row with a proof. The
    # writer is LOCATED: Obsidian 1.14.4's Live Preview table editor, both
    # 10-08 occurrences replayed byte-exact; CL-161's CL-28/CL-107 claim
    # refuted, its three bare-pipe rows escaped (R-F46-2)
    # (research/R-F46-register-shape.md).
    "146": "CR-REGISTER-SHAPE",
    "161": "CR-REGISTER-SHAPE",
    # The register residue verification (2026-10-09, addendum 672). CL-174..CL-195
    # were logged through the door before Hussain ruled (addendum 665) that a session
    # finishes its row's full scope and leftovers are not split into new rows; they
    # are dispositioned to the REOPENED rows that own each item, never withdrawn.
    "174": "CR-LIVE-ORDER-PATH",
    "175": "CR-LIVE-ORDER-PATH",
    "176": "CR-LIVE-ORDER-PATH",
    "179": "CR-LIVE-ORDER-PATH",
    "177": "CR-FORWARD-EXPOSURE",
    "178": "CR-FORWARD-EXPOSURE",
    "180": "CR-LIVE-PATH-RESIDUE",
    "181": "CR-LIVE-PATH-RESIDUE",
    "182": "CR-BARCLOSE-OWNER",
    "183": "CR-TRUSTED-PREFIX",
    # CL-482 (2026-11-03, session prod-c5, F43#2, ledger addendum 1048): R-TB-4
    # at the forward stage — T0 and T1 consume only the bars the record
    # declares complete, through `testing/forward_series.consumable` over the
    # sweep's own reader, and name what they held back on their own rows.
    "482": "CR-TRUSTED-PREFIX",
    "184": "CR-BOUNDARY-OWNER",
    "185": "CR-BOUNDARY-OWNER",
    "186": "CR-HELD-BOOK-SERIES",
    "187": "CR-ISUS-PROXY-FIDELITY",
    "188": "CR-ISUS-PROXY-FIDELITY",
    "189": "CR-SCREEN-CORE",
    "190": "CR-HUNT-BY-SHAPE",
    "191": "CR-SELECTION-SHADOW",
    "192": "CR-SELECTION-SHADOW",
    "193": "CR-HOLDOUT-DISCIPLINE",
    "194": "CR-REGIME-LIFECYCLE",
    "195": "CR-REGIME-PROPOSALS",
    # F63 (addendum 674): the bar-close-to-fill delay computed from the journal
    "197": "CR-EXECUTION-DELAY",
    # F63 second fold (CL-228): the IBKR leg's FILL row carries the venue's
    # own execution time (the last execution's trade_time_r; untimed with its
    # reason, never the submission); _journal_fill's open_time fallback struck.
    # Attaches to L45 (addendum 750).
    "228": "CR-EXECUTION-DELAY",
    # CL-278, fixed INSIDE the CL-228 fold (FIX_DRILL LEFTOVERS rule, all five
    # held): T2's fill wait could not read IBKR's cum_fill; the estate's
    # quantities are added to the same status read. Logged through the door
    # into F79, disposed in the same commit. Attaches to L45 (addendum 750).
    "278": "CR-EXECUTION-DELAY",
    # F06 `CR-TRIAL-SLOTS` (2026-10-09, session eb33a9, addendum 680). The
    # trial registry's regime label is the FILTERED composition of the window
    # a trial reads, naming its labeller; its cluster is the measured,
    # batch-scoped ONC id written at resolution; the judged row logs the
    # clustering method that ran. CL-200 was logged by this fold.
    "55": "CR-TRIAL-SLOTS",
    "78": "CR-TRIAL-SLOTS",
    "200": "CR-TRIAL-SLOTS",
    # F02 GATES-THAT-CANNOT-FAIL, its last two rows (2026-10-12, session -f2,
    # addendum ~~685~~ 686): addendum 665's rulings WIRED. L is read from one dated
    # configuration (`config/capital_framework.yaml`), the book ladder steps
    # against it from the venue's high point in place of the retired
    # per-strategy rungs, the SESOI is a per-strategy label read by no gate,
    # and the forward stage's costs are all-in at the deployed size.
    "65": "CR-CAPITAL-FRAMEWORK",
    "172": "CR-CAPITAL-FRAMEWORK",
    # F03 DATA-GATE-GATES-NOTHING (2026-10-12, session -86, addendum 690):
    # station 1 GATES through checks whose authority carries the ruled
    # evidence (`config/data_gate_checks.yaml`), a seamed series takes CL-40's
    # five-step repair or a refetch, CL-41's variant cap and park line park a
    # cell before spawn, and the remedy routes are walked into one open item
    # per missing input (CL-212, CL-213).
    "39": "CR-DATA-GATE",
    "40": "CR-DATA-GATE",
    "41": "CR-DATA-GATE",
    "54": "CR-DATA-GATE",
    # F68 FORWARD-COST-BASIS (2026-10-13, session -eb): the forward stage's
    # cost comparisons each in one unit — T2 (c) per fill against the round
    # trip / 2 within the explicit margin R-F68-1 (`testing/containment.
    # contain_cost`), T-R7 in round trips (`research/forward_feedback`), the
    # budget floor from the registry at each size (`testing/budget_estimator.
    # registry_cost_floor_gbp`), and T-R14's threshold named break-even.
    "208": "CR-FORWARD-COST-BASIS",
    "209": "CR-FORWARD-COST-BASIS",
    "210": "CR-FORWARD-COST-BASIS",
    # F68 second fold (2026-10-14, session prod-7a, addendum 709). CL-225 -
    # (c)'s record carries a two-sided fidelity reading at the all-in and
    # the uncertain level, never deciding (`testing/containment.
    # fidelity_block`, R-CL225-1 RATIFIED 722). CL-258, logged by this fold,
    # stays OPEN in F68.
    "225": "CR-FORWARD-COST-BASIS",
    # F68 third fold (2026-10-15, session prod-7a, addendum 740). CL-258 -
    # the fidelity reading has its readers: `containment.fidelity_digest`,
    # the nightly COST FIDELITY line and `rules.cost_fidelity`, which pages
    # only a decisive VENUE reading (R-CL258-1, RATIFIED 745). CL-276,
    # logged by this fold, is FOLDED by the fourth (addendum 744).
    "258": "CR-FORWARD-COST-BASIS",
    # F68 fourth fold (2026-10-15, session prod-7a, addendum 744). CL-276 -
    # a venue fill's realised cost is defined (`testing/exchange_rate_wire.
    # realised_fill_cost`), read once (`live_costs`) and written by the
    # live order path; T2 reads it as the venue fidelity reading. CL-277
    # (IBKR reports no commission) is logged to its own cluster, F79.
    "276": "CR-FORWARD-COST-BASIS",
    # F72 FILL-CAPTURE-UNSCHEDULED (2026-10-16, session prod-2f, addendum
    # 749). CL-227 - the venue fill capture is the standing loop
    # `fill_capture` under the daemon manager (hourly, read-only), and the
    # book's coverage is the capture's own RUN RECORD
    # (`connectors/fill_capture.coverage_for`), never the fills: a quiet
    # cycle covers its hour, a failed one covers nothing, a bounded venue's
    # lookback hole is refused by name (R-F72-1..3, provisional). CL-280 (no
    # act closes a hole) is logged to its own cluster, F80.
    "227": "CR-FILL-CAPTURE-LOOP",
    # F69 GHOST-MATCH-UNANCHORED (2026-10-13, session -86): the daemon
    # manager's ghost walker names a process a loop only when the file the
    # interpreter executes IS that loop's script under ROOT, in its standing
    # mode, re-checked at the kill and recorded
    # (`adaptive_apex/runtime/process_identity.py`).
    "211": "CR-GHOST-IDENTITY",
    # F09 LOOP-RECORD-UNTIMED (2026-10-13, session -a1, addendum 693): the
    # creation loop's record says WHEN, WHICH and WHY — every progress row
    # stamped with its run, sequence and the data's own time, the judge
    # journaled write-ahead and recovered after a kill
    # (`adaptive_apex/research/loop_record.py`), the full judgement record
    # from one reader (`adaptive_apex/research/judgement_record.py`), and the
    # judged row's performance profile, recorded and selecting nothing
    # (`adaptive_apex/research/performance_profile.py`).
    "49": "CR-LOOP-RECORD",
    "69": "CR-LOOP-RECORD",
    "87": "CR-LOOP-RECORD",
    "502": "CR-LOOP-RECORD",   # F09: the hold judge writes the same record (prod-2f, addendum 1062)
    # F04 SHAPE-MAP-COVERAGE (2026-10-13, session -f2): `shape-family-map-2`
    # files the RULE's family (`shape_family_map.bind_rule`, `spawn(family=)`);
    # the closed set per theme (`research/theme_variants.py`,
    # `config/theme_variants.yaml`) runs two variants per theme plus dated
    # admissions; CL-11's four families and CL-23's VRP and low volatility
    # run only where their mechanism and data apply
    # (`research/family_scope.py`); carry excluded with its reason.
    "11": "CR-SHAPE-MAP",
    "23": "CR-SHAPE-MAP",
    "30": "CR-SHAPE-MAP",
    "31": "CR-SHAPE-MAP",
    "44": "CR-SHAPE-MAP",
    # CL-254 (2026-10-15, RULED by Hussain in addendum 723, "cl 254 8"; built
    # under addendum 725 by session prod-49): the theme cap 2 -> 8.
    "254": "CR-SHAPE-MAP",
    # CL-473 (2026-11-02, session prod-c5, addendum 1018): the hunt reaches the
    # swing horizon — Connors & Alvarez's RSI(2) on daily equity cells with the
    # trend filter as an element (`run_specifications._trend_ok`); Double 7s
    # refused by R2, the day's range refused as an entry input. R-CL473-1..4
    # self-resolved and PROVISIONAL.
    "473": "CR-SHAPE-MAP",
    # F70 DATA-GAP-OPEN-ITEMS (2026-10-13, session prod-29, addendum 695): the
    # data acts the two open items name, run and measured — the vendor's split
    # records cached and applied on read where the data confirm them
    # (`data_vendors/split_records.py`, `series/split_adjust.py`), the
    # pre-sample block kept apart from the loop's series
    # (`series/presample.py`) and CL-41 (i)'s counted re-judgement on it
    # (`research/presample_rejudge.py`, `holdout_discipline.PRESAMPLE_RETRY`);
    # both items still own their opportunity cost (`tools/data_gaps.py`).
    "212": "CR-DATA-ACTS",
    "213": "CR-DATA-ACTS",
    # F70 second fold (2026-10-14, session prod-18). CL-243 - a fresh split on
    # a `.US` intraday series is read at its matched bar from the first
    # session (`split_adjust.witness_shift_at_seam`, a bar median), or HELD -
    # the series cut before the bar - while the primary witness cannot read
    # yet; never served raw (R-CL243-1/2 provisional). CL-261, logged by this
    # fold, stays OPEN in F70.
    "243": "CR-DATA-ACTS",
    # Dated note, 2026-10-15 (addendum 732): R-CL243-1 is RATIFIED (addendum
    # 722) and R-CL243-2 RATIFIED on a restated reason (addendum 715); the
    # "provisional" and "stays OPEN" above are superseded by this note.
    # F70 follow-up (2026-10-15, session prod-18). CL-261 - a witness that
    # moves with the series by the split's size HOLDS a young record and never
    # decides it (`split_adjust.witness_unrescaled`). CL-271, logged and FIXED
    # in the same build - a print from the other side of an applied split is
    # deleted (`split_adjust.misplaced_prints`). CL-272..274 stay OPEN in F70.
    "261": "CR-DATA-ACTS",
    "271": "CR-DATA-ACTS",
    # F70 closed (2026-10-15, session prod-18, addendum 741). CL-272 - a
    # stated LIMIT (R-CL272-1, self-resolved): a split whose own bar carries an
    # opposite move beside a move of the split's size can be placed off; no
    # data-driven rule separated it (P1 refuted twice). CL-273 - RULED A
    # (Hussain, addendum 737), a stated LIMIT. CL-274 - FIXED: F70's S6 takes
    # a fail-closed refusal between 1x and 2x the placement line.
    "272": "CR-DATA-ACTS",
    "273": "CR-DATA-ACTS",
    "274": "CR-DATA-ACTS",
    # F29 RESTATED-CACHES (2026-10-16, session prod-2f, addendum 761): a judged
    # trial carried no fingerprint of the bytes it was scored on while the
    # cache overwrote them on every refresh - every cache sidecar now carries
    # a content digest and year blocks, a vintage ledger locates each
    # restatement by year, and every judged row names the series it consumed
    # (`series/fingerprint.py`, `data_vendors/market_data._publish`).
    "120": "CR-RESTATED-CACHES",
    # CL-292 (F29 follow-up, 2026-10-16, 8020622): the loop re-derived a cache
    # path beside the live cache under a faked get_bars - FIXED, the identity
    # is asked of the data layer (market_data.source_identity).
    "292": "CR-RESTATED-CACHES",
    # CL-484 (F29, 2026-11-03, prod-f7, addendum 1033): the premium stage, the
    # estate's second judge, wrote its hold rows with no `data` block - it now
    # takes F29's own block at `observe`, and `scripts/restated_trials.py`
    # names any judge that writes a judged row without one.
    "484": "CR-RESTATED-CACHES",
    # L72 - F91 SESSION-ACCOUNTABILITY: the assignments ledger, the door's owner
    # rule, the hand-off verifier and HC.governance.assignments (addendum 785)
    "305": "CR-SESSION-ACCOUNTABILITY",
    # the hand-off verifier read an evidence@ token as a cited code commit;
    # FIXED in d021d01 and folded onto L72 in the act that logged it
    "315": "CR-SESSION-ACCOUNTABILITY",
    # the `ruled` event and its nightly RULED_UNHELD condition; RULED by
    # Hussain (addendum 792), built in 2ac5e37
    "314": "CR-SESSION-ACCOUNTABILITY",
    # the nightly's estate-copy guard rebound its own `live` parameter, and
    # the verifier imported the fault door (HC-39d); both FIXED in 2ac5e37
    "323": "CR-SESSION-ACCOUNTABILITY",
    "324": "CR-SESSION-ACCOUNTABILITY",
    # the verifier's T check reruns the close's selection in a worktree of
    # HEAD (addendum 6 of the F91 gate); FIXED in dd743f3
    "325": "CR-SESSION-ACCOUNTABILITY",
    # the verifier's T verdict names every red with where it was read red
    # (CL-325's rerun, the HEAD worktree); FIXED in 7cf7e00
    "337": "CR-SESSION-ACCOUNTABILITY",
    # two concurrent closes no longer share one HEAD-copy path; FIXED in
    # 0531819
    "338": "CR-SESSION-ACCOUNTABILITY",
    # the verifier reads a heading's SUBJECT cluster, never a mention of
    # another; FIXED in 5555970
    "339": "CR-SESSION-ACCOUNTABILITY",
    # a pytest run that died mid-run is a named verdict (exit code, the test
    # it died in, stderr); FIXED in 1b0aa1d
    "340": "CR-SESSION-ACCOUNTABILITY",
    # the register ratchet reads the vault at the commit pinned beside its
    # literal (R-CL335-1, RULED addendum 819); FIXED in 2f9ca52
    "335": "CR-SESSION-ACCOUNTABILITY",
    # the ownership ledger retires a mis-issued key by `withdrawn`, moving its
    # assignment to a successor that must hold its rows; FIXED in 2f9ca52
    "343": "CR-SESSION-ACCOUNTABILITY",
    # the verifier's T selects a cluster's tests imported as `from <package>
    # import <module>`; FIXED in 0fcfb3c
    "344": "CR-SESSION-ACCOUNTABILITY",
    # an undated addendum heading is dated by the latest ISO date in it, else
    # by the commit that first added it, else read as new; FIXED in 02e236b
    "347": "CR-SESSION-ACCOUNTABILITY",
    # R5 (R-F91-2 RULED, addendum 829): the nightly asks whose commit it is;
    # safe_commit stamps Commit-Session; FIXED in fb163d5
    "350": "CR-SESSION-ACCOUNTABILITY",
    # `--close` on an already-closed assignment reports and writes nothing;
    # FIXED in 1b431e3 (logged by prod-e0)
    "355": "CR-SESSION-ACCOUNTABILITY",
    # a released claim on a cluster waiting on a ruling is not RELEASED_OPEN
    # (R-F91-4); FIXED in 1b431e3
    "356": "CR-SESSION-ACCOUNTABILITY",
    "285": "CR-DATA-ACTS",
    # F64 RCL16-RETURN-UNITS (2026-10-13, session f64, addendum 696): the
    # creation limit was always fed log returns (the row's figures were a
    # double conversion); the forward re-fit handed SIMPLE returns to the
    # log-reading resampler and calculator — now ln(b/a) to both
    # (`testing/stopout_distance.py`), and `research/monte_carlo.path_risk`
    # carries a declared, recorded `returns_kind`.
    "202": "CR-RETURN-UNITS",
    # F10 LOOP-COST-INPUT's last row (2026-10-13, session
    # fix-cost-block-round-trip, addendum 697): a published cost block's
    # `round_trip_bps` / `round_trip` held the BUY LEG — half the round trip
    # T2's own oracle prices for the same instrument at the same notional.
    # Both legs are now resolved and published; the obvious `2 x BUY` fix was
    # refuted before building at up to 17.9477% understatement, always in the
    # permissive direction (SEC Section 31 and FINRA TAF are SELL-only).
    # CL-216 and CL-217 were logged into the same cluster and are OPEN.
    "207": "CR-COST-BLOCK-UNIT",
    # F22 `HARNESS-HYGIENE`, second fold (session -63, 2026-10-13):
    # CL-215 - station 1 resolved its park ledger against the working
    # directory and cached one context per DATE, so a planted run wrote
    # eight synthetic cells into the live park store and the no-op gate
    # compared a cold context with a warm one. The context is keyed by
    # (date, root); each drive runs in its own world, fenced, with I5
    # HERMETIC; the eight rows are VOID. CL-218 - the gate read RED on any
    # edit (the run_start source digest); it normalises exactly that digest.
    "215": "CR-HARNESS-HYGIENE",
    "218": "CR-HARNESS-HYGIENE",
    # F22 `HARNESS-HYGIENE`, third fold (session prod-49, 2026-10-16,
    # addendum 762): CL-233 - the counterfactual re-judge judges every cell
    # inside the write fence (coordination mode for the cache's pair lock),
    # a refused cell's verdict withheld; CL-234 - the store freeze replaces
    # every looked-up name and a tripwire proves no data/ read got past it;
    # CL-236 - lineage rows name their writer and the 3,190 planted rows are
    # VOID; CL-244 - a running loop is replaced only onto committed code that
    # passes a preflight; CL-288 (logged by this fold) - HC.daemon_code names
    # a hold the deploy gate began today, a check repair in its own commit;
    # CL-290 (logged by this fold, FIXED in it) - the fence's coordination
    # mode allows CPython's bytecode temp write. CL-289, the strict default's
    # half, stays OPEN.
    "233": "CR-HARNESS-HYGIENE",
    "234": "CR-HARNESS-HYGIENE",
    "236": "CR-HARNESS-HYGIENE",
    # CL-244 REOPENED by Hussain 2026-10-17 for the FULL fix (addendum 783) and
    # folded the same day onto its own row: the release model (addenda 786-789,
    # row L73). The narrower deploy-gate fix stays on L48 as the interim it is.
    # A disposition is re-pointed, never removed (the folded set may only grow).
    "244": "CR-RELEASE-MODEL",
    "288": "CR-HARNESS-HYGIENE",
    "290": "CR-HARNESS-HYGIENE",
    # CL-289 (F22 third fold, its own act, cf3a9a7): the write fence's bytecode
    # exemption covers CPython's <name>.pyc.<id> temp write and the
    # __pycache__ mkdir in both modes; CL-290's coordination-only copy removed.
    "289": "CR-HARNESS-HYGIENE",
    # F21 GOVERNANCE-TOOLING, second fold (2026-10-17, session prod-49, addendum 776):
    # the commit route binds what lands to what was reviewed (CL-302), knows
    # what the working tree lacks (CL-238), runs the census before landing
    # (CL-275), commits the vault (CL-241), and the ledger's one block written
    # twice is held to being one (CL-155); CL-304, the route question reading
    # the vault, its own act (7bf5f76). CL-303 (logged to F66) is the old
    # census reading declarations through _declared, its own act (ccfc3fd).
    "155": "CR-COMMIT-ROUTE",
    "238": "CR-COMMIT-ROUTE",
    "241": "CR-COMMIT-ROUTE",
    "275": "CR-COMMIT-ROUTE",
    "302": "CR-COMMIT-ROUTE",
    "304": "CR-COMMIT-ROUTE",
    "303": "CR-ARTIFACT-RECORDS",
    # CL-309 (logged and FIXED by the F21 second fold under the leftovers rule,
    # inside its own diff, 808c3a4): the UNSYNCED record reads working-tree
    # commits only and forgets a line HEAD no longer carries.
    "309": "CR-COMMIT-ROUTE",
    # F10 `LOOP-COST-INPUT`, its last two rows (session cost-rows-eb33a9,
    # 2026-10-13): CL-216 - a venue-MEASURED cost block declared the size it
    # answered for as if its figure were measured there, never read the
    # row's own by-notional map, and the fx carry re-priced from that
    # declared size. The block now publishes where its figure is true
    # (`figure_notional_usd`, `notional_basis`), reads the map, declares a
    # touch figure a LOWER BOUND, and the carry starts from the figure's own
    # size. CL-217 - the measurement grid CONTAINS the coverage grid and both
    # decision notionals, a checked relation where a false comment stood.
    "216": "CR-COST-NOTIONAL-BASIS",
    "217": "CR-COST-NOTIONAL-BASIS",
    # L62 CR-BREADTH-AND-THEME (F13, 2026-10-13). CL-18 - the ruled effective
    # rank is RECORDED with its sd and never-fall is read on cluster
    # representatives (the cap's act recorded as R3's price). CL-32 - the
    # coverage map says which return sources the estate captures. CL-33 -
    # reachability derived from per-theme routes and the permission owners.
    # CL-35 - admission measured (R2's two conjuncts) and every hunted family
    # dated in `config/family_admissions.yaml`. CL-98 - F04's cap named to the
    # protocol lens (P6.2 reached). CL-220 - a constant stream is not a bet.
    "18": "CR-BREADTH-AND-THEME",
    "32": "CR-BREADTH-AND-THEME",
    "33": "CR-BREADTH-AND-THEME",
    "35": "CR-BREADTH-AND-THEME",
    "98": "CR-BREADTH-AND-THEME",
    "220": "CR-BREADTH-AND-THEME",
    # F28 (CL-226, addendum 714): the in-flight order poll within the
    # venue call counter; CL-256 and CL-257 found and fixed in the same build
    "226": "CR-LIVE-PATH-RESIDUE",
    "256": "CR-LIVE-PATH-RESIDUE",
    "257": "CR-LIVE-PATH-RESIDUE",
    # F28 (CL-479, session prod-7a, 2026-11-02): every live order carries the
    # SESSION it belongs to (`execution/order_session.py`); an equity order
    # after the close goes to the next opening auction as market-on-open,
    # only where the contract's own rules allow it. R-CL479-1 provisional.
    "479": "CR-LIVE-PATH-RESIDUE",
    # F28 again (session prod-7a, 2026-11-02, addendum 1031), under R-CL479-2
    # (addendum 1028): CL-492, the lifecycle reads IBKR's INACTIVE as ended
    # unfilled; CL-493, the T2 runner re-reads a queued order and settles it;
    # CL-497, a settled market-on-open fill is benchmarked at its own print.
    "492": "CR-LIVE-PATH-RESIDUE",
    "493": "CR-LIVE-PATH-RESIDUE",
    "497": "CR-LIVE-PATH-RESIDUE",
    # F73 (L63 CR-KILL-SWITCH-READING, 2026-10-14). CL-230 - a missing
    # GLOBAL kill-switch file reads STOPPED, a missing scoped file never
    # fired (ruled by Hussain, note under addendum 665). CL-252 - a
    # non-object body or a non-boolean `enabled` reads CORRUPTED, never a
    # raise or a coercion (R-CL230-2/3, provisional). Session prod-a1
    # built both (addendum 705); the machine crashed before a commit and
    # session prod-e0 re-verified and landed them (addendum 710), with:
    # CL-250 - F4-1's switch leg made able to fail, a §46.3 repair;
    # CL-251 - the watcher, the alert rule and c46 read
    # `KillSwitch.observe` (R-CL251-1, provisional); CL-260 - a monitor
    # fire named by its condition.
    "230": "CR-KILL-SWITCH-READING",
    "250": "CR-KILL-SWITCH-READING",
    "251": "CR-KILL-SWITCH-READING",
    "252": "CR-KILL-SWITCH-READING",
    "260": "CR-KILL-SWITCH-READING",
    # CL-267 (a BOM-prefixed re-arm) and CL-268 (one transient read latched the
    # live loop), ruled by Hussain in addendum 724, built in addendum 727.
    "267": "CR-KILL-SWITCH-READING",
    "268": "CR-KILL-SWITCH-READING",
    # F08 (L64 CR-CROSS-RULE-AND-PUBLISHED, session prod-49, 2026-10-14). CL-219 -
    # KC4's bar counts every rule the plan admits on the instrument (the
    # cross-rule door, R-F08-2 GATE, provisional). CL-249 - the UU finder's
    # published-effect check, as Hussain ruled under addendum 704. CL-254,
    # logged by the same fold, stays OPEN in F04 (a ruling).
    "219": "CR-CROSS-RULE-AND-PUBLISHED",
    "249": "CR-CROSS-RULE-AND-PUBLISHED",
    # CL-269 (2026-10-15, session prod-49, logged and FIXED under addendum 725):
    # the door counted correlated earlier looks as independent; built under
    # addendum 720 (effective breadth at the level, R-F08-2 limit (i)).
    "269": "CR-CROSS-RULE-AND-PUBLISHED",
    # F25 (L26 CR-GOV-CITED-RULINGS, session prod-2f, 2026-10-14). CL-242 - its
    # ruling was taken 2026-10-14; its engineering half (the sitting reads every
    # RULINGS paragraph, a note filed under an addendum no longer retires its
    # raises, prose-owed rulings listed for a session) folded onto L26.
    "242": "CR-GOV-CITED-RULINGS",
    # F77 (L65 CR-BREADTH-RECORD-SCHEDULED, session prod-f77, addendum 712,
    # 2026-10-14). CL-248 - R5's yearly breadth record is taken by the
    # nightly on the first night a period is open, anchored to the first
    # record, write-once and point in time (`health/breadth_schedule.py`).
    # CL-259, logged by this fold, stays OPEN in F13.
    "248": "CR-BREADTH-RECORD-SCHEDULED",
    # CL-259 (F13, 2026-10-16): the breadth reader stands on the newest
    # ADJUSTED cached file (`series/adjusted_source.py`), folded onto F13's
    # own row L62, which owns `tools/breadth.py` and the record.
    "259": "CR-BREADTH-AND-THEME",
    # CL-266 (session prod-f77, addendum 730, ruled "adopt" in addendum 729): R5's
    # never-fall read a bridging ADDITION as a fall through the hard cluster cut;
    # an addition-only act is now never a FALL (`breadth_admission.never_fall`),
    # the ratified statistic unchanged. Folded onto F13's row, which owns it.
    "266": "CR-BREADTH-AND-THEME",
    # F10 LOOP-COST-INPUT's last four rows (session prod-49, 2026-10-16,
    # addendum 753), folded as L67 CR-COST-KNOWLEDGE-AND-BOUNDS. CL-222 - an
    # edge backtest prices with the run's own `known_by`, and a point-in-time
    # run COUNTS its refuted bars. CL-223 - kappa is measured from Kraken's
    # public tape against book snapshots; the touch charge stands ON it
    # (R-CL216-3). CL-224 - an unregistered US equity is derived from its own
    # data by the registry's rule, floored at commission + one tick. CL-229 -
    # the ISUS v2 texts struck in place. CL-281 and CL-282, logged by this
    # fold, stay OPEN in their own clusters (F81, F82).
    "222": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    "223": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    "224": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    "229": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F81 US-EQUITY-SPREAD-POINT (2026-10-16, session prod-07, row L69): the
    # liquid US spread point is a live one-tick FLOOR under a quote-measured
    # POINT; AMD / CHRW v1 -> v2 is a CORRECTION.
    "281": "CR-US-EQUITY-SPREAD-POINT",
    # F10 LOOP-COST-INPUT, its last row (2026-10-17, session prod-07, onto
    # L67): creation's LIQUID_TICK case removed by ruling (addendum 765,
    # option a-prime) - a quote record where one exists, else the thin rule
    # regardless of volume.
    "284": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F47 (2026-10-17, prod-e0, ledger addendum 777, ruled in 751): both
    # money-path readers stand on adjusted_source.resolve; L33 closed.
    "279": "CR-HELD-BOOK-SERIES",
    # F10, the check repair of its own gate (2026-10-17, prod-07, onto L67):
    # the clean kappa subset has one owner and I9 cannot pass on no bound.
    "306": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F82 (2026-10-19, prod-e0, ledger addendum 811): a non-US equity is
    # derived per exchange, and the fx crosses' minimum is a floor; L79 closed.
    "282": "CR-NON-US-EQUITY-COST",
    "300": "CR-NON-US-EQUITY-COST",
    # F83 / CL-283 (2026-10-20, prod-e0): the fee-ladder test derives its
    # past-the-window date from the newest measured row plus the window plus
    # one day, so the calendar alone can no longer turn it red (9e88469).
    "283": "CP-TIER-LADDER",
    # F10 / CL-329 (2026-10-19, prod-07): creation's fx commission floor on the
    # registry's MINIMUM form (cost_registry.minimum_form, CL-300's move) —
    # 8.0 bps a round trip at USD 5,000, not the ADD form's 8.4; no live
    # judged charge moved (research/R-CL329-fx-floor-minimum-form.md).
    "329": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F05 SPAWN-ROUTE-AND-EDGE-MAP (2026-10-17, session prod-2f, addendum 781):
    # how a strategy was born is a closed, versioned ROUTE the spawn door
    # reads (`research/creation_route.py`) and every record carries as a
    # field; F20's regime weight values ride on the birth record; mech-v3
    # and mech-v4 cover every spawned family under the judge's key; the three
    # senses of "mechanism" are stated once (`spawn.ORIGINS`, glossary §21).
    "42": "CR-SPAWN-ROUTE-AND-EDGE-MAP",
    "43": "CR-SPAWN-ROUTE-AND-EDGE-MAP",
    "47": "CR-SPAWN-ROUTE-AND-EDGE-MAP",
    "56": "CR-SPAWN-ROUTE-AND-EDGE-MAP",
    "143": "CR-SPAWN-ROUTE-AND-EDGE-MAP",
    "310": "CR-SPAWN-ROUTE-AND-EDGE-MAP",
    # F10, the collector's lifecycle (2026-10-17, prod-07, onto L67): the kappa
    # collector is the standing loop `kappa_collector`; the bound is dated.
    "311": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F86 WORK-ORDER-RETIREMENT (2026-10-19, session prod-8a, row L74; researched
    # by prod-18 in addendum 766): CL-291 - a declared condition->CL key
    # (CONDITION_FAULTS below) read by the fix loop's close pass, a keyed DONE
    # retiring its order with the proof written and a DONE whose condition
    # fired after its date named FALSE DONE; CL-293 - I54's close offered to
    # every OPEN order with no live row; CL-294 - the order id is the filing
    # night plus the condition hash, and a row closes its order by CONDITION;
    # CL-296 - a CLOSED condition that returns is re-raised by the mechanical
    # inlet's own persistence over post-close receipts.
    "291": "CR-WORK-ORDER-RETIREMENT",
    "293": "CR-WORK-ORDER-RETIREMENT",
    "294": "CR-WORK-ORDER-RETIREMENT",
    "296": "CR-WORK-ORDER-RETIREMENT",
    # F20 / CL-312 (2026-10-19, prod-2f, addendum 794): the wired-reach checker
    # reads a citation's SITE from the AST — a declared name is reached only by a
    # reference in a standing loop's closure; a name nothing declares keeps the
    # citation channel and says so (reach_basis); folded onto I12 HC-WIRED-REACH
    "312": "HC-WIRED-REACH",
    # F67 LIBRARY-RULE-FIDELITY (2026-10-19, prod-7a, addendum 801): CL-297 -
    # `_ema`'s cache holds the series it computed from and serves only that
    # object (CPython recycles a freed list's id); CL-206 - martingale_dca's
    # grid crosses `take` only, and the family is PARKED as untestable under
    # full-or-flat sizing by R-F67-1 (RULED, addendum 797), its 63 rows
    # recorded as verdicts on a different rule; folded onto L76
    "206": "CR-LIBRARY-RULE-FIDELITY",
    "297": "CR-LIBRARY-RULE-FIDELITY",
    # F88 CREATION-E-FORM (2026-10-19, prod-7a, addendum 807): the creation
    # loop records the full Section E form (value, source, R1 basis) on every
    # judged row and by digest on the spawn trial's basis, assessed in shadow,
    # gating nothing (RULED, addendum 799); folded onto L78
    "298": "CR-CREATION-E-FORM",
    # F92 CANDIDATE-BASIS-UNSTATED (2026-10-19, prod-7a, addendum 813): CL-328
    # RULED by Hussain ("yes", option C) - stoch_rsi's basis cited from the
    # Section E library; divergence and lead_lag carry the ruled reasons,
    # labelled retrospective, numbers pinned to the library; no register row
    "328": FOLDED_DONE,
    # F95 PAPER-FX-NOTIONAL-FREE (2026-10-20, prod-07, the F95 ledger addendum
    # of that date): CL-332's remedy DROPPED by the pre-registered rule - T2
    # already restates every paper fill with the deployed size's minimum, and
    # ruling 737's condition 2 keeps it there, so paper carrying it too counts
    # it twice (gate mc_f95_paper_fx_notional W1-W3); the paper twin's cost
    # basis is G10's, sequenced by 737. CL-345 (the class figure sums a FULL
    # spread a side, ruling R2 charges half) logged and folded in one act onto
    # the same row; both over-charge and both are G10's to replace
    "332": "CP-PAPER-SIG",
    "345": "CP-PAPER-SIG",
    # F90 METAL-CLASS-BY-SUFFIX (2026-10-20, prod-7a, addendum 834): CL-301 - paper
    # charges a spot metal its own registered schedule (R-F90-1, RULED addendum
    # 831); CL-352 - a spot metal resolves to its CMDTY contract and is never
    # searched as a stock; both FOLDED_DONE, no register row
    "301": FOLDED_DONE,
    "352": FOLDED_DONE,
    # F101 SIZER-OMITS-DEPLOYED-FLAT (2026-10-20, prod-07, addendum 840): CL-346
    # BUILT as ruled (addendum 837, "yees") - the evidence sizer nets the deployed
    # size's per-fill fixed fee before sizing, the flat T2 restates; no register row
    "346": FOLDED_DONE,
    # F35 SITTING-RULING-ROUTE (2026-10-20, prod-07, addendum 842): CL-354 FIXED -
    # the sitting test's conditional-watch assertion bounded to the watch block and
    # read at word boundaries; a plant proves it still catches a watched CL-34
    "354": FOLDED_DONE,
    # F20 HEALTH-ESTATE (2026-10-22, prod-07): CL-349 FIXED - the four batch-station
    # monitors read the station's own footprint on the newest run's judged rows
    # (`adaptive_apex/health/station_footprint.py`); CL-119's defect, item (d) of L14
    "349": "CR-CHECK-CAN-ANSWER",
    # F100 VAULT-READERS-UNPINNED (2026-10-22, prod-8a; RULED addendum 845, option a):
    # CL-342 FIXED - one vault resolver (`governance/vault_path.py`) with a census,
    # gate mode (a committed vault copy) for the close's HEAD rerun and the release
    # gate, the benchmark class check and the door tests read at the ratchet pin;
    # the CL-335 class, so onto CL-335's row
    "342": "CR-SESSION-ACCOUNTABILITY",
    # F27 FAULT-INTAKE (2026-10-23, prod-49; handed by Hussain in session):
    # CL-363 FIXED in 95e251d - one register read per door call and per cluster
    # view (`fold_clusters.one_read`), the door proposes once; the intake door's
    # own row, so onto CL-117's
    "363": "CR-FAULT-INTAKE",
    # F22 HARNESS-HYGIENE, fourth fold (2026-10-23, prod-2f; handed by Hussain
    # in session): CL-358 FIXED - a copy carries its own repository
    # (`governance/git_env.private_clone`), no harness hands a child the live
    # GIT_DIR (one scrub, a census held at zero), a report-mode repo watcher;
    # CL-365 / CL-366 FIXED - the release gate reads UNGATED and INCOMPLETE,
    # never a vacuous PASS (R-SP-5 criterion 3); CL-357 FIXED as a test repair,
    # what qualifies as learning raised as CL-381. All onto L48's row
    "357": "CR-HARNESS-HYGIENE",
    "358": "CR-HARNESS-HYGIENE",
    "365": "CR-HARNESS-HYGIENE",
    "366": "CR-HARNESS-HYGIENE",
    # F22 fifth fold (2026-10-23, prod-2f): CL-371 FIXED - the provenance test
    # reads a recorded write time keyed to the content digest, never an mtime
    # a clone or export rewrites; CL-370 stays OPEN on R-CL244-12
    "371": "CR-HARNESS-HYGIENE",
    # F22 sixth fold (2026-10-23, prod-2f): CL-383 FIXED - three done-index tests
    # compare a commit by identity, never by an abbreviation that grows
    "383": "CR-HARNESS-HYGIENE",
    # F22 seventh fold (2026-10-23, prod-2f): CL-370 FIXED on R-CL244-12 (RULED,
    # addendum 869) - the regression-only gate compares base and candidate in
    # ONE run (`governance/suite_compare.py`), the network denied by the gate
    "370": "CR-HARNESS-HYGIENE",
    # F22 eighth fold (2026-10-26, prod-2f): CL-391 FIXED - the write fence
    # reads a long-path-prefixed spelling as the file Win32 opens: stripped
    # only when it names the same file, else literal, never normalised
    "391": "CR-HARNESS-HYGIENE",
    # F22 ninth fold (2026-10-26, prod-2f): CL-392 FIXED - the suite's
    # live-store guard reads a write the spellings place outside every root
    # by the identity of its folders (8.3, admin share, junction)
    "392": "CR-HARNESS-HYGIENE",
    # F22 tenth fold (2026-10-28, prod-f7, addendum 946): CL-417 FIXED - the
    # write fence reads a write its spellings refuse by the identity of its
    # folders, confirmed by the root's name and parent, then re-read by spelling
    "417": "CR-HARNESS-HYGIENE",
    # F66 (2026-10-26, prod-07, addendum 881): CL-390 FIXED - the census's two
    # readers read a declaration key through ONE resolver, `gate_report.declaration_path`
    "390": "CR-ARTIFACT-RECORDS",
    # F91 (2026-10-26, prod-18): CL-388 FIXED - the assignments ledger's
    # `row_moved` moves ONE row's accountability between clusters (18fdebb)
    "388": "CR-SESSION-ACCOUNTABILITY",
    # F91 (2026-10-26, prod-18): CL-400 FIXED - the hand-off verifier leaves a
    # live store the CL-167 ruling took out of git out of its HEAD reading
    # (classified, untracked AND ignored) and names it (5c95a09)
    "400": "CR-SESSION-ACCOUNTABILITY",
    # F91 (2026-10-28, prod-18): CL-420 FIXED - the hand-off check reads a
    # self-declared proof commit off HEAD as evidence, never as a lost
    # landing, and still owes a landed commit (aa920f55)
    "420": "CR-SESSION-ACCOUNTABILITY",
    # F91 (2026-10-28, prod-18): CL-431 FIXED - a cited proof commit is pinned at
    # refs/proofs/<sha> so git gc cannot delete it, and the repository watcher
    # declares every protected ref in one table (d6ba1c5d)
    "431": "CR-SESSION-ACCOUNTABILITY",
    # F91 (2026-10-28, prod-18): CL-437 FIXED - a claim on a proven append-only
    # record (the ledger) is recorded, never exclusive: it makes no claim wait
    # and refuses no peer's commit (20b9ff48)
    "437": "CR-SESSION-ACCOUNTABILITY",
    # F120 (2026-10-28, prod-18, addendum 976): CL-434 FIXED - part (C): the
    # watcher records the nightly task's completed-run result and the nightly
    # names a non-zero one (d81aee7e); part (A), the PT3H limit, is Hussain's act
    "434": "CR-NIGHTLY-TASK-RESULT",
    # F103 (2026-10-29, prod-18, addendum 998): CL-359 FIXED - a cache CSV and its sidecar are read as
    # ONE pair (read_pair; the record served with the series); CL-457 FIXED - a name gone mid-publish
    # is looked at again under the pair lock (8de3ee3d)
    "359": "CR-CACHE-PAIR-JOINT-READ",
    "457": "CR-CACHE-PAIR-JOINT-READ",
    # F91 (2026-10-29, prod-18, addendum 999): CL-452 FIXED - a hand-off report is recorded only under
    # a key the close can find; an unknown key is refused with the nearest full key named (bb3e2603)
    "452": "CR-HANDOFF-KEY",
    # F10 (2026-10-28, prod-e0, addendum 969): CL-433 FIXED - the Kraken creation
    # walk charge decided per pair at its own clean kappa bound as ruled
    # (965 and its dated note); built 68f58a58, gates re-pointed 4ad53b4c
    "433": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F10 (2026-10-28, prod-e0, addendum 969): CL-440 FIXED in 68f58a58 under
    # the leftovers rule - kappa_floor takes the clean subset itself
    "440": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F10 (2026-10-28, prod-e0, addendum 978): CL-439 FIXED as RULED in 970 -
    # the traded majors' own book reads, evidence until a later-day read agrees
    "439": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F10 (2026-10-28, prod-e0, addendum 978): CL-442 FIXED - the standing loop
    # major_cost takes the later-day read
    "442": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F10 (2026-10-28, prod-e0, addendum 978): CL-443 FIXED - the F10 cost-input
    # gate reads as of its own AS_OF
    "443": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F116 (2026-10-28, prod-7a, addendum 955): CL-405 FIXED - the receipt
    # chain's next append is read by the append's own decision without
    # executing it, and a P1 pages while it would be refused (7dc222f2)
    "405": "CR-RECEIPT-CHAIN-WATCH",
    # F119 (2026-10-28, prod-2f, addendum 964): CL-426..CL-429 FIXED - ARCH-06
    # section 28 v1.7 built: the live-ready line and its promotion gate, the
    # nightly attempt and reader, one session one tree, the worktree tool
    # (6ce4028c, b29772d3, ed56f6d1, 6ce09c41)
    "426": "CR-S28-RELEASE-FLOW",
    "427": "CR-S28-RELEASE-FLOW",
    "428": "CR-S28-RELEASE-FLOW",
    "429": "CR-S28-RELEASE-FLOW",
    # F121 (2026-10-28, prod-2f, addendum 980): CL-446..CL-448 FIXED - the
    # session-start hook, the shell law and its PreToolUse hook, the sanction
    # ladder (R-LAW-1, R-LAW-2, R-LAW-4; 078c1879, c16b6935)
    "446": "CR-AGENT-LAW-HOOKS",
    "447": "CR-AGENT-LAW-HOOKS",
    "448": "CR-AGENT-LAW-HOOKS",
    "451": "CR-AGENT-LAW-HOOKS",
    # F10 (2026-10-29, prod-e0): CL-455 FIXED - mc_cl216 reads the kappa store
    # as of a pinned date, option (B) RULED in addendum 988 (a1aa4cb7)
    "455": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F10 (2026-11-03, prod-49): CL-456 FIXED - the kappa drift watch, a reading
    # that records and never blocks (RULED in addendum 988); CL-491 FIXED - the
    # alert shelf is time-limited and the digest names the shelf and the
    # registration needs
    "456": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    "491": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F10 (2026-11-03, prod-49): CL-506 FIXED in 851852b6 - the drift watch named the
    # gate's script, pulling every mc_ script into the loops' closure; now a frozen copy
    "506": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    # F10 (2026-11-03, prod-49): CL-503 FIXED in 91ff6263 - the hold route's judged
    # rows carry their cost record and an unpriceable hold pass names its need
    "503": "CR-COST-KNOWLEDGE-AND-BOUNDS",
    "454": "CR-GOV-READINGS",
    "458": "CR-AGENT-LAW-HOOKS",
    # F22 eleventh fold (2026-11-03, prod-7a, addendum 1041): CL-464 FIXED - the
    # gate's fence allows only each world's own scratch, refuses to plant a
    # target an allowed root contains, and counts a plant caught at its own
    # site; CL-507 FIXED - the loop sandbox redirects from each path's first
    # binding, so a second call moves every path into its own scratch
    "464": "CR-HARNESS-HYGIENE",
    "507": "CR-HARNESS-HYGIENE",
    # F105 MONEY-PATH-ROOT-ANCHOR (2026-10-23, prod-8a, addendum 865): the
    # money path's singletons resolve under the code's own live root, an order
    # goes out only from the machine's registered live root, paper is its own
    # mode, and estate copies are scrubbed of arms. All onto L23's row
    "369": "CR-LIVE-PATH-RESIDUE",
    "373": "CR-LIVE-PATH-RESIDUE",
    "374": "CR-LIVE-PATH-RESIDUE",
    "375": "CR-LIVE-PATH-RESIDUE",
    # F107 CODE-IDENTITY (2026-10-23, prod-c5, addendum 866): every harness
    # receipt is claimed by the run that wrote it in a separate run-identity
    # record (never a key on the row), the reader survives any key it does not
    # know, and the uncommitted bytes that graded a night are kept. New row L82
    "372": "CR-CODE-IDENTITY",
    "376": "CR-CODE-IDENTITY",
    "377": "CR-CODE-IDENTITY",
    # F35 (2026-10-23, prod-07, addendum 876, ruled option 2 in 870): CL-382
    # FIXED - the ruling writer binds each row to its own RULINGS segment's
    # quote and refuses when the segments carry two or more; no register row
    "382": FOLDED_DONE,
    # F104 NO-BACKUP (2026-10-23, prod-07, addendum 877, option A ruled in 863):
    # CL-368 FOLDED - the nightly backup (a guarded push of the two declared
    # refs, a digested and restored copy on D:, a record and a watcher alarm).
    # Onto L52's row: its named-not-done (b), the unpushed evidence branch
    "368": "CR-LIVE-STORES",
    # F108 ENVIRONMENT-PINS (2026-10-23, prod-f7, addendum 878): CL-379 FOLDED
    # onto a new row L83 - the stamp records the interpreter and every
    # distribution, the declared closure is pinned in requirements.lock, a
    # plain adopt refuses a moved interpreter or locked package, and the
    # nightly asks HC.release.environment (shadow).
    "379": "CR-ENVIRONMENT-PINS",
    # F106 SEALED-SUITE (prod-18, addendum 879): a test's write under data/ or
    # artifacts/ is refused (both junction spellings, both sides of the release
    # gate); 120 live-state tests declared and run in their own read-only lane;
    # the suite runs sealed from one commit; the 57 polluter exemptions shrink.
    "378": "CR-SEALED-SUITE",
    # F03 DATA-GATE-GATES-NOTHING (2026-10-26, prod-8a, addendum 884; RULED in
    # 882): CL-308 FOLDED onto L53 - the held book excludes every voided
    # strategy and drops the returns station 1's defects made (R-CL308-1).
    "308": "CR-DATA-GATE",
    # F109 ADOPT-AUTHORITY (2026-10-26, prod-c5, addendum 888; option A RULED
    # in 874): CL-367 FOLDED onto L85 - adopt stands on a committed ruling
    # naming the release and on the stamp digest its build recorded; every
    # act is on the release-acts chain the nightly reads.
    "367": "CR-ADOPT-AUTHORITY",
    # F93 FX-CONVERSION-UNCHARGED (2026-10-26, prod-7a, addendum 887; RULED in
    # 838, 839 and 841/844): CL-330 FOLDED onto L86 - the registry and creation
    # charge the currency conversion from one function, sized to the order, on
    # the account's route with proceeds held (R-F93-1 provisional).
    "330": "CR-FX-CONVERSION",
    # F93 (2026-10-26, prod-7a, addendum 915; RULED in 914): CL-403 FOLDED onto
    # L86 - spot fx crosses and spot gold keep the explicit conversion order
    # (AutoFX covers equity buys only) until a real fill shows otherwise; built
    # as such in edd65fb, pinned by test_f93_fx_conversion's I11.
    "403": "CR-FX-CONVERSION",
    # F93 (2026-10-26, prod-7a, addendum 921; RULED in 920): CL-398 FOLDED onto
    # L86 - the Kraken account holds GBP, so a USD-quoted pair's buy pays
    # Kraken's FX-pair taker rate (20 bps, a floor) for the GBP/USD trade.
    "398": "CR-FX-CONVERSION",
    # F113 (2026-10-26, prod-2f, addendum 916): CL-393 FIXED - the receipt
    # chain's append holds one lock from verify to fsync and the backfill
    # receipts each event once under it (34c5785)
    "393": "CR-ADOPT-AUTHORITY",
    # F58 (2026-10-27, prod-2f, addendum 924): CL-404 FIXED - the receipt chain
    # is a live store (D), untracked, ignored and snapshotted; an out-of-tree
    # anchor that heals a rewind ships off by the gate's rule (954b3e7)
    "404": "CR-LIVE-STORES",
    # F58 (2026-10-27, prod-2f, note under addendum 924): CL-418 FIXED - the
    # anchor no longer imports a store-naming module (governance/live_tree.py,
    # 86a94f9); confirmed in the sealed live lane at 21e165f
    "418": "CR-LIVE-STORES",
    # F106 (2026-10-27, prod-18, addendum 925): CL-411 FIXED - the test plants
    # its charter; the sealed hermetic lane carries history, guards the lane's
    # stores in children and names every failure (fac591de). CL-412 FIXED - the
    # tripwire's label was refuted by the store; a per-event check of the
    # guard's own rule replaces it (fac591de)
    "411": "CR-SEALED-SUITE",
    "412": "CR-SEALED-SUITE",
    # F106 (2026-11-11, A9, addendum 1156): CL-566 FIXED - the f70 re-judge test proves
    # its run wrote nowhere live on the store guard and every store in tmp on the write
    # fence, never on a live mtime. CL-660 FIXED - a guard or fence refusal no longer
    # hangs tempfile on Windows; refused at tempfile's own audit event (cfd9aad6)
    "566": "CR-SEALED-SUITE",
    "660": "CR-SEALED-SUITE",
    # F50 (2026-10-26, prod-18): CL-395 FIXED - one registry reader applies the
    # ruled void list; T2 refuses a void id before pooling; a census holds every
    # reader (db63e00)
    "395": "CR-FORWARD-JUDGE",
    "46": "CR-PREMIUM-AND-BUCKET-ROUTE",
    "74": "CR-PREMIUM-AND-BUCKET-ROUTE",
    "75": "CR-PREMIUM-AND-BUCKET-ROUTE",
    # F15 (2026-10-29, prod-f7, addendum 1002): CL-459 FIXED - holdout-discipline
    # outcomes are excluded from the presence recut by a dated phase re-ruling
    "459": "CR-PREMIUM-AND-BUCKET-ROUTE",
    # CL-481 (2026-11-02, session prod-8a, addendum 1020): a hold verdict chosen
    # with hindsight stands as a record and does not nominate - every judged
    # hold row records its selection basis (`hold_selection`) and the forward
    # intake holds a HINDSIGHT single-name pass. R-CL481-1 self-resolved and
    # PROVISIONAL; the 34 passes already in paper RAISED.
    "481": "CR-PREMIUM-AND-BUCKET-ROUTE",
    # CL-476 (2026-11-02, session prod-f7, F01; RULED by Hussain, R-CL476-1,
    # addendum 1019; built under addendum 1022): the creation judge prices each
    # decision at the venue-executable fill bar by bar, the next close where the
    # series cannot (`fill_convention.FillPlan`), and every judged row records the
    # plan and its gap to the paper twin's fill.
    "476": "CR-JUDGE-FILL",
    # F17 (2026-11-04, prod-92, addendum 1078): CL-07 the creation score reads the
    # programme's count from the pool at the holdout's own length; CL-50 RULED in
    # addendum 1075, one versioned convention record and a check that applies
    # nothing; CL-555 the displayed fit names its scope
    "07": "CR-CREATION-FEEDBACK-CIRCUIT",
    "50": "CR-CREATION-FEEDBACK-CIRCUIT",
    "555": "CR-CREATION-FEEDBACK-CIRCUIT",
    # F27 FAULT-INTAKE (2026-10-26, prod-49): CL-380 FOLDED onto L25 - the door's
    # own gate reads GREEN on a healthy door again (RULED option a+, addendum
    # 868); CL-402 FOLDED onto L25 - the door tests' estate is one moment.
    "380": "CR-FAULT-INTAKE",
    "402": "CR-FAULT-INTAKE",
    # F27 (2026-11-04, prod-c5, addendum 1061): CL-505 FIXED onto L34 - a
    # cluster records the rows its mechanism was written for, and the views
    # print each open row in its own words
    "505": "CR-CLUSTER-STATUS",
    # F02 (2026-10-26, prod-49): CL-396 FIXED - g4 accounts every held-book
    # member once, names each unmeasured one with its cause and records the
    # unmeasured weight share; CL-408 FIXED - one serializer persists it from
    # every writer (ab651c3)
    "396": "CR-GATES-CAN-FAIL",
    "408": "CR-GATES-CAN-FAIL",
    # F02 (2026-10-27, prod-49): CL-409 FIXED - an intraday candidate is folded
    # onto each member's own trading day at its ruled close, a 4h/8h one split
    # exactly into hourly P&L first (adaptive_apex/research/g4_clock.py)
    "409": "CR-GATES-CAN-FAIL",
    # F02 (2026-10-28, prod-49): CL-430 CLOSED - answered by Hussain ("yes", addendum
    # 967): R-CL409-1 not re-opened; four arms measured side by side (e0655e81, 959)
    "430": "CR-GATES-CAN-FAIL",
    # F02 (2026-10-28, prod-49, addendum 977): CL-435 FIXED - g4 holds a member quarter the
    # identity reader reads CONTRADICTED, and the first date after each run (7eaab0dc)
    "435": "CR-GATES-CAN-FAIL",
    # F35 (2026-10-26, prod-8a, addendum 919): CL-394 FIXED - the ruled-by reader
    # refuses a verb its own clause negates and a struck ruling (55056fa); no register row
    "394": FOLDED_DONE,
    # F35 (2026-10-28, prod-e0): CL-413 FIXED - a partial word is scoped to its sentence
    # (`ruling_record.whole_reading`); ids only from ruled sentences; no register row
    "413": FOLDED_DONE,
    # F35 (2026-11-03, prod-e0, addendum 1038): CL-460 FIXED - the CL-132 gate scores each hand label
    # set on the inputs it judged, pinned by vault commit, and lists the live log; CL-498, CL-499 and
    # CL-500 FIXED - the sitting sees a standing ruling, a conditional in a no cell, a deferral
    "460": FOLDED_DONE,
    "498": FOLDED_DONE,
    "499": FOLDED_DONE,
    "500": FOLDED_DONE,
    # F14 (2026-11-03, prod-e0, addendum 1049): CL-487 FIXED - the CLOSE, not the open, sits a day off
    # its row on the crosses from 2010Q4; `series/bar_clock.py` reads which bar a daily OHLC row
    # describes, per quarter, and the AR and EDGE CSV readers estimate on the bars it rebuilds
    "487": FOLDED_DONE,
    # F109 (2026-10-27, prod-c5): CL-406 FIXED - the adopt authority reads negation through the
    # clause reader alone, its own _NEG guard removed; CL-407 FIXED - the commit-prefix test's
    # near-miss differs in its first digit whatever that digit is (5621ae8)
    "406": "CR-ADOPT-AUTHORITY",
    "407": "CR-ADOPT-AUTHORITY",
    # F109 (2026-11-11, A4, addendum 1160): CL-463 FIXED - the gate's REAL arm judges the ledger its negatives
    # were hand-read on, LISTS what moved since and never scores it, reads UNMEASURED on a pin it cannot show,
    # and reads the live adopt history through live_root (39491a58; vault c64c0e3d)
    "463": "CR-ADOPT-AUTHORITY",
    # F109 (2026-11-11, A4, addendum 1160): CL-665 FIXED inside the CL-463 diff (the leftovers rule) - the
    # gate's REAL arm reads the live adopt history through live_root, so a worktree reads the live tree's (39491a58)
    "665": "CR-ADOPT-AUTHORITY",
    # F14 (2026-10-28, prod-8a): CL-410 FIXED - a daily file's clock is read per
    # quarter against its own intraday at the ruled close, and `align` relabels
    # confirmed offsets and returns what it holds (adaptive_apex/series/series_clock.py)
    "410": "CR-SERIES-CLOCK",
    # F03 (2026-10-28, prod-c5): CL-415 FIXED - a symbol's daily file is read against its
    # own 1h file per quarter, on levels where both carry one unit and on the variance
    # ratio of log(daily/1h) where the daily file may be adjusted (adaptive_apex/series/sibling_identity.py)
    "415": "CR-DATA-GATE",
    # F14 (2026-10-28, prod-8a, addendum 972): CL-416 FIXED - the sizer's pair
    # correlations and the seam repair's step 3 read the clock reader's checked
    # dates, an unchecked quarter held, each pair on its own dates (CL-416 ruled, 967)
    "416": "CR-SERIES-CLOCK",
    # F75 (2026-10-28, prod-c5, addendum 974): CL-245 FIXED - the weekly cost job reads
    # its own record of a FINISHED run before it runs (scripts/cost_sensitivity_weekly.py
    # cadence_due); CL-353 (FIXED 2026-10-20, 0f2d6e1, the probe's write-ahead cadence) folded
    "245": "CR-HARNESS-HYGIENE",
    "353": "CR-RELEASE-MODEL",
    # F111 (2026-10-30, prod-07, addendum 1009, the reader change approved under 1007):
    # CL-384 FIXED - a dated note under the SAME addendum ruling the row wins over a
    # RULINGS reading whose quote fell back to the block's first (d9a74e43); no register row
    "384": FOLDED_DONE,
    # F118 (2026-10-30, prod-07, addendum 1014, R-CL474-1 ruled in 1010): CL-474 FIXED - one
    # accepted-RED list with clauses, read by the close and the release gate (fe77e606); no register row
    "474": FOLDED_DONE,
    # F07 (2026-11-02, prod-2f, addendum 1017): L95 CR-HUNT-ALLOCATOR-LEARNER. CL-82 FIXED - the
    # arm key's interval is the token after the symbol and a refusal is availability, never a
    # look; CL-53 FIXED - R-CL-14's split spent as per-arm tier caps (R-F07-1 provisional);
    # CL-48 FOLDED - link 1 built as R-CL48-1 was ruled (764), links 2/4 confirmed (780), link
    # 3's universe class under F87 (796); CL-24 FOLDED - the link measured inert, its family form
    # in shadow behind a registered criterion. CL-475 and CL-488 stay OPEN on one ruling.
    "82": "CR-HUNT-ALLOCATOR-LEARNER",
    "53": "CR-HUNT-ALLOCATOR-LEARNER",
    "48": "CR-HUNT-ALLOCATOR-LEARNER",
    "24": "CR-HUNT-ALLOCATOR-LEARNER",
    # F07 second fold (2026-11-02, prod-2f, addendum 1027): CL-475 and CL-488 FIXED as
    # R-CL475-1 was ruled (1024) - the budget is DAILY, the daily arms at capacity from the live
    # arm table, each sweep spending what the day has left; the preparation waste removed first.
    "475": "CR-HUNT-ALLOCATOR-LEARNER",
    "488": "CR-HUNT-ALLOCATOR-LEARNER",
    # F104 (2026-11-03, prod-2f, addendum 1032): CL-472 FIXED - the loop-stage parser folds a
    # module name bound once to a string into its path chains, so the backup record and the
    # executor's runs ledger (both runs.jsonl) are told apart (60c0688f); no register row
    "472": FOLDED_DONE,
    # F26 (2026-11-03, prod-8a, addendum 1034 and its dated note): CL-465 FIXED as R-CL465-1 was
    # ruled (1039) - the order-race gate runs a Kraken-faithful venue and the no-echo venue at
    # account_sync's K, CL-179's signature read KNOWN_CL179 (161655a0); no register row
    "465": FOLDED_DONE,
    # F124 RSI-FORM (2026-11-03, prod-c5, addendum 1055): CL-485 FIXED as R-CL485-1 was ruled
    # (1030) - r_rsi's docstring names Cutler's RSI and is pinned to the arithmetic; CL-496
    # FIXED - _wilder_rsi counts its seed in bars that move an average; no register row
    "485": FOLDED_DONE,
    "496": FOLDED_DONE,
    # F65 OCCASION-SIZE-LONG-MEMORY (2026-11-03, prod-8a, addendum 1054): CL-203 FIXED as R-CL203-1 was
    # ruled (1046) - the occasion's statistic kept as built with its measured size domain, F59's gate
    # accepted RED on the ruled checks, F65's gate pins the over-size side; no register row
    "203": FOLDED_DONE,
    "522": FOLDED_DONE,   # F132: T2 parses each store once while it is unchanged (addendum 1074)
    "524": FOLDED_DONE,   # F132: T2's order path writes the one order-event journal (addendum 1074)
    "504": FOLDED_DONE,   # F128: five T2 registrations as R-CL504-1 ruled, each spread a 99% bound (addendum 1077)
    # F129 TELEGRAM-ACTIVITY-FEED (2026-11-04, prod-18, addendum 1069): CL-514 FIXED as R-CL514-1 was ruled (1043) - an activity section
    # from the existing records, counts and words only; no register row
    "514": FOLDED_DONE,
    # F129 (2026-11-04, prod-18, addendum 1076): CL-539 the phone copy says what happened, what it means and
    # what is his; CL-540 a loop pages only when the manager could not bring it back; no register row
    "539": FOLDED_DONE,
    "540": FOLDED_DONE,
    # F14 (2026-11-04, prod-18, addendum 1081): CL-518 coarser bars cut by the clock; CL-532 freshness counts series;
    # CL-552 and CL-558 a stopped reference and deflator are not read as current; no register row
    "518": FOLDED_DONE,
    "532": FOLDED_DONE,
    "552": FOLDED_DONE,
    "558": FOLDED_DONE,
    # F04 (2026-11-06, prod-49, addendum 1092): CL-570, CL-571 the range input a rule reads; no family admitted; no register row
    "570": FOLDED_DONE,
    "571": FOLDED_DONE,
    # F142 (2026-11-06, prod-53, addendum 1100): CL-577 the rule programme stands (register row L98 carries its standing
    # work); CL-576 seasonality off FX, as rule scope under R-CL577-1
    "577": FOLDED_DONE,
    "576": FOLDED_DONE,
    # F119 (2026-11-09, amos-assistant, addendum 1101): CL-580 a new hand or rebind may not bind
    # its session to the shared tree (commit d220e9cc)
    "580": FOLDED_DONE,
    # F144 (2026-11-09, prod-8a, addendum 1102): CL-583 builder_of follows addendum 8's walk, so a
    # close-only hand's carried built_by no longer hides a builder who reported after it (commit cb461ef6)
    "583": FOLDED_DONE,
    # F140 (2026-11-09, prod-6c, addendum 1103): CL-591 the gate selector reads every import form and the
    # close indexes the head tree; CL-592 a GREEN is read on an equal closure digest, date-keyed for clock
    # and live-store gates, recorded by promotion and attribution, G skipped once T failed (commit 9b48c0b8)
    "591": FOLDED_DONE,
    "592": FOLDED_DONE,
    # F140 (2026-11-10, prod-6c): CL-598 a worktree landing writes the paths it creates into the shared tree and
    # removes unchanged deleted ones; CL-599 a finished close wakes the assistant, every red carries its cause,
    # a close runs in a clean tree at its pin, and the route reaches a new session at its start (commit 8c6ff884)
    "598": FOLDED_DONE,
    "599": FOLDED_DONE,
    # F140 (2026-11-10, prod-6c, addendum 1106): CL-600 verify without tests runs T's static half only when the
    # submit asks, so the board-wide F91 gate is fast again (commit c169f6ae)
    "600": FOLDED_DONE,
    # F140 (2026-11-10, prod-6c, addendum 1108): CL-601 red_cause is pure and its probe lives in red_cause_probe,
    # so the alerts and executor loops no longer reach the close's machinery (commit c4e906a5)
    "601": FOLDED_DONE,
    # F140 (2026-11-10, prod-6c, addendum 1109): CL-602 a recorded gate row takes its date from key_of, so the
    # date has one owner and the CL-554 gate's date plant fires again
    "602": FOLDED_DONE,
    # F140 (2026-11-10, prod-6c, addendum 1112): CL-606 reuse's hidden reds measured on the shipped lookup; CL-608 the
    # close runner restarts onto its own committed code; CL-609 and CL-610 a cause label names the real commit and
    # reads a layout red ENV; CL-611 the ruled one-time re-run (b1177ca3, dbb92a0d, c413fb5b, bfa73b68)
    "606": FOLDED_DONE,
    "608": FOLDED_DONE,
    "609": FOLDED_DONE,
    "610": FOLDED_DONE,
    "611": FOLDED_DONE,
    # F140 (2026-11-10, prod-6c, addendum 1115): CL-604 no gate GREEN crosses a day, RULED R-CL604-1 (1d778110)
    "604": FOLDED_DONE,
    # F140 (2026-11-10, prod-6c, addendum 1117): CL-607 RULED R-CL607-1, no thinning: the heavy-gate replay is the
    # built and verified work, and the ruling closes the question with no change in code
    "607": FOLDED_DONE,
    # F140 (2026-11-10, prod-6c, addendum 1120): CL-617 a close keeps each red's reason, pytest's own
    # "- <reason>", beside its node in the run file (commit f78ec8c1)
    "617": FOLDED_DONE,
    # F140 (2026-11-11, prod-6c, a note under addendum 1120): CL-628 the child pytest gets a 1000-column terminal,
    # so a red with a long node id keeps its reason (commit 4473ff73)
    "628": FOLDED_DONE,
    # F148 (2026-11-10, prod-6c, addendum 1121): CL-615 a board hand's progress lives in the fix loop's builder
    # log, carried by PreCompact, the start hook and a status line; dead holders reported, never freed
    # (56aad24a, 7a129e8f, a8334b7c; R-CL615-1 and R-CL615-2 RATIFIED)
    "615": FOLDED_DONE,
    # F147 (2026-11-10, prod-3c, addendum 1119): CL-584 a family whose registered grid has ONE point builds a
    # station, stated through the ensemble's own `omitted` route, and a pick of a larger grid is still refused
    # (commit c1e13eb7; R-CL584-1 and R-CL584-2 RATIFIED)
    "584": FOLDED_DONE,
    # F147 (2026-11-10, prod-3c, ~~addendum 1123~~ addendum 1124, corrected 2026-11-10: 1123 is prod-db's F150): CL-614 the one sourced second point (NR4) was refused by the
    # breadth door, so nr7_close stays one point and is paused from data day 2026-11-10, its admission standing
    # (commit e514d39f; R-CL614-1 provisional)
    "614": FOLDED_DONE,
    # F139 hand #2 (2026-11-10, prod-0d, addendum 1126): CL-560 the 28.D attribution reads the closure that
    # selects (gate selection was R-CL591-1, thinning RULED no in addendum 1116); CL-574 the test harness is
    # conftest's imports plus one hop, then import-time edges (R-CL574-1 provisional); CL-623 tools
    # subpackages resolve at any depth (commit e9657313)
    "560": FOLDED_DONE,
    "574": FOLDED_DONE,
    "623": FOLDED_DONE,
    # F139 (2026-11-11, prod-0d, addendum 1128): CL-625 the close selects by the closure alone, CL-554 rule 3
    # having retired the regex, and the nightly's per-cluster look takes the tests one step out (commit a7123a7b)
    "625": FOLDED_DONE,
    # F152 (2026-11-11, A6, addendum 1132): CL-635 the build method is a pointer skill, `.claude/skills/build-method`,
    # that reads addendum 411 and FIX_DRILL.md's order at invocation and holds no copy (commit 625a62d3)
    "635": FOLDED_DONE,
    # F131 (2026-11-11, prod-a1, F131 closing addendum): CL-568 a bound over a one-hour bar by at most 60 s is
    # scored at the next close (R-CL568-1, built by prod-2f, addendum 1093); CL-578 the intraday gate carries
    # its declared state and reads GREEN in a clean copy (addendum 1097)
    "568": FOLDED_DONE,
    "578": FOLDED_DONE,
    # F150 (2026-11-10, prod-db, addendum 1123): CL-620 the write-before-read trap is refused at the tool call,
    # read on the Python a call runs (shell, Write and Edit of a .py file); CL-621 the ledger and the vault
    # registers are copied on every change and a loss pages (f6b1a25e, 9904a536; R-CL620-1, R-CL620-2,
    # R-CL621-1 provisional)
    "620": FOLDED_DONE,
    "621": FOLDED_DONE,
    # F150 (2026-11-11, prod-db, addendum 1136): CL-624 the Write and Edit trap handlers drop their `if` filter,
    # so a .py file written outside the project is judged; probe-proven from a session started after it (4130af0e)
    "624": FOLDED_DONE,
    # F151 (2026-11-11, A7, addendum 1135): CL-632 the close finish notice re-arms itself as an asyncRewake hook
    # in the assistant session (43ce8638); CL-633 the PreToolUse hook leaves a heartbeat that the liveness reader
    # sets against the transcripts (43ce8638); CL-634 the six read-only allow rules ruled in addendum 1133 (5bdc73e4)
    "632": FOLDED_DONE,
    "633": FOLDED_DONE,
    "634": FOLDED_DONE,
    # F154 (2026-11-11, A6, addendum 1137): CL-646 the session-start hook tells every session but amos-assistant
    # to start a build with /build-method and to bring its asks of Hussain to amos-assistant (addendum 1134);
    # CL-647 its budget cut counts the clause notice before the text is said to fit (commit d89358cd)
    "646": FOLDED_DONE,
    "647": FOLDED_DONE,
    # F35 (2026-11-11, A8, addendum 1140): CL-638 the record route closes the open part of a partly ruled row
    # with the addendum's newest whole ruling that closes in its own words (commit b905c605)
    "638": FOLDED_DONE,
    # F72 (2026-11-11, A9, addendum 1139): CL-530 an IBKR read the gateway refused raises instead of reading
    # empty; the gateway's session word is recorded and paged; refuted past OK runs voided by evidence (8bf8c42e)
    "530": FOLDED_DONE,
    # F133 (2026-11-11, A5, addendum 1138): CL-527 catalogue admission reads the holdings ROW (a security
    # identifier's own check digit) and the venue listing for a US spelling, and withdraws the approvals it
    # refuses; CL-528 a pair whose base equals its quote is refused (2d6c033c; R-CL527-1..3, R-CL528-1 RATIFIED)
    "527": FOLDED_DONE,
    "528": FOLDED_DONE,
    # F134 (2026-11-11, A7, addendum 1142): CL-534 the carried-decision reader grades every order a delayed
    # twin carries across a call as one token, from the consumed-bars record and the trade rows; CL-651 the
    # delayed twin records a converted decision whose bar left the window as expired (6077058a)
    "534": FOLDED_DONE,
    "651": FOLDED_DONE,
    # F153 (2026-11-11, A6): CL-541 a fine fill is carried onto the judged series' level by the fine feed's
    # return over the delay window, never priced at the other feed's level (86775ac6, vault e927fbc)
    "541": FOLDED_DONE,
    # CL-654 a daily bar is due when R-TB-4 holds it, by bar_refresh.daily_close (9483a973, vault 01df20c)
    "654": FOLDED_DONE,
    # F153 (2026-11-11, A6, addendum 1164): CL-520 the counted re-run on the same consumed window with only
    # the delay changed and the T1 re-entry admission record (949fc405, 4fa37000); CL-521 the live bar loop's
    # ruled IOC order module, T2 --live retired for sub-day (3ca38e5e, 4845c66d; R-CL521-4 provisional);
    # CL-629 broker bar readers, the derived bound and the bar loop in shadow (86775ac6, 9483a973, 3ca38e5e)
    "520": FOLDED_DONE,
    "521": FOLDED_DONE,
    "629": FOLDED_DONE,
    # F20 (2026-11-11, A4, addendum 1141): CL-556 one unreadable line in a store GROUNDED reads is named, never
    # raised and never an accusation, and the step cannot end the nightly; CL-650 a .CC citation reads its plain
    # screen verdict through G34's declared suffix (build commit 847a9cf7)
    "556": FOLDED_DONE,
    "650": FOLDED_DONE,
    "557": FOLDED_DONE,   # F132: the tester asks the vendor for its own closed bars (addendum 1145)
    "595": FOLDED_DONE,   # F132: the F132 gate runs in either sealed lane on frozen inputs (addendum 1145)
    "648": FOLDED_DONE,   # F155: the close reads its lane's own report; a lane-deselected tail is not a red (addendum 1144)
    # F125 (2026-11-11, A3, addendum 1146): CL-486 the forward replay reads the params the scope injected and
    # the inputs the judge registered, point and station, and blocks a leg whose input is absent or stale (0e571f0d)
    "486": FOLDED_DONE,
    # F157 (2026-11-11, A5, ~~addendum 1148~~ addendum 1150, corrected the same day: A6 took 1148): CL-653 the serial-only set has one owner (suite_lanes.SERIAL_ONLY,
    # each entry's measured basis) and every runner that keeps an entry out of its pool runs it serially after (d52245c4)
    "653": FOLDED_DONE,
    # F135 (2026-11-11, A8, addendum 1152): CL-536 T2 asks the venue by client id about every order whose
    # existence is unknown, books what it holds and lifts the hold on what is absent; IBKR orders carry cOID (7b9af242)
    "536": FOLDED_DONE,
    # F156 (2026-11-11, A8, addendum 1161): CL-652 a forex or commodity approval names the ruling that covers
    # that instrument, and the standing register is corrected with no bucket moved (21292434)
    "652": FOLDED_DONE,
    # F149 (2026-11-11, A1, addendum 1162): CL-618 a blind read agrees on the file, the class recorded beside it
    # (prod-3d, 19007f01); CL-619 the close starts a separate-session blind read, advisory (1c33b09a); CL-630 the
    # §46.7 guard reads code, with a shrink-only exemption (prod-3d, 67207523; vault 96375c83)
    "618": FOLDED_DONE,
    "619": FOLDED_DONE,
    "630": FOLDED_DONE,
    # F91 (2026-11-11, A2, addendum 1153): CL-639 a row ruled in part whose open part waits on the build's own
    # measurement no longer blocks that build's claim (claim_readiness); CL-640 a claim on a module constant
    # guards it in either spelling (fold_claims.name_key) (f5ee32d6)
    "639": FOLDED_DONE,
    "640": FOLDED_DONE,
    # F160 (2026-11-11, A10, addendum 1151): CL-658 a free session is handed the next cluster of an approved
    # batch in --waves order, and the worktree and the hand with its tree are one act (tools/dispatch.py) (2c408339)
    "658": FOLDED_DONE,
    # F27 (2026-11-11, A4, addendum 1154): CL-641 one YES-lead predicate for every reader of the ruling
    # cell; CL-642 the door's hand records its tree and line; CL-645 one build-wave computation behind
    # --status and --waves; CL-657 one cluster-number space and door lock across worktrees (b53f3d9c)
    "641": FOLDED_DONE,
    "642": FOLDED_DONE,
    "645": FOLDED_DONE,
    "657": FOLDED_DONE,
    # F22 (2026-11-11, A2, addendum 1163): CL-546 an absent paper registry or T2 status reads ABSENT on
    # the tier line, never 0; CL-644 a git that cannot answer names why, in the one git environment;
    # CL-659 the store freeze serves stores from a disk snapshot; CL-661 the pre-sample driver removes
    # its scratch and restores the loop module (c86d3ad1)
    "546": FOLDED_DONE,
    "644": FOLDED_DONE,
    "659": FOLDED_DONE,
    "661": FOLDED_DONE,
    # F159 (2026-11-11, A1, addendum 1149): CL-656 the commit, claim and close routes refuse an act while
    # another live session runs under the same name, as ruled in addendum 1147 (2154f378; vault 914e2f7a)
    "656": FOLDED_DONE,
    # F100 (2026-11-11, A5, addendum 1157): CL-462 every pytest the vault-readers gate spawns pins
    # --confcutdir to the repository, and a run that tested nothing exits the ruled harness code (97dbb742)
    "462": FOLDED_DONE,
    # F142 (2026-11-11, A3, addendum 1158): CL-622 the rule programme's coverage counts a rule only where the
    # hunt runs it on the day asked (0d095cbd); CL-662 the breadth tool's theme map and admission book read the
    # hunt pause, R5's record as ruled (12856a7f; vault d018edf4)
    "622": FOLDED_DONE,
    "662": FOLDED_DONE,
    # F158 (2026-11-11, A9, addendum 1165): CL-655 the VRP path cache serves a path only for the series and
    # the VIX dict it was computed from, through _series_slot, shared with _ema (74b4e29d; vault c7104693)
    "655": FOLDED_DONE,
    # F160 (2026-11-12, A10, addendum 1166): CL-667 the dispatcher hands at the owner's accepted close submit,
    # every hand under one hand_lock, and a red that comes back stays on its owner's start text (4d2095f3; vault c1cda40)
    "667": FOLDED_DONE,
    # F160 (2026-11-12, A10, addendum 1168): CL-668 a close belongs to ONE board hand: it names its hand at submit,
    # and an older close is placed by its session and the hand's window, never by cluster key (555209a5; vault 4919207)
    "668": FOLDED_DONE,
    # F160 (2026-11-12, A10, addendum 1169): CL-669 the pick honours the ruled tier gate (tier 3 is research only
    # while a ready tier-1/2 cluster is unfinished); CL-670 nothing else is built while an ALONE cluster builds
    # (ea06b2b1; vault 483ab1c)
    "669": FOLDED_DONE,
    "670": FOLDED_DONE,
    # F17 (2026-11-13, A6, addendum 1188): CL-671 a ruled convention version keeps the cell's scope
    # (family_scope.cell_convention), so the creation judge and the forward derive one point (4b82fe69; vault 929560e)
    "671": FOLDED_DONE,
    # F117 (2026-11-13, A2, addendum 1191): CL-414 the store censuses read a live store in a fixture folder
    # (loop_stages.census_walks / census_excludes, all four censuses); CL-419 a governance table is not a learning
    # read (NOT_LEARNING_PREFIXES) (2562ac3b; vault 68515575, a1117b9a)
    "414": FOLDED_DONE,
    "419": FOLDED_DONE,
    # F169 (2026-11-13, A2, addendum 1191; R-CL686-1 RULED): CL-686 the residue rows are listed once in
    # config/vintage_residue.jsonl and read by no one through read_vintages (8ed902d0; vault a1117b9a)
    "686": FOLDED_DONE,
    # F141 (2026-11-13, A6, addendum 1193; R-CL575-1 RULED): CL-575 the library is retired, its earlier looks are
    # counted from a frozen record that fails closed, and both files sit in the legend folder (c660e4e2; vault 60ba40b)
    "575": FOLDED_DONE,
    # F22 (2026-11-13, A5, addendum 1194): CL-698 the DONE index reads history once per graded revision
    # (edba2e4d); CL-699 and CL-700 the one-point-station and averaged-trading gates run under
    # t0_parity.hermetic_aux and stop reading the live aux root (b23b1235); vault 5a3cdf0
    "698": FOLDED_DONE,
    "699": FOLDED_DONE,
    "700": FOLDED_DONE,
    # F126 (2026-11-13, A8, addendum 1187): CL-489 J1-1 and J1-3 read an order EXECUTED while shut,
    # per order, a missing order id is class 3, J1-3 counts HOLIDAY as shut (R-CL489-1; acf329b0;
    # meridian-reference 6f1a8f6; vault cd32514)
    "489": FOLDED_DONE,
    # F122 (2026-11-13, A8): CL-466 the PROVISIONAL label is off every sized basis, citing R-CL466-1
    # (ruled in addendum 1008); no mechanism changed (92ad88bb; vault 482b52a)
    "466": FOLDED_DONE,
    # F87 (2026-11-13, A8): CL-295 the occasion must also hold on the labeller's own last depth bars,
    # else STALE_EVIDENCE; CL-714 the raised row carries labeller_version; D7 section 3.2 built (7c543daa; vault a5b3ec5)
    "295": FOLDED_DONE,
    "714": FOLDED_DONE,
    # F48 (2026-11-13, A8, addendum 1212): CL-173 a cited file HEAD holds that the index lacks is a staged
    # DELETION the plain commit would make, refused as that for every addendum, named or not (d496debe; vault a0ad2b4)
    "173": FOLDED_DONE,
    # F79 (2026-11-13, A5): CL-277 a terminal IBKR stock fill's commission is read in the price's
    # unit on the read T2 makes, or withheld with its reason (bc732042, 5fc2f30e; vault 3d629e3)
    "277": FOLDED_DONE,
    # F166 (2026-11-13, A7, addendum 1215): CL-387 and CL-389 a harness drives one creation-loop stage with
    # station 1's stores and its cached context inside its scratch (loop_sandbox.station_one_stores; 732d4ed7)
    "387": FOLDED_DONE,
    "389": FOLDED_DONE,
    "682": FOLDED_DONE,   # F167: a hand's committed research notes carried on the record; release/withdraw read them (addendum 1213)
    "537": FOLDED_DONE,   # F137: release estates owned, removed when their run ends, swept when the owner is dead (1a2f26db, addendum 1216; vault 8f8c706)
    "687": FOLDED_DONE,   # F170: a shadow promotion is applied at the next allocating tick, read from the ledger (7b5b0979, addendum 1221; vault 899a744)
    "711": FOLDED_DONE,   # F85: a schedule declares its spread statistic; the drift reader compares like with like (feb4119f, addendum 1219; vault 7b55694)
    "717": FOLDED_DONE,   # F182: the live disk's free space is sampled and a filling disk pages LIVE DISK FILLING (0070d78b, addendum 1218; vault 4f44ab6)
    "701": FOLDED_DONE,   # F91: a waiting ALONE claim reserves its place; a new claimant waits behind it (24c2fdb5, addendum 1220; vault de88563)
    "719": FOLDED_DONE,   # F01: the regime-lag door scoped to regime-label consumers, vacuous with its reason elsewhere (9e5049c7, addendum 1223; vault 79f7fb8)
    "715": FOLDED_DONE,   # F01: by retirement, the judge no longer reads the class dial that read the holdout (9e5049c7, addendum 1223; vault 79f7fb8)
    "721": FOLDED_DONE,   # F01: the point-in-time replay recorded inside the judge on the judged object, reservation at first visit; record-only by ruling (be63db59, addendum 1231; vault ae98734)
    "722": FOLDED_DONE,   # F184: T1 forward expectation EB_HC recorded in the forward judge with an EB_HC stop-out shadow, basis flip left as a ruling (939e178c, addendum 1260; vault abf23d4)
    "724": FOLDED_DONE,   # F38: the re-judge's class-dial seed and DIAL_UNSEEDED refusal retired, the judge reads no dial since CL-719 (f9f3313c, addendum 1237; vault 63cd27e)
    "732": FOLDED_DONE,   # F98: three standing-loop row readers (dispatcher, focus_allocator, nightly_task) read through jsonl_rows.lines, census green (d702ec8c, addendum 1246; vault d3a3a2e)
    "582": FOLDED_DONE,   # F49: the gate's I1 graded per seed, pooled over its eight worlds as I2 already was; per-world counts recorded, not graded; plant P8 (496c862f, addendum 1245; vault c508b5f)
    "723": FOLDED_DONE,   # F34: HC.store_liveness reads a record of stores retired on purpose, in force from the adopted release carrying the retiring commit (6f7d0575, addendum 1238; vault 4ba959d)
    "685": FOLDED_DONE,   # F168: the Monday five-count trading ladder heads the activity account, timing and hold apart (11fe83fb, addendum 1253; vault 82f97b46)
    "683": FOLDED_DONE,   # F168: the trading constraint read from a weekly record, a path-derived pipeline class, the 60% floor (0b24ff89, addendum 1263; vault 40daa08d)
    "684": FOLDED_DONE,   # F168: earned authority written into the delegation file, read and enforced by the rulings sitting; nothing graduates today (bc584827, addendum 1268; vault 7c56b855)
    "740": FOLDED_DONE,   # F53: S1-7 read by Rule A as ruled (84c4265d, addendum 1269; vault fa9e9ec)
    "745": FOLDED_DONE,   # F53: the section 42 criteria version checked against a fingerprint (84c4265d, addendum 1269; vault fa9e9ec)
    "747": FOLDED_DONE,   # F53: the M14 gate re-run weekly into data/gate (84c4265d, addendum 1269; vault fa9e9ec)
    "746": FOLDED_DONE,   # F53: the three section 42 instruments (S1-1, S1-5, S1-6) read as ruled (7c20d02f, addendum 1276; vault 8edcefa)
    "738": FOLDED_DONE,   # F06: every hold trial carries F06's regime label and one-member cluster; CL-612's two by-name exclusions removed (3f252a88, addendum 1273; vault 9391298)
    "758": FOLDED_DONE,   # F06: a multi-name hold trial carries the POOLED regime label counted by R-SUM, ratified 09c2797a (69b437ad, addendum 1285; vault 2b59f793)
    "750": FOLDED_DONE,   # F91: the rulings sitting read at the live root by the claim route, the board, the dispatcher and assignment health; a behind tree is told to sync (cb7dae30, addendum 1272; vault bd4bcd5)
    "770": FOLDED_DONE,   # F91: a register row whose Status cell reads OPEN never counts as folded; the twenty unowned rows read against the code, four FIXED, sixteen re-clustered by mechanism (74a919d0, addendum 1288; vault 8c3b193)
    "772": FOLDED_DONE,   # F91: the leftover check reads what a tag CLAIMS: a struck id, a RULING on an OPEN row whose cell reads NOT_OWED, a FIXED outside the build's diff (0fb27406, addendum 1306; vault eabcf28)
    "773": FOLDED_DONE,   # F91: the nightly names LEFTOVER_LOST, every addendum from 700 on whose LEFTOVERS block holds an untagged line or an inactive id, in shadow (0fb27406, addendum 1306; vault eabcf28)
    "826": FOLDED_DONE,   # F91: a recorded row move is re-pointed through correct_move, refused unless the board records the named target; the wrong target loses its credit (eb57ace6, addendum 1309; vault 603078f)
    "818": FOLDED_DONE,   # F91: the nightly names STOPPED_HOLDER from the session registry, UNMEASURED with no LIVE entry, no silence threshold (6163cc29, addendum 1312; vault 603078f)
    "775": FOLDED_DONE,   # F01: PBOResult.stochastic_dominance (the sign of the degradation under a dominance name) retired with its before-and-after, 1,138 of 1,138 stored blocks equal; name reserved in pbo.RETIRED_FIELDS (9b741e1d, addendum 1318; vault f3d4271)
    "843": FOLDED_DONE,   # F91: closed by ruling, nothing built: R-CL843-1 (A), the status quo (ledger note 57e33e0c); suspect-then-confirm FAILED its pre-registration (930bd83b); vault 37d8736
    "771": FOLDED_DONE,   # F202: an OPEN register item no cluster can own is named by fold_clusters.unowned_items, fails --check and reaches the nightly; all 45 read against the code and carried or closed (25f3d4dd, 6ae57594, addendum 1290; vault 56492ba)
    "749": FOLDED_DONE,   # F104: the off-site remote restored monthly, not only pushed to: cloned back, the acknowledged head found, every object fsck'd (82eea8fa, addendum 1274; vault c19b24b7)
    # F79 (2026-11-13, A5): CL-713 venue telemetry's fee in bps in one unit, or None where the
    # unit is not established (d682950f; vault d98f5a8)
    "713": FOLDED_DONE,
    # F76 (2026-11-13, A6, addendum 1205): CL-247 the coverage map carries addendum 1005's ruled exclusion
    # and re-asks only when its premise fails (50c73c6f; vault 6e559846). CL-246 is NOT folded: its bars wait
    "247": FOLDED_DONE,
    # F178 (2026-11-13, A3, addendum 1203): CL-704 the G6-2 bound is taken once over the pre-registered
    # 1,260-bar window and the allocator refuses any holder not SIZED (RULED addendum 1198; e184463c; vault 864624d)
    "704": FOLDED_DONE,
    # F191 (2026-11-16, A3, addendum 1240): CL-730 one hand per session at the writer: assignments.hand refuses a
    # session holding a busy hand, the door's draft says OWNER_BUSY, the nightly names EXTRA_HANDS (0d9e3b85; vault 102f84f)
    "730": FOLDED_DONE,
    # F181 (2026-11-16, A3, addendum 1232): CL-716 G6-2 gates SCALE, the ramp and any T2 order above the pilot
    # refuse until it is met; pilot slots read the floor only (RULED, note under addendum 1231; 78942a67; vault 2b28a5f)
    "716": FOLDED_DONE,
    # F172 (2026-11-16, A10, addendum 1241): CL-692 one cluster per context window, enforced at the claim:
    # a second BUILD claim in one context is refused, routed to Hussain, under his switch (bd42c7ad, 3077a2e2; vault fdd7e8e)
    "692": FOLDED_DONE,
    # F190 (2026-11-16, A10, addendum 1259): CL-728 the ask run budget is read as the CLI's stop trigger: budget stops
    # from the result subtype, each answer row records its overshoot, the budget plant reads no crash as a catch (93c26677; vault 1feb772)
    "728": FOLDED_DONE,
    # F118 (2026-11-17, A7, addenda 1261 and 1266): CL-469 mc_cl351's J5 read SOLO (RULED, 5d4ffcda); CL-612 hold
    # rows excluded by name from F06's keys and label until CL-738 (RULED, ba6d307e); CL-753 the carried set
    # follows the fold (e0ba364c). Vault 6e22a96, 751a46f
    "469": FOLDED_DONE,
    "612": FOLDED_DONE,
    "753": FOLDED_DONE,
    # F118 (2026-11-18, A7, addenda 1275, 1293 and 1300): CL-550 and CL-627 a git failure inside a gate's own scratch
    # repository exits HARNESS_ERROR_RC, not RED (a7f181ff); CL-587 the live-lane tests resolve the tree they answer for
    # (dfdac2f1). Carries retired 9af1181e after promotion 300370030ba9 read them passing. Vault 7220412, 3942d843
    "550": FOLDED_DONE,
    "627": FOLDED_DONE,
    "587": FOLDED_DONE,
    # F164 (2026-11-18, A7, addendum 1293): CL-819 test_a checks the scripts a backticked command runs and a slash
    # command's skill file, never the whole command (dfdac2f1, in promotion 300370030ba9; never carried). Vault 3942d843
    "819": FOLDED_DONE,
    # F118 (2026-11-18, A7, addendum 1319): CL-842 tools/carried.py reads any checkout's line ending and writes LF;
    # CL-841 the commit route refuses a fold that leaves a stale promotion carry (12399568; never carried). Vault 08b034b7
    "841": FOLDED_DONE,
    "842": FOLDED_DONE,
    # F118 (2026-11-16, A7, addenda 1250 and 1255): release-gate clearing. CL-565 mc_cl404 H1 read after the next sync
    # (RULED, f66eab7c); CL-626 mc_f57 CURRENCY-BLIND on a structural line (RULED, d93dff5a); CL-585 and CL-586 the
    # CL-460 pin (084b0b47); CL-735 mc_f93 I8 reads the gap text (provisional, 26dded17); CL-596 the import closure
    # subtracts its environment's injection (bd26702e); CL-597 the smoke budget (990db074); CL-551 the noop world
    # re-isolated (cc1d7a1f); CL-562 mc_f100 budgeted (6de01f41); CL-547 fixed by 472fafc7 (F179 / CL-709);
    # CL-579, CL-589, CL-590, CL-613 fixed earlier in this cluster (addendum 1107, 117b3378, 0dd3c2c4).
    # Vault 14d259e, 3f67dc2 (and the earlier cells for 579, 589, 590, 613)
    "547": FOLDED_DONE,
    "551": FOLDED_DONE,
    "562": FOLDED_DONE,
    "565": FOLDED_DONE,
    "579": FOLDED_DONE,
    "585": FOLDED_DONE,
    "586": FOLDED_DONE,
    "589": FOLDED_DONE,
    "590": FOLDED_DONE,
    "596": FOLDED_DONE,
    "597": FOLDED_DONE,
    "613": FOLDED_DONE,
    "626": FOLDED_DONE,
    "735": FOLDED_DONE,
    # F45 (2026-11-16, A10, addendum 1247): CL-397 a bare name also names a file at the repository root, judged by git;
    # CL-581 a struck citation is retracted, named and never refused, and no basis for VERIFIED (52770769; vault 79ce2eb)
    "397": FOLDED_DONE,
    "581": FOLDED_DONE,
    # F120 (2026-11-16, A6, addendum 1242): CL-726 the health nightly ends itself and its tree at its task's
    # own limit, and a failed or missing night pages P1 (f568f4be, a993a441; vault a328caf)
    "726": FOLDED_DONE,
    # F80 (2026-11-13, A9, addendum 1201): CL-280 an IBKR Flex statement closes the capture hole its own period
    # covers, its fills held and its window recorded; CL-712 the venue book reads every held IBKR fill in the
    # venue's own form (586d0d8d; door a6ac2f38; vault b7733104, a35d754)
    "280": FOLDED_DONE,
    "712": FOLDED_DONE,
    # F140 (2026-11-12, A10, addendum 1171): CL-673 a ruled re-run starts at the working-line tip; CL-674 a red's
    # probe window ends at the pinned head, so ENV means green at the pin; CL-675 submit pins the working-line tip
    # (86a323c8, bd47bcf2; vault da3800f, 7cd42b9)
    "673": FOLDED_DONE,
    "674": FOLDED_DONE,
    "675": FOLDED_DONE,
    # F140 (2026-11-12, A10, ledger addendum of this date): CL-677 the close runs the tests that scan a changed
    # file's folder; CL-678 a fault's class may not land before its vault row (172cbc3a, ab4d5f66; vault dbd4611)
    "677": FOLDED_DONE,
    "678": FOLDED_DONE,
    # F58#2 (2026-11-12, A4, addendum ~~1175~~ 1176 (1175 is A10's F140)): CL-636 a live store born after the untrack act is ignored at birth (a
    # leaving-prefix line) or by the next night (the nightly's local exclude); CL-637 the splice keeps every byte
    # outside the block on a CRLF copy (98c9ca89; vault 075a59b)
    "636": FOLDED_DONE,
    "637": FOLDED_DONE,
    # F138 (2026-11-12, A9, ledger addendum of this date): CL-538 the order tag carries a registered strategy id
    # verbatim (parsed from the right) and a venue fill attributes through the order journal (d24dfd3a; vault 72f94fd)
    "538": FOLDED_DONE,
    # F138 (2026-11-12, A9, same addendum): CL-680 no runner re-tags or strips a strategy id (6d6e2841; vault 784c0f1)
    "680": FOLDED_DONE,
    # F114 (2026-11-13, A9, ledger addendum 1183): CL-399 ISUS's measured gaps are six sentences and a
    # schedule refuses one string of them; CL-688 the parameter set and the intraday profile refuse it too
    # (e57bf3be; vault 15a4d72)
    "399": FOLDED_DONE,
    "688": FOLDED_DONE,
    # F162 (2026-11-13, A3, ledger addendum 1185): CL-666 CLOSED BY RULING, nothing built - no time limit and no
    # cap for re-entrants; the G6-2 control is decided once, for every holder, under CL-704 (05e89054, 27b309fe;
    # vault e87f70e)
    "666": FOLDED_DONE,
    # F160 (2026-11-12, A10, ledger addendum of this date): CL-681 a build-order hold is worded as one, never as a
    # ruling hold (d81ca782; vault 4a71807)
    "681": FOLDED_DONE,
    # F98 (2026-11-12, A2, addendum 1179): CL-544 a hard stop's NUL tail no longer stops a loop's reader
    # (A7, 0ed2d5ce, 87bb1072, f2ca5601); CL-672 a guarded line reader keeps the row glued onto that residue
    # (2d833e06; vault 614c0d4)
    "544": FOLDED_DONE,
    "672": FOLDED_DONE,
    # F125#2 (2026-11-12, A3, addendum 1173): CL-663 a point pass stores its judged params at admission (refused on a
    # mismatch), the fallback reads the ruled convention version, T1 holds a leg on a T0-pin drift or a moved
    # derivation, consumed aux inputs are recorded (10b4bb36; vault 3074e6b)
    "663": FOLDED_DONE,
    # F161 (2026-11-13, A4, addendum 1190): CL-664 a gate run's and a suite run's scratch goes with the run: one
    # owned root per gate run (release_gates) and per pytest session (conftest), removed with the run by a removal
    # that clears git's read-only files and reports what it left (c60a0de9; vault 849b5fce, aa6838ca)
    "664": FOLDED_DONE,
    # F110 (2026-11-13, A4, addendum 1182): CL-381 the learned ledger's gate enforces signed CR-007's five conditions
    # and re-derives each change from the ledger rows its receipt names; lessons are no longer published and the
    # focus allocator's focus-set changes are chained as change receipts (4e2606c7; vault fd30564)
    "381": FOLDED_DONE,
    # F164 (2026-11-13, A7, addendum 1181): CL-679 CLAUDE.md is a short structured core, its old text verbatim in
    # CLAUDE_DETAIL.md and POINTERS.md, with a per-prompt pointer hook and the where skill (243d1fb3; vault 4dcaf51;
    # the unruled steps are CL-691)
    "679": FOLDED_DONE,
    # F165 (2026-11-13, A7, addendum 1186): CL-386 the M11 harness records its planted paper trades into a folder
    # of its own and the 41 exemptions that hid them are deleted (6a45c7a3; vault ab03c1f; the residue is CL-702)
    "386": FOLDED_DONE,
    # F96 (2026-11-12, A3, addendum 1180): CL-483 a cache file's vintage ledger lives beside the FILE, so a temporary
    # cache carries its own ledgers and the subfolder stores stop sharing the loop series' (1a10eaf4; the residue is
    # CL-686); CL-333 the f43 resolver pin skips on its own series files, never the cache folder (1a10eaf4; vault 32b3bd8)
    "483": FOLDED_DONE,
    "333": FOLDED_DONE,
    # F119 (2026-11-11, A1, addendum 1143): CL-643 a name Claude Code generated binds no hand: the start hook
    # declines it and every act written under a session name asks who runs it (14d23e60, a037151a); CL-649
    # the nightly reads Session-Observed against Commit-Session, HC.governance.session_identity (037c56ee)
    "643": FOLDED_DONE,
    "649": FOLDED_DONE,
    # F119 (2026-11-10, prod-8a, addendum 1118): CL-594 every session branch has an exit through the one
    # worktree tool (a landed one is cleared, an unlanded one parked, never deleted); CL-605 one gate runs in
    # an estate copy at a snapshot of a session's tree (tools/worktree.py gate; commit b8eacb1c)
    "594": FOLDED_DONE,
    "605": FOLDED_DONE,
    # F146 (2026-11-10, prod-8a, addendum 1111): CL-603 citation containment is lexical, so a tracked file
    # under a junctioned artifacts/ resolves in a close worktree and a release (commit c9d47ddf)
    "603": FOLDED_DONE,
    # F145 (2026-11-09, prod-8a, addendum 1104): CL-593 no test or gate starts a real claude run: the alerts
    # cycle defaults to no live plants and ask.guarded_run refuses inside a test process (commit 6540ec45)
    "593": FOLDED_DONE,
    # F10 (2026-11-09, prod-8a closing codex-f10-20261106's build, addendum 1094): CL-529 T2-origin
    # registration refusals reach the digest; CL-531 traded-series freshness at the report day;
    # CL-553 stale venue measurements read SKIPPED; CL-561 spread states in exchange ticks
    # (commits a1feed3c, 760ad3dd); onto L67 CR-COST-KNOWLEDGE-AND-BOUNDS, no new register row
    "529": FOLDED_DONE,
    "531": FOLDED_DONE,
    "553": FOLDED_DONE,
    "561": FOLDED_DONE,
    # F89 (2026-11-06, prod-55, addendum 1090): CL-299 the turn-of-month rule earns E15a's window; CL-569 in trading days and hunted on daily bars only; no register row
    "299": FOLDED_DONE,
    "569": FOLDED_DONE,
    # F140 (2026-11-06, prod-18): CL-572 the close queue; CL-573 check G runs what its reading uses, for this cluster's commits; no register row
    "572": FOLDED_DONE,
    "573": FOLDED_DONE,
    # F131 (2026-11-03, prod-e0, addendum 1059): CL-517 FIXED - the first sub-day family
    # (intraday momentum) on a session clock, scoped as ruled (R-CL517-1) and priced from
    # minutes at the declared bound (R-CL517-2); CL-519 FIXED in the same diff - a 4h/8h
    # bar's close instant is one hour after its stamp
    "517": FOLDED_DONE,
    "519": FOLDED_DONE,
    # F21 (2026-11-13, A5, addendum 1184): CL-360 a cited prefix is resolved among commits and an ambiguous one is
    # named; CL-453 the merge-forward holds the appenders' lock through its rename; CL-533 the commit route imports
    # the tree it lands (98286774; vault 02e6d7b)
    "360": FOLDED_DONE,
    "453": FOLDED_DONE,
    "533": FOLDED_DONE,
    "554": FOLDED_DONE,   # F139: the test selector, the gate record and the durations store (prod-2f, addendum 1079)
    # F118 (2026-11-04, prod-f7, addendum 1080; prod-07's rows CL-436 to CL-450 with them): the release gate's reading, budgets,
    # slots and record, the promotion's history carry, and each stale gate's section 46.3 repair
    "421": FOLDED_DONE,
    "422": FOLDED_DONE,
    "423": FOLDED_DONE,
    "424": FOLDED_DONE,
    "425": FOLDED_DONE,
    "432": FOLDED_DONE,
    "436": FOLDED_DONE,
    "441": FOLDED_DONE,
    "444": FOLDED_DONE,
    "445": FOLDED_DONE,
    "449": FOLDED_DONE,
    "450": FOLDED_DONE,
    "461": FOLDED_DONE,
    "468": FOLDED_DONE,
    "470": FOLDED_DONE,
    "471": FOLDED_DONE,
    "477": FOLDED_DONE,
    "478": FOLDED_DONE,
    "515": FOLDED_DONE,
    "526": FOLDED_DONE,
    "535": FOLDED_DONE,
    "542": FOLDED_DONE,
    "543": FOLDED_DONE,
    "548": FOLDED_DONE,
    "549": FOLDED_DONE,
    "563": FOLDED_DONE,
    "564": FOLDED_DONE,
    "567": FOLDED_DONE,   # F118 (2026-11-06, prod-f7): check G attributes a gate absent at the fold's base
    # F84 (2026-11-13, A7, addendum 1192): CL-287 the quote sampler counts a sample by the SESSION its quote
    # belongs to, the venue calendar at the stamp minus the grade's delay (d931b7e7; vault 2fe53cba)
    "287": FOLDED_DONE,
    # F35 (2026-11-13, A9, addendum 1189): CL-703 a ruling that holds a row's question to a named occasion is the
    # record state DEFERRED, not asked and not handed; CL-221 recorded so (aeebc572; vault f4021ae, 2fff213)
    "703": FOLDED_DONE,
    # F35 (2026-11-13, A9, addendum 1195): CL-707 the board's views read the dispatcher's held set (cff33430;
    # vault 2fff213)
    "707": FOLDED_DONE,
    # F150 (2026-11-13, A2, addendum 1196): CL-708 the write-before-read trap resolves the names the text
    # DETERMINES, so a source and destination bound to one path under two names is refused (b3ba5815)
    "708": FOLDED_DONE,
    # F127 (2026-11-13, A4, addendum 1198): CL-494 the funnel measures the hunt and sets nominations
    # apart (creation_route.pass_kind); CL-495 the paper trail's due set is the g3 ledger's own
    # predicate (g3_resolution.registers) (35ef28e0; vault 7da9be6)
    "494": FOLDED_DONE,
    "495": FOLDED_DONE,
    # F179 (2026-11-13, A4, addendum 1204): CL-709 the funnel's dated reads read each judgement ledger
    # whole (creation_funnel._ledger_rows); the byte tail bounds only the count-bounded cells read
    # (472fafc7; vault 4138db1)
    "709": FOLDED_DONE,
    # F38 (2026-11-13, A2, addendum 1214): CL-135 the counterfactual re-judge seeds every class
    # regime-lag dial in the parent before the pool, from the sorted universe; workers only read it
    # and refuse an unseeded class (afdd7693; vault f07adee)
    "135": FOLDED_DONE,
    # F180 (2026-11-13, A4, addendum 1208): CL-710 the hold route writes g3 through
    # judge.g3_persisted_fields, so a later hold prediction registers and resolves over its
    # own denominator (a084825f; vault 48a0279)
    "710": FOLDED_DONE,
    # F27 (2026-11-13, A9, addendum 1211): CL-705 a Where cell's backticked path is read whole, so a .jsonl
    # store can be a row's owner; fold_clusters.row_modules reads through where_paths (daf9f84a; vault 87a8add)
    "705": FOLDED_DONE,
    # F175 (2026-11-13, A4, addendum 1217): CL-696 researched, nothing built. No exit variant helps the
    # reversion rules: time exits and a 2-sigma stop all lower Sharpe on 330 instruments. R-CL696-1 is
    # PROVISIONAL (65cad264; vault 7b13511)
    "696": FOLDED_DONE,
    # F104 (2026-11-16, A4, addendum 1225): CL-727 G4 skips only an exact reviewed finding listed with its
    # ruling (Hussain "1", ledger note e0247061); any other hit still refuses (218315e5; vault e2da9a7)
    "727": FOLDED_DONE,
    # F11 (2026-11-16, A5, addendum 1234): CL-725 the decay monitor's refit route: a state refused for lack
    # of observations gains a dated superseding set once the record holds 200 (9d5b3577; vault e3ac48d)
    "725": FOLDED_DONE,
    # F173 (2026-11-16, A4, addendum 1239): CL-693 the cut-over's pre-registered first read, at 42 after
    # sessions: first-call prompt 38% smaller, cached tokens per call about a third lower, no behavioural
    # measure moved detectably. Nothing built. R-CL693-1 PROVISIONAL (R-F171 section 11; vault 8613642)
    "693": FOLDED_DONE,
    # F76 (2026-11-16, A4, addendum 1244): CL-246 the breadth screen leg reads BH at q 0.15 over the
    # family's looks, read weekly, as ruled (note under addendum 1232); the literal 5% is reported (ed6aa38e; vault 8a35287)
    "246": FOLDED_DONE,
    # F128 (2026-11-16, A4, addendum 1252): CL-694 the 32 hold-route instruments carry dated cost schedules as
    # R-CL694-1 ruled; S1-3 counts only hunted members, R-F53-3 (b) (d6118f40; vault 0ac8f17)
    "694": FOLDED_DONE,
    # F32 (2026-11-16, A4, addendum 1265): CL-733 the regime-proposal sweep reads market_data 1d with the trusted
    # prefix, defers an uncovered window (R-CL733-1 PROVISIONAL), and is swept once a run day (36fc351c, 456cf8d9; vault ef1744f)
    "733": FOLDED_DONE,
    # F32 (2026-11-16, A4, addendum 1265): CL-739 regime_loop seeds history and its UUP leg through the sweep's own
    # reader, regime_proposals.load_series (7078e727; vault ef1744f)
    "739": FOLDED_DONE,
    # F112 (2026-11-16, A2, addendum 1256): CL-734 tzdata declared and locked; the census sees zoneinfo -> tzdata
    # through environment.IMPLIED_DISTS (51fb4ebf; vault b9dfa62)
    "734": FOLDED_DONE,
    # F112 (2026-11-16, A2, addenda 1257 and 1258): CL-385 built as R-CL385-1 ruled: the PEP 668 marker on the loop
    # interpreter (28037857) and a per-lock offline release environment the loops launch on (113f9cf7; vault d8e9a0d)
    "385": FOLDED_DONE,
    # F15 (2026-11-16, A10, addendum 1264): CL-744 a bucket verdict below its 750-bar domain is no look: a domain_wait
    # row, no trial; read once in the domain; a legacy below-domain spend takes one -INDOMAIN look (7d1d5097; vault 34c00ff)
    "744": FOLDED_DONE,
    # F21 (2026-11-17, A5, addendum 1278): CL-755 the commit route reads BYTES: a kept line re-terminated is refused
    # unless named; the merge-forward keeps each line's own ending (4d7969bf; vault 31c03c94)
    "755": FOLDED_DONE,
    # F21 (2026-11-17, A5, addendum 1279): CL-764 the landed-tree import check reads its importer through a file no
    # import can close, and names a dead importer apart from a time-out (a52594c4; vault 3bdd8594)
    "764": FOLDED_DONE,
    # F182 (2026-11-17, A5, addendum 1280): CL-742 the live-disk watch through the four steps: CL-717's own
    # pre-registration re-run RED, O4 built and held OFF by rule (c), R-CL742-1/2 asked (b4220894; vault 34c67eb0)
    "742": FOLDED_DONE,
    # F140 (2026-11-17, A9, addendum 1271): CL-756 a release is not a close: the hand returns to the pool held by
    # nobody and the nightly never reopens it; the 14 reopened releases released again (3da5a55c; vault 9686b36a)
    "756": FOLDED_DONE,
    # F140 (2026-11-17, A9, addendum 1281): CL-754 the test index's parse is kept by content across processes and
    # files_at_head asks git in batches; the submit pre-flight 23.6 s to 3.2 s warm (d998a297; vault 9686b36a)
    "754": FOLDED_DONE,
    # F21 (2026-11-17, A5, addendum 1292): CL-820 a line the merge-forward brings in takes the commit's checkout
    # ending, so the shared copy agrees with HEAD on every line it did not hold (9d83837d; vault e66994ff)
    "820": FOLDED_DONE,
    # F32 (2026-11-17, A4, addendum 1294): CL-821 the R-CL733-1 simulation, which reads no store, declared in the
    # F53 firewall's ALLOWED_READERS (493d2f04; vault 21f8e8a6)
    "821": FOLDED_DONE,
    # F12 (2026-11-17, A8, addendum 1291): CL-361 (a+) the station pays each change of p-bar as one order at the
    # registry for |d| x its running equity, ratified 3070381a; re-judge ab39b642 (2a3f3a9c; vault 4a2bb5c)
    "361": FOLDED_DONE,
    # F12: CL-362 the station earns the constant mix ln(1 + p(e^r - 1)), ratified 8e7c4dc9 (2a3f3a9c; vault 4a2bb5c)
    "362": FOLDED_DONE,
    # F12: CL-559 RULED keep 814 (05878d63), nothing to build; re-read at 8+ priced instruments a family (vault 4a2bb5c)
    "559": FOLDED_DONE,
    # F12: CL-783 w_form persisted on the judged row and the trial row, record V3 (2a3f3a9c; vault 4a2bb5c)
    "783": FOLDED_DONE,
    # F183: CL-718 the shadow challenge decides on comparator d, (a) recorded beside it deciding nothing (f78a2f37, addendum 1295; vault 18f677f)
    "718": FOLDED_DONE,
    # F176: CL-829 the gross hold returns are a named quantity, no cost rate outside the registry (c98e9f8d, addendum 1296; vault 30a1921)
    "829": FOLDED_DONE,
    # F96: CL-776 the live health write boundary's exemption shrunk to none (eda401ee, addendum 1296; vault 30a1921)
    "776": FOLDED_DONE,
    # F74 (2026-11-17, A6, addendum 1277): CL-512 the spawn-provenance gate binds by RULE as the loop does, so the
    # rule-convention families spawn; no threshold_macro convention was needed (90f577ff; vault 6852f05)
    "512": FOLDED_DONE,
    # F74 (2026-11-17, A6, addendum 1277): CL-757 a reader refusal under a plant is that run's breach, re-raised with no
    # plant, so --plant-new-field reads I6 RED again (90f577ff; vault 6852f05)
    "757": FOLDED_DONE,
    # F74 (2026-11-17, A6): CL-752 the dead salted-hash arm in mc_rl023's run_seed deleted, output identical (4c58fa2d; vault 3545b2e)
    "752": FOLDED_DONE,
    # F74 (2026-11-17, A6): CL-833 ProportionalCharge.__hash__ explained to the salted-hash census (4c58fa2d; vault 3545b2e)
    "833": FOLDED_DONE,
    # F74 (2026-11-18, A6): CL-322 R-24 (c) binds every note (RULED O1, Hussain 2026-11-18); 63 notes restate their own
    # grades, a landing report, the baseline measured down from 2 to 72 (94c963d8, f13605ca, 0878ee8c; vault fd2fb54)
    "322": FOLDED_DONE,
    # F74 (2026-11-18, A6): CL-835 read_r24 reads a non-dict R24 as malformed, so the survey cannot crash (34284754; vault fd2fb54)
    "835": FOLDED_DONE,
    # F74 (2026-11-18, A6): CL-832 nine red gates read at their own seams; eight repaired, f91 budgeted, mc_cl730 v2 as
    # RULED (a) by Hussain (R-CL832-1, addendum 1313); stale carries retired (c25bcc44, 22542abb, eccd07e5; vault a8ee109)
    "832": FOLDED_DONE,
    # F74 (2026-11-18, A6): CL-341 the eight cost-block floors take R-F74-4's reconciliation, RULED R-F74-4b (addendum 852),
    # and CL-364 the direction test binds venue-measured blocks, RULED A1 (addendum 854) (96b44b16; vault 01d1d91)
    "341": FOLDED_DONE,
    "364": FOLDED_DONE,
    # F74 (2026-11-18, A6): CL-508 mc_cl199 bare is --determinism, CRLF-safe criterion hash (6c283714); CL-509
    # mc_register_row_shape bare runs every plant (1a1a5b59); CL-510 ruling_record.assign checks the owner before it
    # writes and wraps AssignmentRefused (22d97100); vault 01d1d91
    "508": FOLDED_DONE,
    "509": FOLDED_DONE,
    "510": FOLDED_DONE,
    # F74 (2026-11-18, A6): CL-513 NOT REPRODUCED: both joint-signal replay gates GREEN in 13 of 13 close runs on record;
    # the cause of the recorded RED is not located, and a RED in a later close re-opens it (vault 01d1d91)
    "513": FOLDED_DONE,
    # F74 (2026-11-19, A6, ledger addendum 1349; vault 50017e79, ed278a63): CL-511 the first CONDITION_FAULTS key
    # (95953a0b) and the F86 gates' dated predictions (b8d67af8); CL-855 every promotion red owned (8191102b, b8d67af8,
    # 536eac85, 43ed874f, 149f1760); CL-863 the landing refusal (21097e96); CL-868 cited_values precision (4452856c);
    # CL-870 forward_expectation VERDICT_STORE (b8d67af8); CL-871 estate births (911bec74, 195e81e3); CL-884 mc_f04 I4
    # reads the admitted intervals (75242a1d)
    "511": FOLDED_DONE,
    "855": FOLDED_DONE,
    "863": FOLDED_DONE,
    "868": FOLDED_DONE,
    "870": FOLDED_DONE,
    "871": FOLDED_DONE,
    "884": FOLDED_DONE,
    # F197 (2026-11-19, A6, ledger addendum 1361; vault d8d98f94): CL-769 a ruling ask's research is read for the four
    # steps in order from its own commits (adaptive_apex/governance/ask_readiness.py, 8078a5a5); R-CL769-1 provisional
    "769": FOLDED_DONE,
    # F118 (2026-11-19, A7, ledger addenda 1300, 1340, 1346; vault 7803d6a1, 5d906fc, 7e6549c): CL-631 J8 reads one
    # per-stem snapshot via market_data.read_pair (957691b1), carry retired; CL-860 the release compared suite runs
    # under the per-test deadline (784e31aa); CL-877 the sealed suite lanes run under it too (d61b24c4)
    "631": FOLDED_DONE,
    "860": FOLDED_DONE,
    "877": FOLDED_DONE,
    # F128 (2026-11-18, A4): CL-823 test_cost_coverage's registered-count pin 18 -> 50 after CL-694, measured on the
    # live targeting table (c4767934; vault ea1a796); the wider live-lane gap is CL-837 (F140)
    "823": FOLDED_DONE,
    # F10 (2026-11-18, A8): CL-802 the cost relook (G23 CP-RELOOK): a parked base is re-asked once on a strictly
    # later venue measurement, under addendum 381's eight pins (d6c5da45; vault e196579f)
    "802": FOLDED_DONE,
    # F10 (2026-11-18, A8): CL-839 the presence recut no longer raises on a cost park's outcome (d6c5da45; vault e196579f)
    "839": FOLDED_DONE,
    # F10 (2026-11-18, A8): CL-845 the standing cost read re-reads every targeted crypto pair daily, majors first,
    # each row appended as folded (5999066e; ledger addendum 1308; vault aec65343, f2873c07)
    "845": FOLDED_DONE,
    # F214 (2026-11-18, A5): CL-831 every tester-cycle station is stubbed through ONE table held to one_cycle's own
    # source; no driver test reaches a live store (4deb6bfc; ledger addendum 1307; vault 95c9fec6)
    "831": FOLDED_DONE,
    # F142 (2026-11-18, A3): CL-840 the hunt reader no longer calls a hunted seasonality cell "not hunted"
    # (138d7c4e, addendum 1305; vault b4524069 row, 1f97abd9 cell)
    "840": FOLDED_DONE,
    # F22 (2026-11-18, A5): CL-830 the git_env census is read at LANDING by tools/safe_commit.py, which refuses
    # only the findings a commit adds (436f987f; ledger addendum 1314; vault aab602c8)
    "830": FOLDED_DONE,
    # F22 (2026-11-18, A5): CL-848 tests/test_cl754_submit_cost.py _git takes its env from git_env (436f987f; ledger
    # addendum 1314; vault aab602c8)
    "848": FOLDED_DONE,
    # F22 (2026-11-18, A5): CL-849 the census reads git_env bound under an alias as the helper (436f987f; ledger
    # addendum 1314; vault aab602c8)
    "849": FOLDED_DONE,
    # F21 (2026-11-18, A5): CL-852 the note tool ends inserted lines as their neighbours do and refuses a ledger
    # the route would refuse (1490f7b5; ledger addendum 1317; vault 5150786)
    "852": FOLDED_DONE,
    # F21 (2026-11-18, A5): CL-853 every tools/*.py sets UTF-8 on stdout and stderr as main()'s first statement
    # (1490f7b5; ledger addendum 1317; vault 5150786)
    "853": FOLDED_DONE,
    # F160 (2026-11-18, A5): CL-751 the dispatcher skips a ruling-blocked cluster whose every open row a recorded
    # note cites, and names READY clusters outside the batch, never handing them (58d1ca4e; addendum 1322; vault a18b1a0)
    "751": FOLDED_DONE,
    # F160 (2026-11-18, A5): CL-822 a READY cluster held back by a building ALONE cluster is offered, the ALONE named,
    # before ruling-blocked research (58d1ca4e; ledger addendum 1322; vault a18b1a0)
    "822": FOLDED_DONE,
    # F16 (2026-11-18, A2): CL-808 a zero fill is confirmed FLAT only when the venue's trade ledger agrees (lifecycle and
    # lost-submit paths), and a live halt pages P0 (a0dfdaad; ledger addendum 1323; vault 8e69a07, L12 BUILT)
    "808": FOLDED_DONE,
    # F119 (2026-11-18, A10): CL-737 a shared copy left behind HEAD is repaired at the next landing (dfe17201, 230e9dfe,
    # f710b501; ledger addendum 1304; vault 8d2165f); CL-767 a terminal parked on a bg job is a viewer, not a namesake
    # (b26aa65e; addendum 1315; vault ce8d9c4); CL-836 the claim re-verify reads a behind worktree up to the live head
    # (0851b28b; addendum 1324; vault 7adbbd1)
    "737": FOLDED_DONE,
    "767": FOLDED_DONE,
    "836": FOLDED_DONE,
    # F215 (2026-11-19, A4): CL-844 interim release r20261118-9af1181 built, verified, inventoried and adopted by
    # Hussain (ledger addendum 1326, ruling bdf935f8; vault ed0a902f)
    "844": FOLDED_DONE,
    # F13 (2026-11-19, A10): CL-799 M0's years-to-evidence restated at the measured breadth, a research row with
    # nothing built (908111f7, 4fb25f88; ledger addendum 1327 at f6b3b0f3; vault 0dcada5, Z3 RESTATED)
    "799": FOLDED_DONE,
    # F121 (2026-11-19, A5): CL-768 the shell law judges a forbidden form behind any option-taking wrapper or
    # Start-Process, one unwrapping for judge and write_forms (6b543175; ledger addendum 1328; vault 56ae5e3)
    "768": FOLDED_DONE,
    # F193 (2026-11-19, A11): CL-748 H45's gate measurement called nightly on the sealed plants; CL-781 the break-test
    # lens's rates read nightly as HC.governance.lens_record (shadow), section 25 refused at write and at read
    # (006f0e88; the F193 ledger addendum, A11, landed after this commit)
    "748": FOLDED_DONE,
    "781": FOLDED_DONE,
    # F72 (2026-11-19, A12): CL-798 E2-4 reads the execution record, and the probe records every execution it
    # measured with its quote (7d58d6fc; ledger addendum 1331; vault 639cdb27)
    "798": FOLDED_DONE,
    # F03 (2026-11-19, A2): CL-846 one fold for every screening-register reader (7ea41e2b); CL-850 the ISUS screen
    # corrected as RULED, "A for 850" (60976f11, ruling note 4332386b), CL-854 its duplicate; ledger addendum 1339
    "846": FOLDED_DONE,
    "850": FOLDED_DONE,
    "854": FOLDED_DONE,
    # F03 (2026-11-19, A2): CL-847 screening held after admission, at T1 paper (887931dc, ff3c4d5d; ledger
    # addendum 1339) and at T2 (81b88df9); vault 5a49a5a
    "847": FOLDED_DONE,
    # F03 (2026-11-20, A2): CL-903 the T1 runner reads its screening hold from SCREENING_ROOT (f854d149;
    # ledger addendum 1368 and its dated note 208701ee); vault a1f6383
    "903": FOLDED_DONE,
    # F196 (2026-11-19, A5): CL-762 the delay sweep MEASURED at judgement and recorded in F28 as a curve
    # (5e4da2a3); the dial curve-only after the four-step redo (3cb57456; ledger addendum 1335; vault c4dc7d4b)
    "762": FOLDED_DONE,
    # F198 (2026-11-19, A1): CL-786 the trade count in BOTH units on the judged row (trade_unit) and the pilot
    # row (2b75c3e7; ledger addendum 1367; vault c690ab17); CL-37 and CL-38 were folded by L01 and are FIXED there too
    "786": FOLDED_DONE,
    # F156 (2026-11-20, A6, ledger addendum 1369; vault 059ed252): CL-804 the prospecting gate reduces a crypto
    # spelling through the one declared normaliser (crypto_screener_v1, 31bddadd; register row G35)
    "804": FOLDED_DONE,
    # F82 (2026-11-20, A14, ledger addendum 1371; vault 5f2711ef): CL-805 the IBKR cost preview sizes from the
    # venue's own price per share, keeps the quote's prefix, and checks the unit and the size (c2043837; register row G38)
    "805": FOLDED_DONE,
    # F195 (2026-11-19, A5): CL-761 the paper book's fault words and its trade rate read by the nightly as
    # HC.paper_book.faults and HC.paper_book.drought, born in shadow (f8da6017; ledger addendum 1357; vault f3865ddf)
    "761": FOLDED_DONE,
    # F06 (2026-11-19, A13): CL-766 the D1 gate reads its reader's own size (READER leg, plant P7); the row's
    # diagnosis corrected by measurement (ce8f4586; ledger addendum 1330; vault 2688613e, 9c1bfe5f)
    "766": FOLDED_DONE,
    # F173 (2026-11-19, A14): CL-743 R-CL693-1 put through the four steps; RULED (A) by Hussain, CL-693 stays closed
    # with R-CL693-1 corrected in R-F171 (ledger addendum 1329, ruling note 952e6ade; vault df3b2c0)
    "743": FOLDED_DONE,
    # F192 (2026-11-19, A15): CL-736 the commit route refuses a raw control byte a commit adds to a text path, the
    # classifier keeps the ruled escape-only rewrite, the ledger's NUL rewritten as ruled (2314a658, f1cd2242;
    # ledger addendum 1336; vault e765288c, d2b4e3b9)
    "736": FOLDED_DONE,
    # F192 (2026-11-19, A15): CL-866 26 raw 0x08 bytes in three raw-string regexes rewritten to backslash-b; the
    # strategy-library test can fail again (2314a658; ledger addendum 1336)
    "866": FOLDED_DONE,
    # F192 (2026-11-19, A15): CL-867 raw control bytes in two vault registers rewritten to the characters meant
    # (vault e765288c; ledger addendum 1336)
    "867": FOLDED_DONE,
    # F131 (2026-11-19, A4): CL-815 the declared-horizon rule (addendum 665) holds a cell at T2 as condition (g)
    # (95c90732; ledger addendum 1337; vault 0f18064)
    "815": FOLDED_DONE,
    # F232 (2026-11-19, A12): CL-874 the commit route takes a landing turn held through a shrunk check, so a
    # landing no longer starves (953d53cf; pre-registration 1bc0c13b; ledger addendum 1350; vault 2573aaae)
    "874": FOLDED_DONE,
    # F207 (2026-11-19, A12): CL-806 the traded universe, the order edges and the eligibility records reconciled by a
    # two-way check (1b943972; ledger addendum 1352; vault 2d8a7a8)
    "806": FOLDED_DONE,
    # F176 (2026-11-19, A3): CL-697 the multi-instrument lane: per-fold refit, weekly BHY batch control,
    # QUARANTINE of late rows, the ruled baskets refused at KC and recorded (fcdcb33d; ledger addendum 1344; vault b349f178)
    "697": FOLDED_DONE,
    # F176 (2026-11-19, A3): CL-759 a late failed row counted in no m, resolved as REFUSED_LATE (4a1fceec; ledger addendum 1289)
    "759": FOLDED_DONE,
    # F176 (2026-11-19, A3): CL-765 a basket member priced at N/B on the common window (3a63595e; ledger addendum 1286)
    "765": FOLDED_DONE,
    # F176 (2026-11-19, A3): CL-838 the re-ask gate reads a done key's date through one reader (fcdcb33d; ledger addendum 1344)
    "838": FOLDED_DONE,
    # F194 (2026-11-19, A10): CL-760 the Sharia business screen's known-case set over both in-house paths
    # (37e8215f; ledger addendum 1347 at bf496538; vault c11dcc88)
    "760": FOLDED_DONE,
    # F43#3 (2026-11-19, A1): CL-864 and CL-873 the trusted prefix's door files and its health reach
    # (0c2c7a9d and 9e19ffcd; ledger addenda 1334 and 1338; vault 2cf08385); CL-62, CL-83 and CL-142
    # already hold their CR dispositions above (addenda 588 and 648), unchanged
    "864": "CR-TRUSTED-PREFIX",
    "873": "CR-TRUSTED-PREFIX",
    # F200 (2026-11-19, A15): CL-893 six module-level stdout rebinds that closed the landed-imports sweep's stdout
    # now reconfigure in place (afb6ac14; ledger addendum 1359; vault 246be1a, 4038a38). CL-100 keeps its
    # disposition above (HC-APPEND-ATOMIC, addendum 582); F200 finished its open half the same day, unchanged here
    "893": FOLDED_DONE,
    # F09 (2026-11-19, A10): CL-827 a judged verdict replayable from its own row: the inputs manifest, the
    # per-run code join and scripts/replay_judged_row.py (77b5772d; ledger addendum 1360 at be66171d; vault c81c3389)
    "827": FOLDED_DONE,
    # F168 (2026-11-19, A12): CL-817 and CL-892 the weekly trading headline places each leg in time, from
    # paper admission until its void's ruling (66ac093e; ledger addendum 1362; vault b55e899)
    "817": FOLDED_DONE,
    "892": FOLDED_DONE,
    # F24 (2026-11-20, A5): CL-898 a gate's proof run keeps the artifact's measured block and its children write where
    # the caller said (5a180b34; ledger addendum 1373; vault 95a59921)
    "898": FOLDED_DONE,
    # F72 (2026-11-20, A12): CL-904 the scenario declines re-read against runtime/execution_record.py, harvest
    # NIL (a9d4340b; ledger addendum 1370; vault 7efb1019)
    "904": FOLDED_DONE,
    # F206 (2026-11-20, A7): CL-901 the Kraken adapter refuses an order type it does not send, and a
    # LIMIT carries its price or is refused (4b25b213; ledger addendum 1372; vault ebefb656)
    "901": FOLDED_DONE,
    # F206 (2026-11-20, A7): CL-919 the post-only probe script is gated as an order sender: the live
    # root, then the anchored account lock, before its adapter (328a7494; the dated note under ledger
    # addendum 1372; vault 3eeb7d5a)
    "919": FOLDED_DONE,
    # F206 (2026-11-20, A7): CL-803 the post-only probe ran live as ruled (ec880505), run P803A: a
    # post-only fill on this account is charged maker, 40.0 bps; GTD combines with post; a crossing
    # post-only order is accepted then venue-cancelled (536447d0, 49cafcb6; ledger addendum 1421; vault
    # a96d5f5f). CL-954 the live arm's journal writer is tested on the real append_line (49cafcb6).
    # R-CL803-2 is carried apart by CL-964 (F153).
    "803": FOLDED_DONE,
    "954": FOLDED_DONE,
    # F199 (2026-11-20, A1): CL-905 a stepped intraday rule asks intraday_session.role_at for ONE decision,
    # where the stepping view had made intraday_momentum quadratic (f72139a5); CL-906 mc_cl50's planted edge is
    # carried in the data, read at its own bar (d8ab1b8c; R-CL906-1 provisional). Ledger addendum 1376; vault dc09be57
    "905": FOLDED_DONE,
    "906": FOLDED_DONE,
    # F14 (2026-11-20, A11): CL-787 the vendor SLO counting runs nightly, one row per complete UTC day and per
    # (vendor, endpoint), no threshold and no alarm (056cc7f1, ledger addendum 1374); CL-811 and CL-858 the
    # point-in-time breadth cache has a producer, the aux feed breadth_pit, and both readers open the resolved
    # folder (a20cfd60, ledger addendum 1378; R-CL858-1 provisional). Vault 23a4f7cd. F14 stays open for CL-856, CL-917
    "787": FOLDED_DONE,
    "811": FOLDED_DONE,
    "858": FOLDED_DONE,
    # F24 (2026-11-20, A5): CL-916 the judge's journal decorator is back on judge_survivor and the registration row is
    # dated by the run's own day (d7b752fa, 385e4066; notes under ledger addendum 1373; vault 595809c2)
    "916": FOLDED_DONE,
    # F216 (2026-11-20, A3): CL-777 the rule programme owes nothing: two FX rules admitted on fx 1d and 8h, five
    # cells closed on a measured cost frontier, R-CL777-1 self-resolved (016c6e5f; ledger addendum 1379; vault 8f3b16c1)
    "777": FOLDED_DONE,
    # F216 (2026-11-20, A3): CL-912 the rule bench reads its duplicate door for a sub-day-only rule and refuses an
    # unread one (016c6e5f; ledger addendum 1379)
    "912": FOLDED_DONE,
    # F160 (2026-11-20, A5): CL-911 a pooling is a board event the dispatcher and the one hand writer read, and
    # CL-897 the start lines are read against the board when printed (aa236f89; ledger addendum 1383; vault 3afcd77a)
    "911": FOLDED_DONE,
    "897": FOLDED_DONE,
    # F237 (2026-11-20, A10): CL-891 a close stamps check T and check G apart and a reader keeps finished,
    # ended-inside and unstamped phases apart (9879c1c9; ledger addendum 1385 at 8993fb67; vault e4379b0e)
    "891": FOLDED_DONE,
    # F205 (2026-11-20, A4): CL-800 a disagreement between the instrument's venue and the market event's is
    # refused at stage VENUE_IDENTITY (5609de93); CL-927 the same for the symbol, stage SYMBOL_IDENTITY, and
    # CL-929 run_replay.py hands the pipeline an agreeing pair (205e11db); ledger addendum 1386 at 2e19d129;
    # vault 01b6f5b
    "800": FOLDED_DONE,
    "927": FOLDED_DONE,
    "929": FOLDED_DONE,
    # F239 (2026-11-20, A3): CL-894 the loop no-op gate's world holds the market-data layer and a reach for the
    # network is an I5 leak; the caller was the regime-proposal sweep (3d7fcd36; ledger addendum 1391; vault ffb7e3a6)
    "894": FOLDED_DONE,
    # F176 (2026-11-20, A3): CL-976 a walk-forward fold's window need is read off its own training span, not the
    # development span that holds every fold's test window (8bfc0080; ledger addendum 1428; vault 0d856aa3)
    "976": FOLDED_DONE,
    # F119 (2026-11-20, A10): CL-883 the SessionStart hook and the route read one namesake-counting rule,
    # session_identity.counted_namesakes, so a parked viewer is named, never printed a collision (113de914;
    # ledger addendum 1392 at 758c688b; vault ce9c58de)
    "883": FOLDED_DONE,
    # F219 (2026-11-20, A14): CL-882 the ordering admission rule has one owner, change_ordering.ordering_admission;
    # an entry outside repair with no prediction is admitted, as ruled (04187c83; ledger addendum 1393; vault 933c747c)
    "882": FOLDED_DONE,
    # F118 (2026-11-20, A7): CL-909 the nightly's artifact-records question reads its blobs through one
    # git cat-file --batch per pass; in a close's layout the nightly fell from 1,135 s to 606 s; the budget
    # stays, carried by CL-932 (27ace47f; ledger addendum 1394 at 7ac97866; vault 323c0d41)
    "909": FOLDED_DONE,
    # F14 (2026-11-20, A11): CL-917 the point-in-time breadth cache's producer settles a reused symbol:
    # a series that begins after its ticker's removal is set aside and kept, and the departed company's
    # own series is restored under a 30-day date test (R-CL917-1 RATIFIED, ledger 6d451fde; build
    # 46d176fb; ledger addendum 1396 at c4934fc7; vault 50f24904, f6949ddf)
    "917": FOLDED_DONE,
    # F242 (2026-11-20, A1): CL-902 a declared cycle is named (89ef7ccc) and the order rule is R-CL902-2
    # option D, RATIFIED (ledger 6d451fde): a not-blocked cell declares a blocker only with BLOCKED-BY:
    # (a366f96e); CL-928 a one-digit Seq handle is read (90966f23); CL-933 the rulings sitting calls a
    # token a register row only when it is one (d6c690f9). Ledger addendum 1390 and its notes; vault 46c3b191
    "902": FOLDED_DONE,
    "928": FOLDED_DONE,
    "933": FOLDED_DONE,
    # F236 (2026-11-20, A6, ledger addendum 1401; vault 18b680fa): CL-888 a research note first committed after the
    # build reads its simulation leg from one declared line, by path, at every landing (f8eee8ef); RULED 6d451fde
    "888": FOLDED_DONE,
    # F240 (2026-11-20, A4, ledger addendum 1403 at b3ede8b2; vault f2f158f2): CL-895 the pilot callers outside the
    # live loop size and count in completed round trips over the development span, and the re-judges hand the judge
    # trips=None so it measures its own (84ef5d7c); the data gate prior is split to CL-937 (F254)
    "895": FOLDED_DONE,
    # F21 (2026-11-20, A5, ledger addendum 1404 at 96c9d1fa; vault 7d4ae322): CL-865 the commit route's
    # target decides its guards (session_binding.in_estate; an empty --repo refused), and CL-907 the
    # landed-tree import check carries what a module reads and names what it cannot see (52442571)
    "865": FOLDED_DONE,
    "907": FOLDED_DONE,
    # F158 (2026-11-20, A10, ledger addendum 1398 at 53a73eeb; vault a07929aa): CL-859 the CL-655 gate's decision and
    # verdict I3, both wall-clock readings, sit outside the I6 digest and the suite asserts only deterministic facts
    # (442dc8eb); the paired-interval rule failed its pre-registered J3 and is not adopted, R-CL859-1 (P) in force
    "859": FOLDED_DONE,
    # F20 (2026-11-20, A8, ledger addenda 1343, 1380 and 1409; vault badea31d, 9e45f1fb, 911e2aa3): CL-812 aimed
    # plants scored per question family, ARCH.append_only PROVEN (b9a8694d, 7c82100d); CL-824 the interval receipt
    # reads X24's ratified file (a8ad1c76); CL-879 the plant power line counts TREND over the families it is owed
    # to (7eb6d33d); CL-896 an estate copy carries the live append-only baseline (ff02173d)
    "812": FOLDED_DONE,
    "824": FOLDED_DONE,
    "879": FOLDED_DONE,
    "896": FOLDED_DONE,
    # F247 (2026-11-20, A4, ledger addendum 1408 at 08952727; vault 980952e): CL-921 the claim route refuses a
    # cluster key its ruling check cannot read; CL-930 a release is re-read by its waiters, an ordinary wait
    # reserves its units and an override typed on a wait carries to the re-claim; CL-947 a ruling-held cluster
    # is built PROVISIONALLY only on a READY four-step note outside the kinds Hussain kept (8f43de27)
    "921": FOLDED_DONE,
    "930": FOLDED_DONE,
    "947": FOLDED_DONE,
    # F248 (2026-11-20, A1): CL-924 EVT-013's persistence window DELAYS a change that completes in one bar
    # instead of deleting it; detect measures a newly confirmed regime from the regime it left (5f85c397).
    # Ledger addendum 1412; vault 42d81d8
    "924": FOLDED_DONE,
    # F254 (2026-11-20, A14): CL-937 the data gate's a-priori turnover is in COMPLETED round trips, the
    # flips table halved by data_gate.completed_trips_prior; the record states its intraday limit (363ca9e4).
    # R-CL895-1 option C, PROVISIONAL under ledger 0766b79b. Ledger addendum 1413; vault bf04ec1e
    "937": FOLDED_DONE,
    # F160 (2026-11-20, A5): CL-952 a submitted hand's joined rows are printed as work only while open in the
    # register (dispatcher.start_lines open_rows, read by open_rows_now). R-CL897-1 amended to C7, PROVISIONAL
    # under ledger 0766b79b (439a3399). Ledger addendum 1415; vault ff2adeca
    "952": FOLDED_DONE,
    # F03 (2026-11-20, A2): CL-941 and CL-948 a junk leading block of a daily series is neutralised in place
    # before the creation loop's judge reads it (series/first_block, rule B1C; e8931db2). BUILT PROVISIONAL under
    # ledger 0766b79b on research/R-CL941-junk-first-bar.md and research/R-CL948-leading-block.md. Ledger addendum
    # 1419; vault 9e7ea01
    "941": FOLDED_DONE,
    "948": FOLDED_DONE,
    # F03 (2026-11-20, A2): CL-814 the T2 gate reads a measured spread (h) and, for a legacy single-rule pass,
    # its re-check at the first tradable price on two counted looks (i); R-CL814-1 A fbdf37fe, R-CL814-2 A
    # d374390f; builds f9ea175a, 81b88df9, d4fa5470, 8988307f; counted run 2026-11-20. Ledger addenda 1368,
    # 1431; vault 9f08eb2e
    "814": FOLDED_DONE,
    # F03 (2026-11-20, A2): CL-970 the failure-learning report counts the data gate's instrument-level
    # refusals apart from its not-ready verdicts recorded only (0b14549d). Ledger addendum 1432; vault 95049e82
    "970": FOLDED_DONE,
    # F01 (2026-11-29, A2): CL-977 a relook of a judged window runs no replay and carries the first look's
    # recorded figures; CL-988 the replay ledger index counts a look once (2e846532). Ledger addendum 1435; vault ee7284eb
    "977": FOLDED_DONE,
    "988": FOLDED_DONE,
    # F249 (2026-11-20, A6, ledger addendum 1416; vault e8e3aefa): the ask-readiness reader dates a step by the
    # words it heads, so a heading-only rename cures an unreadable step (CL-922); levels 1 to 4 and results
    # outside parentheses, with the unread step heading printed at landing (CL-923); IN PROGRESS named (CL-938)
    "922": FOLDED_DONE,
    "923": FOLDED_DONE,
    "938": FOLDED_DONE,
    # F256 (2026-11-20, A1, ledger addendum 1422; vault cd4f3fa3): the ruled-behaviour record is RENEWED by the
    # nightly on what changed (CL-944, ruled_behaviour.due and start_due_rerun); the 19 unread survivors read, 22
    # declared plants and 2 readings (CL-943); R-CL-12's dial order pinned by a test (CL-959). Build 245af6d6
    "943": FOLDED_DONE,
    "944": FOLDED_DONE,
    "959": FOLDED_DONE,
    # F255 (2026-11-20, A8, ledger addendum 1425; vault 859fd16f): runtime/attribution.py RETIRED (it never imported:
    # trade_lifecycle.OpenPosition never existed) with its only importer; landed_imports.census reads standing that
    # every adaptive_apex module imports (e7d35815)
    "936": FOLDED_DONE,
    # F74 (2026-11-20, A6, ledger addendum 1429; vault 2dc3e32e): the close's folder-scanner selection reads a
    # package subfolder built at run time, so an arrival on the decline surface meets test_decline_staleness at
    # its own close (CL-980). Build fa0f03df
    "980": FOLDED_DONE,
    # F74 (session A6, 2026-11-29, ledger addendum 1439; vault c9eeee5a): the close refuses a hand whose fold left a
    # register item OPEN with no open carrier, naming the item and its two exits (CL-961). Build e99effff
    "961": FOLDED_DONE,
    # F14 (2026-11-29, A11, ledger addenda 1430 and 1440; vault e5175bd7): an EODHD 15m cache with no clock-cut
    # mark is a cache miss, re-fetched and cut (CL-963, 00931386); a weekend-stamped FX return is folded into the
    # next weekday before a return join (CL-966, 1e488098); the FX candle reader reports the store's age (CL-967,
    # f08f2d02)
    "963": FOLDED_DONE,
    "966": FOLDED_DONE,
    "967": FOLDED_DONE,
    # F243 (session A7, 2026-11-30, ledger addenda 1441 and 1446; vault 50ac8cc5): section 18's registration record
    # carries the ruled level and count z, the power of a one-hypothesis bar, the run's stamp and the ex-post mark
    # (26f8b0b2); protocol items P1.1 and P1.2 re-pointed with planted exercises (892a17c1, b814ca36) (CL-910)
    "910": FOLDED_DONE,
    # F21 (2026-11-29, A5): CL-981 every scripts/*.py with a non-ASCII output path sets UTF-8 standard streams
    # first in main(), in CL-853's form (251 scripts, 9c06f151). Ledger addendum 1444; vault e011d435
    "981": FOLDED_DONE,
    # F74 (session A6, 2026-11-30, ledger addendum 1449; vault 4d16d5c7): every failing promotion node is routed to
    # an owner by a declared key and given a kind; HC.release.promotion names each UNOWNED red nightly. Build 96d55447
    "958": FOLDED_DONE,
    # F199 (2026-11-30, A1): CL-969 a stale family fix register fails CLOSED wherever it is read (3db8d2f2;
    # ledger addendum 1434; vault 0e3ee25d); CL-972 the PIT replay's strict as-of leg, built as R-CL972-1 (a′),
    # record-only, as ruled in addendum 1445 (b04827d8; ledger addendum 1451; vault 183b9667)
    "969": FOLDED_DONE,
    "972": FOLDED_DONE,
    # F10 (2026-11-30, A3): CL-913 the F10 gate's I8 plants its own world, a vacuous world never holds, and a
    # tree without stores reads UNMEASURED (799cb54f; ledger addendum 1452; vault 8d756f6d)
    "913": FOLDED_DONE,
    # F10 (2026-11-30, A3): CL-1005 the F10 knowledge-and-bounds gate names a missing 15-minute series
    # UNMEASURED instead of crashing (6b06b4d3; ledger addendum 1462; vault 392360fb)
    "1005": FOLDED_DONE,
    # F250 (2026-12-01, A1, third hand; ledger addendum 1463): CL-926 parts (1), (2), (4) every turn ends with a
    # declared state, a RUNNABLE session is re-prompted at most twice, a release tells its waiters (af8ab8af;
    # addendum 1397); CL-940 the ruled timer wakes amos-assistant 30/55 minutes after its last turn (0f4cc3f4;
    # addendum 1406); both wired at 66d48b6d and measured live (vault d961f80d); CL-1008 the notices record
    # stamps each post and delivery with the poll's instant and its date (b83e5ffd; vault d961f80d)
    "926": FOLDED_DONE,
    "940": FOLDED_DONE,
    "1008": FOLDED_DONE,
    # F236 (session A6, 2026-12-01, ledger addendum 1467; vault 16bbdfb4): a run day whose derived fresh seed equals a
    # fixed seed is named on the gate's release result (fresh_collapsed); a malformed R24 seeds field is named, never a
    # crash. Build 02b1e619
    "1004": FOLDED_DONE,
    "1012": FOLDED_DONE,
    # F45 (session A10, 2026-12-01, ledger addendum 1468; vault e350fbc5): CL-1013 tools/verify_citations.py fails
    # an addendum citing a file a clone cannot carry, reading the same unresolvable_paths as the suite node.
    # Build 90976e57
    "1013": FOLDED_DONE,
    # F20 (session A8, 2026-12-01, ledger addendum 1466; vault ad537e50): CL-1011 a benchmark copy made from a
    # worktree carried no live stores; the benchmark now copies the LIVE stores (stores_root/live_root).
    # Build 72805209, door dcd62e8d
    "1011": FOLDED_DONE,
    # F22 (session A5, 2026-12-01, ledger addendum 1472; vault a7fd079f): CL-1010 both gate runners arm a record
    # shield, so a gate run sends a write over an existing record under artifacts/ or data/runs/ to scratch.
    # Build ef7ae37b
    "1010": FOLDED_DONE,
    # F03 (session A1, 2026-12-01; vault 3e50f94d and 71a7bc4c): CL-997 the F03 data gate REFUSES (exit 2)
    # where its live stores are absent, never a crash or a vacuous pass (03042391, addendum 1471); CL-962 the
    # FX basket is read from the own FX candle on true common days, PROVISIONAL on R-CL962-1 (df2881b3,
    # addendum 1476)
    "997": FOLDED_DONE,
    "962": FOLDED_DONE,
    # F184 (session A6, 2026-12-01, ledger addendum 1477; vault 4796b9dd, d0955d4e): CL-978 the judged row records
    # the walk-forward-only Sharpe; the forward expectation names what its walk-forward test stands on; the
    # re-admission is built OFF (WALK_FORWARD_READMITTED), PROVISIONAL R-CL978-1. Build a9014685
    "978": FOLDED_DONE,
    # F239 (session A3, 2026-12-01, ledger addendum 1470; vault bd041fdd): CL-998 the loop no-op gate's world
    # holds its own credential, so a cache miss is named at the socket with or without a caller key. Build 5a72378c
    "998": FOLDED_DONE,
    # F265 (session A2, 2026-12-01, ledger addenda 1455 and 1483; vault 6a85605e): CL-1001 a stale queued close is
    # skipped (967b1dfe), and R-CL1001-1 option A is built (977f0182): a stale close's hand stays its owner's work,
    # a stale-cancelled close's successor keeps its queue place, no cancel on a disputed register. PROVISIONAL under
    # the standing rule "a ruling never parks a build" (0766b79b); R-CL1001-1 stays with Hussain
    "1001": FOLDED_DONE,
    # F265 (session A2, 2026-12-01, ledger addendum 1485; vault 657ac0c7): CL-1019 the runner's stale test and the
    # dispatcher's REOPENED reading subtract the rows a committed fold note disposes, as check R does. Build d0158250
    "1019": FOLDED_DONE,
    # F20 (session A8, 2026-12-01, ledger addendum 1487; vault 7fa3282d): CL-993 and CL-1018 the four record-and-diff
    # health questions raise what joined since the last run, untruncated, and count their backlog (record_diff.py);
    # K03 seed 1 CAUGHT on the live stores (12c5d7e4). Build eb6ea4bf
    "993": FOLDED_DONE,
    "1018": FOLDED_DONE,
    # F70 (session A3, 2026-12-02, ledger addendum 1498; vault 97f79b2b, 606b9955): CL-784 a holed 24/7 series is
    # refused at load (provenance.require_continuous), the BTC archive's 2025-11 restored from its own vendor and the
    # 44 trials the hole fed named; CL-816 (i) an intraday tier-1 cell named, (ii) R-CL816-1 PROVISIONAL (buy no feed,
    # gate COST-A-FEED 18/178), the venue route split to F270, (iii) calendar. Build f3db4d16
    "784": FOLDED_DONE,
    "816": FOLDED_DONE,
    # F233 (session A5, 2026-12-02, ledger addendum 1500; vault a023867b): CL-987 a gate turn that a later
    # (parent, commit) pair contradicts reads UNATTRIBUTED (still blocking) and is labelled UNKNOWN, not OWN
    # (red_cause.contradicted_turns). Build 97ff9599
    "987": FOLDED_DONE,
    # F233 (session A5, 2026-12-02, ledger addendum 1513; vault 369be44c): CL-1015 an earlier close's turn is not
    # re-used when the suite record shows the node GREEN after it (red_cause.stale_hint); PROVISIONAL R-CL1015-1
    # option R. Build c5d305d9
    "1015": FOLDED_DONE,
    # F22 (session A5, 2026-12-02, ledger addendum 1530; vault 171804fc): CL-1037 the two LIVE_BYTES plants of
    # tests/test_register_order_seq_handles.py make their own live one-digit row in a copy. Fix d0ebf224
    "1037": FOLDED_DONE,
    # F153 (session A8, 2026-12-02, ledger addendum 1497; vault 03ca89b0): CL-964 R-CL964-1 PROVISIONAL, IOC stays for
    # live sub-day Kraken orders; the fee-counted gate on 30 unseen days FAILS for every T (results 68806b28)
    "964": FOLDED_DONE,
    # F20 (session A8, 2026-12-02, ledger addendum 1503; vault 2e076a8d): CL-1028 HC.plants.harness names a dark
    # harness and ages its reading; launch_harness breaks away from the nightly job. Build f2a6c950
    "1028": FOLDED_DONE,
    # F53 (session A8, 2026-12-02, ledger addendum 1515; vault b0b8e198): CL-828 the milestone-score gate's oracle and
    # worlds brought up to the readers they guard; GREEN on both fixed seeds. Build 0c0b7f26
    "828": FOLDED_DONE,
    # F130 (session A4, 2026-12-02, ledger addendum 1519; vault d002a236): CL-516 F59's regime-proposal gate
    # re-registered on the live labeller with a registration pin, GREEN; R-CL516-1 PROVISIONAL. Build 4abfcd5d
    "516": FOLDED_DONE,
    # F245 (session A8, 2026-12-02, ledger addendum 1525; vault 7e24ebaf): CL-914 the authority ladder steps
    # once a night (SuiteRecord.step_night); R-CL914-1 (S7) PROVISIONAL. Build fce3c8e1
    "914": FOLDED_DONE,
    # F245 (session A8, 2026-12-11, ledger addendum 1709; vault 6aef3453): CL-1142 and CL-1424 the governor
    # prices each bound line by its period, replayed per tick, and reads a per-day line's spend as today's;
    # R-CL1142-1 (O7r) PROVISIONAL. CL-1425 a failed fetch is charged its call. Builds 01f49a18, d9dccbc6
    "1142": FOLDED_DONE,
    "1424": FOLDED_DONE,
    "1425": FOLDED_DONE,
    # F266 (session A3, 2026-12-02, ledger addendum 1529; vault 6c41cdc9): CL-994 the nested regime-weight look
    # is counted in its own cell and named on every pool reading; R-CL994-1 (R2) PROVISIONAL. Build 9c64a5a5
    "994": FOLDED_DONE,
    # F123 (session A2, 2026-12-02, ledger addendum 1520; vault e4409f6d): CL-467 mc_size_verdict's arm 2 reads the
    # farthest bin's 95% upper limit below 0.005 (R-CL467-1, RULED 1011; build 0df636be) and arm 3's clause is an
    # accepted RED (66046776)
    "467": FOLDED_DONE,
    # F123 (session A2, 2026-12-02, ledger addendum 1520; vault e4409f6d): CL-588 mc_cl490's J1 reads its bar on
    # R-CL490-2's ruled domain; R-CL588-1 (D') PROVISIONAL. Build 6de4c302
    "588": FOLDED_DONE,
    # F142 (session A3, 2026-12-02, ledger addendum 1543; vault 47bfc2ea): CL-996 the CL-577 gate's I5 checks the
    # register rule on the live register and a planted one, and an absent world reads ERROR. Build dc59b782
    "996": FOLDED_DONE,
    # F160 (session A5, 2026-12-02, ledger addendum 1552; vault 822173e2): CL-1035 a release may PARK a cluster on
    # what it waits for; the dispatcher hands it again only when the record moves. Build 96f4f700
    "1035": FOLDED_DONE,
    # F160 (session A5, 2026-12-02, ledger addendum 1553; vault 5af38064): CL-1025 a ruling hold is written and
    # printed as the four steps, then a PROVISIONAL build; the old words are read, never written. Build 4f07718c
    "1025": FOLDED_DONE,
    # F160 (session A5, 2026-12-03, ledger addendum 1561; vault c96e522e): CL-1046 the one-hand reading reads a held
    # close's rows open now, the runner's stale snapshot only when unread. Build 3946cd1f
    "1046": FOLDED_DONE,
    # F203 (session A2, 2026-12-03, ledger addendum 1564; vault 16a9a8c7): CL-790 §28 D5 enforced (R-CL790-1) and §12's scope axis
    # recorded §51.6 BLOCKED (R-CL790-2), both RATIFIED in 1542. Build 934635d0
    "790": FOLDED_DONE,
    # F203 (session A2, 2026-12-03, ledger addendum 1564; vault 16a9a8c7): CL-791 closed on the record by A15 (addendum 1517):
    # §21 v1.1 already states it and the code conforms
    "791": FOLDED_DONE,
    # F203 (session A2, 2026-12-03, ledger addendum 1564; vault 16a9a8c7): CL-792 closed on the record by A15 (addendum 1517):
    # §28 D6 already states it and the code conforms
    "792": FOLDED_DONE,
    # F203 (session A2, 2026-12-03, ledger addendum 1564; vault 16a9a8c7): CL-793 closed with CL-794 (1542 item 3): G4-3
    # APPLICABLE, declined BLOCKED on an order. Build 934635d0
    "793": FOLDED_DONE,
    # F203 (session A2, 2026-12-03, ledger addendum 1564; vault 16a9a8c7): CL-794 the five order-only scenarios §46.3 BLOCKED,
    # each with its own unblocker (R-CL794-1, RATIFIED 1542). Build 934635d0
    "794": FOLDED_DONE,
    # F203 (session A2, 2026-12-03, ledger addendum 1564; vault 16a9a8c7): CL-795 four design-code id spaces declared and read
    # from their documents (R-CL795-1, RATIFIED 1542). Build 934635d0
    "795": FOLDED_DONE,
    # F203 (session A2, 2026-12-03, ledger addendum 1564; vault 16a9a8c7): CL-1047 the ruled-id reader takes no id from a 'Not
    # ruled' sentence; ratified rows and their item-lead ids resolve. Build 934635d0
    "1047": FOLDED_DONE,
    # F218 (session A11, 2026-12-03, ledger addendum 1568; vault 591b9bbe, 86c4d6c2): CL-875 the GICS leg keys the three
    # 2023 Financial Services names and reads an unknown sub-industry UNMEASURED (R-CL875-1 r, RULED 1536/1537). Build 1c9c9874
    "875": FOLDED_DONE,
    # F38 (session A2, 2026-12-03, ledger addendum 1569; vault 25258015, 3b1774f8): CL-1052 check T reads a test file the
    # record deleted on purpose as RETIRED, named with its deleting commit; a name git never knew still fails. Build 33b54f91
    "1052": FOLDED_DONE,
    # F32 (session A3, 2026-12-03, ledger addendum 1573; vault 9cd13c12, c0e49d0f): CL-973 the CROSS-2 back-label 2012-03-19..
    # 2021-07-21 (A4, f782c9ab, addendum 1447); R-CL973-1 (a) PROVISIONAL: the floor, 1993 unreachable by CROSS-2
    "973": FOLDED_DONE,
    # F22 (session A5, 2026-12-03, ledger addendum 1574; vault 5da8686f): CL-1040 a git call that did not answer
    # makes a would-be refusal read GIT-UNANSWERED, never cached; CL-1050 BUILT_DATE reads one status word. Build f793e504
    "1040": FOLDED_DONE,
    "1050": FOLDED_DONE,
    # F38 (session A2, 2026-12-03, ledger addendum 1575; vault 1662439c, 771dc4fa): CL-1053 the citation gate reads a file
    # deleted on purpose as RETIRED, carried in every clone's history; a bare or never-known name stays refused. Build 7e6f0282
    "1053": FOLDED_DONE,
    # F249 (session A6, 2026-12-03, ledger addendum 1579; vault 372a2630): CL-1042 ask_readiness G1 reads the
    # pre-registration WITH its heading, so a gate named there is read. Build faaade2e
    "1042": FOLDED_DONE,
    # F252 (session A2, 2026-12-03, ledger addendum 1582; vault f3846bab, c0a6a246): CL-935 the hands-off launcher of
    # R-CL935-1 (ruled ee2fc766), NOT WIRED; its day-window limit built as none. BUILT PROVISIONAL under ledger 0766b79b. Build a509fbc4
    "935": FOLDED_DONE,
    # F211 (session A6, 2026-12-03, ledger addendum 1584; vault 4b569cad): CL-780 (c) the seed gap proven graded;
    # (b) the stalled cross-asset panel judged by the adopted ALIVE pass; (d) D1 BUILT PROVISIONAL under ledger 0766b79b. Build f28b929d
    "780": FOLDED_DONE,
    # F249 (session A6, 2026-12-04, ledger addendum 1607; vault c60e7995): CL-1060 ask_readiness G1 reads an existing
    # gate the pre-registration pins by blob (as committed) as the gate UNDER TEST; the wrapper stays held. Build f015dc98
    "1060": FOLDED_DONE,
    # F176 (session A3, 2026-12-04, ledger addendum 1610; vault 48753d1a): CL-1057 sub-day baskets STUDIED, none built
    # (R-CL1057-1 (A), RULED 1609); re-opens when CL-1061 is fixed and a basket KC is ruled. Research only, no build
    "1057": FOLDED_DONE,
    # F120 (session A6, 2026-12-04, ledger addendum 1608; vault a49b95c5): CL-1056 tools/nightly_phases.py sets the
    # UTF-8 console first in main, the CL-853 form. Fix dd3b2724
    "1056": FOLDED_DONE,
    # F16 (session A2, 2026-12-04, ledger addendum 1604; vault 95e86a7): CL-1058 the leg key gets one grammar,
    # testing/leg_keys.py owns build and parse, every reader reads through it. Build bf664a6b
    "1058": FOLDED_DONE,
    # F20 (session A8, 2026-12-04, ledger addendum 1616; vault fe3cc223): CL-1068 fix_blast's before-copy is built
    # by the after-copy's builder, the heartbeat is set aside, an empty blast says NOT A READING. Build 3cef024a
    "1068": FOLDED_DONE,
    # F260 (session A5, 2026-12-04, ledger addendum 1617; vault 48c47418, d3980c97): CL-955 and CL-965 the six
    # run-start TURNOVER entries re-measured in flips on their own basket, every entry labelled as data, a sealed
    # trace test (R-CL955-1). Build 42b32490. CL-1067 the 2026-09-01 entries labelled mean, through their cut.
    # Fix b18d4844
    "955": FOLDED_DONE,
    "965": FOLDED_DONE,
    "1067": FOLDED_DONE,
    # F03 / F25 / F57 fold (session A1, 2026-12-04): the four rows built and recorded, their Status cells FIXED or
    # RULED, but the disposition was not yet written, so open_rows read them OPEN. ~~the queued closes F03-...-429,
    # F25-...-411 and F57-...-437 were certain to fail R (the CL-1058 miss, 0ffb0d5a)~~ (struck 2026-12-04, A1: wrong;
    # each cluster's committed fold note disposes these rows DONE, check R counts them through
    # handoff_check.noted_rows (CL-676), and the close runner writes the disposition. This hand-fold is early, not owed.)
    # CL-1026 zero-volume bars, build 2cb13a03, addendum 1545. CL-918 and CL-1032 build 8ccc9431, addendum 1508.
    # CL-813 ISUS proxy experiments, e99e9427, addendum 1562, R-F57-1 ruled 1595
    "1026": FOLDED_DONE,
    "918": FOLDED_DONE,
    "1032": FOLDED_DONE,
    "813": FOLDED_DONE,
    # F192 / CL-1069 (session A5, 2026-12-04, ledger addendum 1638; vault 906d964d): the addendum number is issued
    # before it is cited and the ledger is rebased inside the landing turn. Build dd8145ab
    "1069": FOLDED_DONE,
    # F20 (session A10, 2026-12-07, ledger addendum 1644; vault 1590ca2e): CL-1088 fix_blast --after REV / --commit SHA
    # blasts one landed commit alone; CL-1101 tracked_at names files from the revision (git ls-tree). Build 34d67a69
    "1088": FOLDED_DONE,
    "1101": FOLDED_DONE,
    # F142 / CL-1345 (session A3, 2026-12-10, ledger addendum 1660; vault bff87c33): the theme map reads a family
    # parked when it has only parked since it last progressed (theme_coverage.history_parked). Build 0f5a6104
    "1345": FOLDED_DONE,
    # F27 (session A10, 2026-12-10, ledger addendum 1665; vault 04b25af7): CL-1228 the fault door asks a relation to every
    # OPEN row on a site the draft cites and writes it into the row (row_relations); CL-1262 external findings intake
    # lists read against the register, PROVISIONAL R-CL1262-1 (READY four-step note). Build 28f06a15
    "1228": FOLDED_DONE,
    "1262": FOLDED_DONE,
    # F74 (session A6, 2026-12-10, ledger addendum 1667; vault e1382996): the scenario declines re-read against
    # runtime/cash_ledger.py, harvest NIL, VERIFIED_ON 2026-12-10 (CL-1380). Build e2ac9265
    "1380": FOLDED_DONE,
    # F272 / CL-1083 (session A15, 2026-12-10, ledger addendum 1670; vault 1a7058aa): the kept-kind reading keeps its
    # wide words, a structural keep is never cleared, and a word-only keep is lifted only by ANOTHER session's recorded
    # reading bound to the row's cells hash, PROVISIONAL R-CL1083-1 (READY four-step note). Build 3c1f1da1
    "1083": FOLDED_DONE,
    # F176 / CL-1184 (session A3, 2026-12-10, ledger addendum 1673; vault 68babcbb): a creation pass no weekly batch
    # control judged is closed retroactively at p = 1 and held at T1 by T2 (batch_control.hold_reason,
    # t2_live_run.batch_control_hold), PROVISIONAL R-CL1184-1 (READY four-step note). Build 47cefec8
    "1184": FOLDED_DONE,
    # F176 / CL-1270 (session A3, 2026-12-10, ledger addendum 1673; vault 68babcbb): WITHDRAWN by the R10 judge
    # (group 4): code_of attributes 261/261 rows to b88fad4. No build is owed
    "1270": FOLDED_STRUCK,
    # F314 / CL-1367 (session A3, 2026-12-10, ledger addendum 1680; vault 3518fc0): the universe writer derives
    # listing status from the cached venue listings and records departures (departures.write_snapshot, wired in
    # run_prospecting). Build d69aa54f
    "1367": FOLDED_DONE,
    # F313 / CL-1366 (session A7, 2026-12-10, ledger addendum 1682; vault 96a880f0): the point-in-time companion
    # runs a station's own averaged position, reads window bounds by date, and records an intraday cell unmeasured,
    # PROVISIONAL R-CL1366-1 (READY four-step note). Build f13feac8
    "1366": FOLDED_DONE,
    # F08 / CL-1064, CL-1394 (session A8, 2026-12-11, ledger addendum 1685; vault 99abea0b): queue_ab_readout.py
    # and batch_close.py set utf8 stdio as main's first two statements (CL-853). Builds 75afd2b3, 457d5f6f
    "1064": FOLDED_DONE,
    "1394": FOLDED_DONE,
    # F74 / CL-1161, CL-1136 (session A6, 2026-12-11, ledger addendum 1690; vault b9360999): the fee-change watcher
    # reads the economics engine's own pass/refuse verdict on each date, not a net-edge-only copy of one limb of the
    # gate; gate scenario E1-3 passes again with its negative control restored. Build 93607baf
    "1161": FOLDED_DONE,
    "1136": FOLDED_DONE,
    # F74 / CL-1162 (session A6, 2026-12-11, ledger addendum 1705; vault 1c22b596): a registry cost-schedule change is
    # told when an admitted tester strategy's verdict stands on the superseded schedule; report only, PROVISIONAL
    # R-CL1162-1 (READY four-step note). Build 0fae9efb
    "1162": FOLDED_DONE,
    # F140 / CL-1430 (session A14, 2026-12-11, ledger addendum 1707): the ratchet pair in tests/test_one_register.py is
    # adjacent again (a hand fold had written a comment between, so fold_apply.apply_pin refused every automatic fold),
    # and a test asks apply_pin itself for the shape. Build dd4b6ca8
    "1430": FOLDED_DONE,
    # F120 / CL-1263 (session A6, 2026-12-11, ledger addendum 1718; vault 717ca9da): every Loop Manager act is a row
    # in the deploy decisions record, a refused launch is LAUNCH_REFUSED with its reason, and the down page names the
    # recorded cause; PROVISIONAL R-CL1263-1 (READY four-step note). Build 396a94dc
    "1263": FOLDED_DONE,
    # F286 / CL-1229..1376 (session A7, 2026-12-11, ledger addendum 1694; vault 7e95d3b5): ten gates that admitted
    # NaN or inf (economics, data integrity, sizing, the T2 live gate, both pearsons, the order boundary) refuse a
    # non-finite input by name. Build 5fa948af
    "1229": FOLDED_DONE,
    "1230": FOLDED_DONE,
    "1231": FOLDED_DONE,
    "1278": FOLDED_DONE,
    "1282": FOLDED_DONE,
    "1283": FOLDED_DONE,
    "1291": FOLDED_DONE,
    "1292": FOLDED_DONE,
    "1357": FOLDED_DONE,
    "1376": FOLDED_DONE,
    # F272 / CL-1438 (session A1, 2026-12-11, ledger addendum 1748): a hand-off record takes back an earlier one only
    # by naming it (`corrects`), and the close's check A reads every record of the hand no later record corrects.
    # CL-1043 was FIXED at 175e710a (addendum 1565) and never recorded here. Build 760edb8c
    "1043": FOLDED_DONE,
    "1438": FOLDED_DONE,
    "1449": FOLDED_DONE,   # DUPLICATE of CL-1438 (A11, F320, vault 1076d67); no build owed
    # F321 / CL-1402, CL-1433 (session A8, 2026-12-11; ledger addenda 1722 and 1735; vault e3af2a18, 15346693): the
    # attention index's long-leg share is produced and a short-leg-only patch scores EXACTLY zero (C-O8), PROVISIONAL
    # R-CL1402-1; its diversification term is the slot score's D from g4's estimator and book (C-O10), and C-O9's
    # latency is reported with no factor (edge life unmeasured, CL-1440), PROVISIONAL R-CL1433-1. Builds b5109ae2, f05e6bcb
    "1402": FOLDED_DONE,
    "1433": FOLDED_DONE,
    # F340 / CL-1346 (session A1, 2026-12-14, ledger addendum 1756): the weekly BHY keeps door_p, and each week
    # record and each promoted block carries door_p's MEASURED over-rejection at its bar, PROVISIONAL R-CL1346-1 (E3).
    # Build 525ffa4c
    "1346": FOLDED_DONE,
    # F74 / CL-1445 (session A6, 2026-12-14, ledger addendum 1764; vault 915d8e03): the focused-set scanner finder
    # reads a scan written as the glob MODULE function (readback_census.load), 2163 pairs added, 0 lost. Build 4ac6752c
    "1445": FOLDED_DONE,
    # F74 / CL-1457 (session A6, 2026-12-15, ledger addendum 1772; vault b86ce117): each standing red no row owns is
    # drafted once for the door (standing_drafts), owner cells <decide>, never from file history; PROVISIONAL
    # R-CL1457-1 (READY four-step note). Build 6e604f05
    "1457": FOLDED_DONE,
    # F211 / CL-1248 (session A6, 2026-12-18; build 6732bd96, addendum 1787): a standing loop that records its own
    # failure on its progress row is read from the tail (health/loop_error.py), capped to AMBER by the loop-stage
    # census and paged once per episode; PROVISIONAL R-CL1248-1 (four-step note research/R-CL1248-loop-recorded-error.md)
    "1248": FOLDED_DONE,
    # F74 / CL-1453 (session A6, 2026-12-15; fix f0af9bb9, addendum 1760, note under 1772; vault 626689f2): the three
    # registry readers go through the void list
    "1453": FOLDED_DONE,
    # F269 / CL-1454, CL-1456 (session A8, 2026-12-14, ledger addendum 1768; vault 29ae6188): the Kraken fee ladder
    # prices the ruled Assets-on-Platform rung (USD 20K, 0.22/0.38, addenda 379 and 1596) through a committed AopRung,
    # and the fee writer records the venue's own AoP value (aop_usd) that cross-checks it. Build cd5e0157
    "1454": FOLDED_DONE,
    "1456": FOLDED_DONE,
    # F204 / CL-1473 (session A6, 2026-12-21, ledger addendum 1802 at a4343abd; vault f2adfd58): a vendor-spelled
    # INSTRUMENT stop holds the live loop's bare-carried order (kill_switch.instrument_stop_keys), PROVISIONAL
    # R-CL796-4 as O4d. Build d7b43f8f
    "1473": FOLDED_DONE,
    # F174 / CL-695 (session A12, 2026-12-18, ledger addendum 1777 at 0fa643f0; vault 2575f85e): CLOSED as studied,
    # as ruled: R-CL695-1 no core-plus-overlay form (addendum 1609), R-CL695-3 (A) close on the per-strategy no
    # (addendum 1630). Re-opens on CL-1070 in the running release AND a repaired pooled test pre-registered;
    # neither held 2026-12-18. Nothing built
    "695": FOLDED_DONE,
    # F212 / CL-1108, CL-1110 (session A3, 2026-12-18, ledger addendum 1778; vault 9db05223): CL-1108 costed and
    # compared, Kraken kept the only crypto route and pinned with its re-raise route, PROVISIONAL R-CL1108-1 (R0);
    # CL-1110 the public Kraken schedule's refutation dated (addendum 360), text only. Build 3c869d23
    "1108": FOLDED_DONE,
    "1110": FOLDED_DONE,
    # F262 / CL-1400 (session A3, 2026-12-21): L01's re-measurement re-built to read the wired loop and
    # split the pool by each row's own count basis, re-run; L01 and L04's Stage-1 re-score recorded.
    "1400": FOLDED_DONE,
    # F70 (2026-12-21, A7): CL-1114 the located witness step for small intraday splits (6ffc3806, behind
    # LOCATED_STEP, R-CL1114-1 PROVISIONAL; addendum 1751); CL-1437 the young-seam ALREADY_ADJUSTED read, cured
    # by that switch (4a8bfbf1); CL-1442 the vendor split break in an adjusted daily read and declared (c02ff031,
    # behind CUT_SERVED, R-CL1442-1 PROVISIONAL); ledger addendum 1794, vault b8a5e62a
    "1114": FOLDED_DONE,
    "1437": FOLDED_DONE,
    "1442": FOLDED_DONE,
    # F268 batches 1 and 2 (session A3, 2026-12-21): the bar loop's order lifecycle reads each answer through its
    # owner (CL-1189, 1190, 1256, 1257, 1335); its --live position follows the venue's fills (CL-1188, 1180, 1249, 1191).
    # Build 392e9afe, ledger addendum 1818.
    "1189": FOLDED_DONE,
    "1190": FOLDED_DONE,
    "1256": FOLDED_DONE,
    "1257": FOLDED_DONE,
    "1335": FOLDED_DONE,
    "1188": FOLDED_DONE,
    "1180": FOLDED_DONE,
    "1249": FOLDED_DONE,
    "1191": FOLDED_DONE,
    # F268 batch 3a (session A3, 2026-12-22): one live pilot book read by T2 and the bar loop before every entry
    # (CL-1187), capped at the ruled envelope (CL-1168; residual CL-1501). Build 6c25a946, ledger addendum 1827.
    "1187": FOLDED_DONE,
    "1168": FOLDED_DONE,
    # F268 / CL-1117 (session A3, 2026-12-22): every real-order sender builds its adapter from the system config;
    # addendum 1653's hold met by CL-1187 and CL-1168. Build 4bf588ab, ledger addendum 1830.
    "1117": FOLDED_DONE,
    # F268 / CL-1166, CL-1330, CL-1375 (session A3, 2026-12-22): the venue's own name at the adapter edge, and a
    # pilot sized from the last trade under any adapter key or the mid. Build 58ae7f36, ledger addendum 1831.
    "1166": FOLDED_DONE,
    "1330": FOLDED_DONE,
    "1375": FOLDED_DONE,
    # F120 / CL-1476 (session A6, 2026-12-22, ledger addendum 1824 at 46481f34; vault b90b2d21): a run-room
    # command's duration is read against its own limit (health/command_headroom.py, HC.command.headroom in
    # shadow), PROVISIONAL R-CL1476-1. Build 936ab9b7, wiring b5aff715 0176aae0 4c87c95c 0002d1c3
    "1476": FOLDED_DONE,
    # F120 / CL-1490 (session A6, 2026-12-22, ledger addendum 1858; vault f650e1e3): the emit lock covers the
    # fence, the seq mint and the write, not the build; owner-checked release; a dead holder is taken at once.
    # Build 3fd05a99
    "1490": FOLDED_DONE,
    # F284 (session A7, 2026-12-22): CL-1135 a timing route is sized on its exposure-matched intercept over its own
    # instrument held, as RULED (R-CL1135-1 E3X-K, ledger addendum 1834; build f787926b, addendum 1844); CL-1509 that
    # build's benchmark read goes through the shared-read door, not a plain open (79915398); vault 3b60f2c7, 9351c4a4
    "1135": FOLDED_DONE,
    "1509": FOLDED_DONE,
    # F268 / CL-1501 (session A3, 2026-12-22): T-R9 applied on the book before every entry at both live senders
    # (runtime/account_cash.py over t2_live_gate.net_book_check). Build 93347e49, ledger addendum 1867
    "1501": FOLDED_DONE,
    # F268 / CL-1208, CL-1209 (session A3, 2026-12-22): the weekly probe re-sends a SELL only when the venue proves
    # it was not placed, and its guards raise explicitly (survive -O). Build afdd305c, ledger addendum 1868
    "1208": FOLDED_DONE,
    "1209": FOLDED_DONE,
    # F268 / CL-1119 (session A3, 2026-12-22): Kraken's 0.001 BTC cap KEPT as RULED (R-CL1119-1, addendum 1886),
    # its refusal names the ruling. Build e9742667, ledger addendum 1887
    "1119": FOLDED_DONE,
    # F231 / CL-1557 (session A12, 2026-12-22, ledger addendum 1894; vault 5c24b775): the fault door asks the
    # break-test lens: a performed test covering the owner module is answered (missed -> CAUGHT later, or unrelated).
    # Build 67eefe7ad
    "1557": FOLDED_DONE,
    # F231 / CL-1560 (session A12, 2026-12-22, ledger addendum 1897): the lens record is read through
    # jsonl_rows.lines, so a row appended onto a NUL run is kept; CL-544 census clean. Build 8dace7b1e
    "1560": FOLDED_DONE,
    # F347 / CL-1463 (session A12, 2026-12-23, ledger addendum 1925): W3 as RULED (addendum 1905), T re-reads an
    # unexcused red at the fold's base and the submitted head and names what began before or after. Build 9f7ac316
    "1463": FOLDED_DONE,
    # F119 / CL-1564 (session A15, 2026-12-23, ledger addendum 1929): the merge-forward no longer puts back a row the
    # shared copy received and then edited (the route records delivery; the walk holds there). Build 93547e82
    "1564": FOLDED_DONE,
    "1567": FOLDED_DONE,
    # F70 (session A7, 2026-12-23, ledger addenda 1879, 1889, 1920, 1922): CL-1549 misplaced_prints deletes only what a
    # stale print can be (93fb4eea); CL-1552 round 5d follows that identity (c0e5c44e); CL-1520 the S9 plant both
    # defences off as RULED (f6266ddf, 1916); CL-1522 re-diagnosed, E0 as RULED (1921). The switch landed 043a5621.
    "1549": FOLDED_DONE,
    "1552": FOLDED_DONE,
    "1520": FOLDED_DONE,
    "1522": FOLDED_DONE,
    "1601": FOLDED_DONE,
    # F284 (session A7, 2026-12-23): CL-1554 the runner's comment on a benchmark hole says the record stays
    # sized against cash, as the owner does (addendum 1844). Build be834314
    "1554": FOLDED_DONE,
    # F140 (session A7, 2026-12-24): CL-1661 a gate needing positional inputs refuses a bare run with an argparse
    # usage exit, read NEEDS_ARGS, not an IndexError read RED; census of scripts/mc_*.py. Build 0e41cded.
    # CL-1104 (A12, build 4d7bf9fb, addendum 1692) the store-write census reads the scheduled scripts; its
    # provisional R-CL1104-1 SETTLED (alerts/rulings.provisionals 2026-12-23, after CL-1523)
    "1661": FOLDED_DONE,
    "1104": FOLDED_DONE,
    # F140 (session A7, 2026-12-24): CL-1390 the builder's focused set selects the decline tripwire by its own
    # surface walk (suite_time SURFACE_CENSUS); CL-1687 runtime/pilot_quantity.py re-read, HARVEST NIL. Build
    # 2abb0153, vault 60db484f
    "1390": FOLDED_DONE,
    "1687": FOLDED_DONE,
    # F268 (session A3, 2026-12-23, ledger addendum 1936): CL-1333/1332 the IBKR snapshot parsed by parse_price, a
    # missing side stays None; CL-1372 a pilot sized by the higher of quote and decision price; CL-1202 the quote's
    # grade and age on the record, a delayed reference no cost. Build bb1e5866, vault 48a8fd73
    "1333": FOLDED_DONE,
    "1332": FOLDED_DONE,
    "1372": FOLDED_DONE,
    "1202": FOLDED_DONE,
    # F314 (session A3, 2026-12-23, ledger addendum 1967): CL-1604 a declared token migration
    # (EOS-USD to A-USD) recorded with its successor, not as an exit. Build 854acd08, vault 41f31b2
    "1604": FOLDED_DONE,
    # F268 (session A3, 2026-12-23): CL-1510 T2's order edge refuses a quote over 20% from the decision
    # price, no decision price, or an IBKR NO_ANSWER grade (RULED R-CL1510-1; build d178a70f, addendum
    # 1954, vault a2e9cb5); CL-1254 an IBKR answer with no order id raises a may-exist submit error, never
    # UNKNOWN/SUBMITTED (build aed094e8, addendum 1976, vault 586a4db)
    "1510": FOLDED_DONE,
    "1254": FOLDED_DONE,
    # F268 (session A3, 2026-12-23, ledger addendum 1978): CL-1344 the broker bar reader refuses a
    # non-finite, inconsistent, duplicated or wrong-pair read by name. Build a4ab09a6, vault 3f4174b
    "1344": FOLDED_DONE,
    # F268 (session A3, 2026-12-23, ledger addendum 1989): CL-1331 T2 reads a fill as whole only when the
    # venue says the order will not trade again; a part fill is read again. Build 6efc3063, vault f3e50c6
    "1331": FOLDED_DONE,
    # F268 (session A3, 2026-12-24, ledger addendum 2002): CL-1301 the quarterly kill drill (SHADOW) and the
    # drift survey run from the nightly through health/scheduled_drills. Build 61911de7, vault be210759
    "1301": FOLDED_DONE,
    # F268 (session A3, 2026-12-24, ledger addendum 2007): CL-1118 and CL-1260 both live senders size the GBP
    # pilot in the listing's currency and price unit through runtime/pilot_quantity. Build e7e17af6, vault a2d5074
    "1118": FOLDED_DONE,
    "1260": FOLDED_DONE,
    # F252 (session A15): CL-1572/1573/1623 built 5405b6e3 (addendum 1959); CL-1630/1631/1632/1635/1636 built
    # bd362479, 52e53f94, 86cc60f2, bd52486d, cbc4e4f8 (addendum 1983)
    "1572": FOLDED_DONE,
    "1573": FOLDED_DONE,
    "1623": FOLDED_DONE,
    "1630": FOLDED_DONE,
    "1631": FOLDED_DONE,
    "1632": FOLDED_DONE,
    "1635": FOLDED_DONE,
    "1636": FOLDED_DONE,
    # F119 (session A15): CL-1302 built 5e06961e (addendum 2000); CL-1303 built f962cf6f (session A10, addendum 1785)
    "1302": FOLDED_DONE,
    "1303": FOLDED_DONE,
    # F357 (session A15): CL-1502 built f4205dc8 (addendum 2005), a dated venue equity record S1-6 reads inside its
    # window; CL-1503 stays open on R-CL1503-1 (built PROVISIONAL at f4205dc8)
    "1502": FOLDED_DONE,
    # F252 (session A15): CL-1679 built a2213a13 (addendum 2027), the missing-agent notice is sent after the revive and
    # says what it did
    "1679": FOLDED_DONE,
    # F306 (session A15): CL-1315 built fe580568 (addendum 2035), the judged row records its object's complexity and a
    # family-level reader measures holdout cost; no penalty moves a verdict
    "1315": FOLDED_DONE,
    # F290 (session A15): CL-1235 built 3cc8c1f0 (addendum 2049), forward_intake.max_drawdown reads a path to zero
    # or below as the loss it is
    "1235": FOLDED_DONE,
    # F299 (session A7): CL-1289 built ed586159, the alignment rule's window refuses a series whose bar closes step
    # backward, and latest_visible_bar refuses two different bars at the newest close
    "1289": FOLDED_DONE,
    # F291 (session A5): CL-1236 built 869a2ce7 (addendum 2058), BucketModel fits at its own round-trip cost and
    # refuses bucket statistics computed at another; the stale cost and edge-bar defaults are removed
    "1236": FOLDED_DONE,
    # F303 (session A7): CL-1310 and CL-1311 built ffa20c4a, a judged calendar rule records its timing luck (its
    # calendar lagged 0..20 trading days; a basket at every phase of its cycle) and every judged row its path
    # through ten named, sourced crisis windows; records, gates False
    "1310": FOLDED_DONE,
    "1311": FOLDED_DONE,
    # F16 (session A15): CL-1696 built 28a82827 (addendum 2066), the release replay's unchanged and unmeasured lists
    # name strategies through leg_keys.strategy_of
    "1696": FOLDED_DONE,
    # F288 (session A7): CL-1233 and CL-1325 built f322a558 and d02565f2, config/system.yaml is validated against
    # config_schema.SYSTEM_SCHEMA at RuntimePipeline construction (the two dead economics keys INERT at their
    # implemented value), and switch_census lists every code-level switch
    "1233": FOLDED_DONE,
    "1325": FOLDED_DONE,
    # F296 (session A7): CL-1286 built b7070901, tools/close_queue.py status and report are reads (neither starts the
    # close runner); the runner's state is read from its stamp and the new `start` verb is the named act
    "1286": FOLDED_DONE,
    # F295 (session A2): CL-1285 built 5fc4127e1, every finished register row has a REACH against the adopted
    # release (fix_adoption.py, by git ancestry of its cited commits), and the daily digest carries the counts
    "1285": FOLDED_DONE,
    # F317 (session A6): CL-1379 built 8e22bdc56, the capital framework sizes no leg with a recorded
    # route absence or a share below one opening unit (dropped one at a time, the book re-solved)
    "1379": FOLDED_DONE,
    # F300 (session A15): CL-1304 built 18bbdc58 (addendum 2076), a combinatorially purged
    # cross-validation of the development span recorded beside the walk-forward, never gating
    "1304": FOLDED_DONE,
    # F304 (session A15): CL-1312 built 0b6a3f2f8 (addendum 2079), a capacity reading (the notional at
    # which the evidence's mean step return is eaten by modelled impact) recorded beside every T2 budget
    "1312": FOLDED_DONE,
    # F312 (session A9): CL-1365 built f2a88e05, tester intake and re-entry read a strategy's family,
    # instrument and legs against its spawn record (CL-30 map-1 through the shape); absences halt
    "1365": FOLDED_DONE,
    # F315 (session A7): CL-1368 built c6b7306d4, a fill receipt is crossed against the held fill it attests by
    # (venue, fill_id); the book refuses a contradicted store by name and the panel shows a receipt only where it attests
    "1368": FOLDED_DONE,
    # F285 (session A7): CL-1224, CL-1225, CL-1226, CL-1280, CL-1356 built f77d85738, the alert queue's incident
    # lifecycle follows the condition: an acked key resolves and its recurrence pages, an unread source holds
    # its keys unobserved, an ack names its update and sender, a ruling raise resolves by its answer;
    # CL-1224 PROVISIONAL R-CL1224-1 (four-step note research/R-F285-alert-incident-lifecycle.md), a daily
    # standing-incidents list
    "1224": FOLDED_DONE,
    "1225": FOLDED_DONE,
    "1226": FOLDED_DONE,
    "1280": FOLDED_DONE,
    "1356": FOLDED_DONE,
    # F197 (session A6): CL-1701 built fe19e4513 (addendum 2088), ask_readiness F1 and F2 read which key names a
    # deciding input by words (prereg_feasibility.names_deciding), so a gate's state names never read as one
    "1701": FOLDED_DONE,
}


#: F86 WORK-ORDER-RETIREMENT (CL-291; session prod-8a, 2026-10-19) — THE KEY
#: FROM A HEALTH CONDITION TO THE FAULT(S) THAT DESCRIBE IT, DECLARED HERE.
#:
#: `fix_loop.condition_key` (the stable finding id, `F-MECH-CORRECT-Q34.C1`,
#: `F-CAP-adaptive_apex_health_x.py`) -> the CL ids whose fix would retire the
#: condition's work order. The health checker's close pass
#: (`adaptive_apex/health/order_retirement.py`) joins on EXACT equality and
#: never infers a key from text: on 2026-10-16, 33 of 40 textual matches
#: between live orders and fault rows were the class string CAP.G8 inside
#: CL-108's prose (addendum 766). A candidate is printed by
#: `tools/order_keys.py` for the session that logs or folds the fault to
#: DECLARE here, in the same act as the `CL_DISPOSITION` entry.
#:
#: With a key, a CL that is DONE — its row BUILT-AND-VERIFIED in `done_index`
#: AND its own Status not declaring OPEN (R-F86-3) — retires the order once
#: the detector is quiet on run days after the DONE date, with the proof
#: written on the order; a DONE whose condition fires after its date is a
#: FALSE DONE, named nightly on `HC.fixloop.retirement`. Without a key the
#: order follows I54's three-quiet-day close unchanged. Coverage is
#: forward-only (REG-36b's floor): nothing retrofits keys to the orders
#: standing on 2026-10-19. Each key names the addendum that declared it.
CONDITION_FAULTS: dict = {
    # F74 / CL-511 (session A6, 2026-11-19, research/R-CL511-first-keys.md; the F74 addendum records it): the first key. The order
    # WO-2026-10-06-0003 is CL-106's own detector (CL-106's row: "measured 2026-10-05 by
    # `HC.arch.cited_values`"). At d1a92fb1 the receipt names 10 UNBACKED constants and 2 misnamed
    # titles: CL-106 covers 6 of the 10 and R-EST-9, plus a third R-CL-16 95% claim (mc_cl199 SIZE_MAX)
    # of its own class; CL-868 is the other four and the second misnamed title, which are the detector
    # reading non-claims. Both must be DONE, and the detector quiet after, to retire the order; a key
    # to CL-106 alone would read FALSE DONE the day CL-106 is fixed. Every other order's candidate was
    # read and refused (research/R-CL511-first-keys.md).
    "F-MECH-ARCHITECTURE-HC.arch.cited_values": ("CL-106", "CL-868"),
}


#: ROWS KNOWN TO BE MIS-SHAPED, and it may only SHRINK.
#:
#: L08 `CR-ROW-SHAPE` (fault CL-107). Each of these carries a BARE `|` inside a
#: cell — absolute-value notation such as `|ρ₁|` or `|δ̂|` — which no reader can
#: tell from a column separator, so `Issuance.cell` refuses them. They are
#: declared here rather than repaired because the fold's own line is *"You never
#: write: a fault row's existing words"*: the repair is one escaped character in
#: a cell whose words are not engineering's.
#:
#: MEASURED 2026-10-06 from the registers themselves, never typed:
#: `scripts/measure_register_row_shape.py`. `tests/test_register_row_shape.py`
#: holds this equal to what the files contain, in BOTH directions — a tenth
#: mis-shaped row fails, and so does an excuse for a row that is no longer
#: mis-shaped. **CL-28 is deliberately absent:** it was correctly escaped all
#: along and the escape-aware `_cells` reads it, so it needs no excuse.
#:
#: SHRUNK 2026-10-09 by F46 (CL-161, addendum 669): ~~"CL-15", "CL-76",
#: "CL-77"~~ — their eight content pipes are escaped (ruling R-F46-2,
#: self-resolved, provisional), each new line un-escaping to its old line
#: exactly. Declaring them protected them from this parser and NOT from the
#: writer that damaged them: Obsidian's table editor splits on a bare pipe and
#: pads inside the cell, and honours `\|`. The retired-items rows are a
#: closed register and stay declared.
MISSHAPED_ROWS: tuple = (
    "CP-G1", "CP-G2", "CP-Q3", "CP-Q4", "REG-42",   # retired-items.md
)


@dataclass(frozen=True)
class Issuance:
    """One id, issued once, by one site.

    `qualified` is the resolvable form. `local` is the token as the register
    actually writes it, which for LEG and RET is a bare integer — the tool
    resolves it, it does not rename it.
    """

    qualified: str
    prefix: str
    local: str
    register: str
    line: int
    state: IssuanceState
    text: str
    qualified_at_source: bool
    site_key: str
    cells: tuple = ()           # the whole row, for a table site
    #: Does this row have exactly as many cells as its site's header declares?
    #: L08 `CR-ROW-SHAPE` (fault CL-107). False means a cell cannot be located
    #: at all — not that it is empty — and `cell()` refuses rather than
    #: returning whatever a shifted index lands on.
    shape_ok: bool = True

    def cell(self, column: str) -> str:
        """One cell of this row, by its HEADER NAME rather than its index.

        By name because an index is what `scripts/check_claim.py` had wrong:
        it read the id from position 1, which is the position in a table
        schema the live register stopped using. A name survives a column
        being inserted; an index does not.

        **AND A NAME DOES NOT SURVIVE A ROW GAINING A DELIMITER** — L08, fault
        CL-107. If this row's width differs from its header's, the mapping from
        name to cell is undefined and this RAISES. It does not return `""`:
        an empty string is a value, and a caller cannot tell it from a cell
        that is genuinely blank. The row is still in the index and still
        reports its id (`shape_ok` is False), so the fault is visible rather
        than silently served or silently dropped.

        The posture is this module's own, one level down: `_parse_table_site`
        already raises `RegisterShapeChanged` when a declared header is absent,
        because *"A parser that silently finds nothing would report zero
        collisions and read as a pass."*
        """
        site = SITE_BY_KEY.get(self.site_key)
        if site is None or not site.header or not self.cells:
            return ""
        if not self.shape_ok:
            raise RowShapeUnknown(
                f"{self.register}:{self.line} ({self.qualified}): the row has "
                f"{len(self.cells)} cells and its header declares "
                f"{len(site.header)}, so column {column!r} cannot be located. "
                f"A literal pipe inside a cell must be written `\\|`. Read the "
                f"row by hand; nothing can read it for you.")
        try:
            i = site.header.index(column)
        except ValueError:
            return ""
        return self.cells[i] if i < len(self.cells) else ""

    @property
    def is_active(self) -> bool:
        return self.state is IssuanceState.ACTIVE


STRUCK = re.compile(r"^~~(.*?)~~$")


def _cells(line: str) -> list:
    r"""One row's cells, splitting on UNESCAPED pipes only.

    L08 `CR-ROW-SHAPE` (2026-10-06, fault CL-107). ~~`line.strip().strip("|")
    .split("|")`~~ — struck. A markdown table escapes a literal pipe as `\|`,
    and the old split honoured no escape, so a correctly written row was torn
    into too many cells and every column after the break was read from the
    wrong place. Measured: of nine mis-shaped rows across the registers, ONE
    (`CL-28`) was correctly escaped and still mis-parsed, with 5 of its 10
    columns wrong — its `Status` read `—` where the row says `OPEN`.

    This fixes that one. The other eight carry a BARE `|` (absolute-value
    notation: `|ρ₁|`, `|δ̂|`), which no reader can disambiguate from a column
    separator — those are refused by `cell()` rather than guessed at, because
    "repair it and carry on" is RFC 9413 §4.1's *"pathological feedback
    cycle"* with this register as the protocol.
    """
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    out: list = []
    cur: list = []
    k = 0
    while k < len(s):
        if s[k] == "\\" and k + 1 < len(s) and s[k + 1] == "|":
            cur.append("|")
            k += 2
        elif s[k] == "|":
            out.append("".join(cur).strip())
            cur = []
            k += 1
        else:
            cur.append(s[k])
            k += 1
    out.append("".join(cur).strip())
    return out


def _is_rule_row(line: str) -> bool:
    """A markdown table's `|---|---|` separator."""
    return bool(re.fullmatch(r"\|[\s:|-]+\|?", line.strip()))


def _clean_token(raw: str) -> tuple:
    """Return (token, state). A `~~38~~` cell is STRUCK and still issued.

    **Emphasis is stripped, and the omission was a real miss.** The register
    writes some ids bold — `| **32a** | Stop discarding the exception
    message ...` — and without this the token read as `**32a**`, matched no
    namespace, and the four steps 32a-32d were invisible to the index. Found
    by reading that table for `REG-36a`, whose pin needs 32a; not by any
    check here.
    """
    raw = raw.strip()
    m = STRUCK.match(raw)
    if m:
        raw, state = m.group(1).strip(), IssuanceState.STRUCK
    else:
        state = IssuanceState.ACTIVE
    raw = raw.strip("*").strip()
    m = STRUCK.match(raw)
    if m:                       # `**~~38~~**` — emphasis outside the strike
        raw, state = m.group(1).strip(), IssuanceState.STRUCK
    return raw.lstrip("#").strip(), state


def _qualify(token: str, site: Site) -> Optional[tuple]:
    """(prefix, local, qualified) for a token, or None if it is not an id.

    A token already carrying a declared prefix keeps it, wherever it appears —
    that is the whole point of a prefix. A bare token takes the site's
    declared default where it has one.

    **A TOKEN THAT CAN DO NEITHER IS RECORDED UNDER `?`, NOT DROPPED, AND
    THAT IS THE WHOLE POINT.** An earlier draft returned None for it, so a
    bare id written into the LIVE register — the one site with no default,
    because it issues qualified ids only — vanished from the index entirely.
    `bare_issuances_at_open_sites()` then returned nothing and the pin passed
    **vacuously against the exact case it exists for.** The planted probe in
    `tests/test_id_registry.py` found it; reading the code did not.
    """
    token = token.strip()
    if not token or set(token) <= set("-: "):
        return None
    m = QUALIFIED.match(token)
    if m:
        prefix, local = m.group(1), m.group(2)
        return prefix, local, token, True
    if site.default_prefix:
        return (site.default_prefix, token,
                f"{site.default_prefix}-{token}", False)
    return "?", token, f"?-{token}", False


def _parse_table_site(text: str, site: Site) -> list:
    """Every row of every table in `text` whose header matches `site.header`.

    The same header may occur several times — retired-items.md carries four
    tables of one schema — so all of them are read, not the first.
    """
    out: list = []
    lines = text.splitlines()
    n = 0
    found_header = False
    while n < len(lines):
        if not lines[n].lstrip().startswith("|"):
            n += 1
            continue
        if tuple(_cells(lines[n])) != site.header:
            n += 1
            continue
        found_header = True
        n += 1
        if n < len(lines) and _is_rule_row(lines[n]):
            n += 1
        while n < len(lines) and lines[n].lstrip().startswith("|"):
            cells = _cells(lines[n])
            if len(cells) > site.id_column and not _is_rule_row(lines[n]):
                token, state = _clean_token(cells[site.id_column])
                q = _qualify(token, site)
                if q:
                    prefix, local, qualified, at_source = q
                    body = cells[site.id_column + 1] if len(
                        cells) > site.id_column + 1 else ""
                    out.append(Issuance(qualified, prefix, local,
                                        site.register, n + 1, state,
                                        body[:180], at_source, site.key,
                                        tuple(cells),
                                        len(cells) == len(site.header)))
            n += 1
    if not found_header:
        raise RegisterShapeChanged(
            f"{site.register}: no table headed {site.header!r} "
            f"({site.what}). The register's shape changed; this site's "
            f"declaration must be re-read against the file, not deleted.")
    return out


def _parse_heading_site(text: str, site: Site) -> list:
    pat = re.compile(site.heading_pattern, re.I)
    out: list = []
    for n, line in enumerate(text.splitlines(), start=1):
        m = pat.match(line)
        if not m:
            continue
        token, state = _clean_token(m.group(1))
        if "~~" in line[:m.end()]:
            state = IssuanceState.STRUCK
        q = _qualify(token, site)
        if q:
            prefix, local, qualified, at_source = q
            out.append(Issuance(qualified, prefix, local, site.register,
                                n, state, line.strip()[:180], at_source,
                                site.key))
        else:
            out.append(Issuance(f"?-{token}", "?", token, site.register,
                                n, state, line.strip()[:180], False,
                                site.key))
    if not out:
        raise RegisterShapeChanged(
            f"{site.register}: no heading matched {site.heading_pattern!r} "
            f"({site.what}).")
    return out


# F100 / CL-342 (addendum 845, item 1): the one resolver - AMOS_VAULT, else the
# home default. Evaluated at import, as before; vault_path says why.
from .vault_path import vault_root as _vault_root  # noqa: E402
DEFAULT_VAULT = _vault_root()
BUILD_DIR = ("05-build",)


@dataclass(frozen=True)
class Index:
    """Every issuance the declared sites hold, and the questions over them."""

    issuances: tuple

    # -- resolution -------------------------------------------------------

    def by_qualified(self, qualified: str) -> tuple:
        return tuple(i for i in self.issuances if i.qualified == qualified)

    def by_local(self, local: str) -> tuple:
        """Every space that issues this bare token.

        **This is the function the two recorded defects needed.** More than
        one result is not an error to be hidden; it is the answer — the token
        is ambiguous, and a reader who resolves it locally gets one of these
        and no warning that the others exist.
        """
        local = local.strip().lstrip("#").strip()
        return tuple(i for i in self.issuances if i.local == local)

    def resolve(self, token: str) -> tuple:
        """Resolve either form. A qualified token is unambiguous by design."""
        token = token.strip().lstrip("#").strip()
        if QUALIFIED.match(token):
            return self.by_qualified(token)
        return self.by_local(token)

    # -- the checks -------------------------------------------------------

    def restated_ids(self) -> dict:
        """Qualified ids stated at more than one site. INFORMATION, not a fault.

        One id denoting one item in two files is a restatement, and the
        estate does it deliberately: `m14-stage1-items.md` states `M14-38` at
        length and says in its own words that the item *"now lives as a row
        in open-items.md's new-schema register"*. RFC 8141's uniqueness
        clause is about a name never denoting two RESOURCES, which this does
        not breach.
        """
        seen: dict = {}
        for i in self.issuances:
            seen.setdefault(i.qualified, []).append(i)
        return {q: v for q, v in seen.items() if len(v) > 1}

    def bare_issuances_at_open_sites(self) -> tuple:
        """**THE FORWARD HALF OF THE PIN, AND IT MUST BE EMPTY.**

        A token written WITHOUT a prefix, at a site still open for issuance.
        That is the next collision before it happens, and it is the only
        half of "no two registers may issue the same id" that can be made
        true: the historical collisions cannot be removed, because every one
        is cited by dated addenda in an append-only ledger and because
        renaming a governance row is not engineering's act.

        **Bareness is a property of the token AS WRITTEN, not of its local
        part.** `REG-40`'s local part is the bare integer 40 and `REG-40` is
        namespaced. A first draft tested the local part and flagged
        twenty-two correctly-namespaced rows — a check that would have taught
        the next reader the opposite of the rule it enforces.
        """
        return tuple(i for i in self.issuances
                     if not i.qualified_at_source
                     and not SITE_BY_KEY[i.site_key].closed)

    def bare_census(self) -> dict:
        """Per closed site, the exact set of bare locals it issues.

        Pinned by the suite as a set that may SHRINK and never GROW. A new
        bare id anywhere in the estate's registers therefore turns the suite
        red on the commit that writes it, which is the only moment the cost
        of fixing it is small.
        """
        out: dict = {}
        for i in self.issuances:
            if not i.qualified_at_source:
                out.setdefault(i.site_key, set()).add(i.local)
        return {k: frozenset(v) for k, v in out.items()}

    def cross_space_collisions(self) -> dict:
        """**THE HISTORICAL HALF: one token, two spaces, two different items.**

        Reported, never amended (the pattern
        `tests/test_register_size_conformance.py` states for itself: it
        detects and reports; it never amends). The suite asserts this set
        does not GROW, which makes it a ratchet that can only close.
        """
        by_local: dict = {}
        for i in self.issuances:
            by_local.setdefault(i.local, set()).add(i.prefix)
        return {loc: sorted(p) for loc, p in by_local.items() if len(p) > 1}

    def closed_spaces(self) -> tuple:
        return tuple(n.prefix for n in NAMESPACES
                     if n.status is SpaceStatus.CLOSED)

    def candidates_for(self, local: str) -> tuple:
        """Every qualified id whose local part is this token. NEVER collapsed.

        **It returns a list and refuses to pick.** An earlier draft returned
        the unique candidate where exactly one existed, and the first run
        resolved cost-and-paper's item 35 to `LEG-35` — a different item —
        because the live register issues `REG-35a` through `REG-35e` and
        never a bare `REG-35`. That is the `REG-35c` defect reproduced by the
        tool written to catch it. A reader needs the candidates and the
        ambiguity, not a confident wrong answer, which is what they already
        had.
        """
        local = local.strip().lstrip("#").strip()
        return tuple(sorted({i.qualified for i in self.issuances
                             if i.local == local}))


def build_index(vault: Optional[Path] = None,
                sites: Iterable = ISSUANCE_SITES) -> Index:
    """Parse every declared site. Raises if a register is absent or reshaped.

    Determinism: the only input is the files' content. No clock is read and
    nothing is cached.
    """
    root = (vault or DEFAULT_VAULT).joinpath(*BUILD_DIR)
    out: list = []
    for site in sites:
        path = root / site.register
        if not path.is_file():
            raise RegisterShapeChanged(
                f"{site.register}: not found under {root}. The vault is "
                f"granted by --add-dir and is legitimately absent in some "
                f"environments — callers that tolerate that must check "
                f"`vault_present()` first rather than catching this.")
        text = path.read_text(encoding="utf-8", errors="replace")
        try:
            if site.kind == "table":
                out.extend(_parse_table_site(text, site))
            else:
                out.extend(_parse_heading_site(text, site))
        except RegisterShapeChanged as e:
            # F46 (CL-146): every reader failed at once on 2026-10-08 and none
            # said why. The raise stands — readers stay fail-closed — and now
            # carries the cause and the safe route when an editor re-rendered
            # the table. Imported here: the module imports this one.
            from adaptive_apex.governance.register_shape import explain
            hint = explain(text, site.register)
            if not hint:
                raise
            raise RegisterShapeChanged(f"{e} {hint}") from e
    return Index(tuple(out))


def vault_present(vault: Optional[Path] = None) -> bool:
    """Whether every declared register is readable.

    Separated from `build_index` deliberately, and for the reason
    `test_register_size_conformance.py` states in its own docstring: a check
    must skip by ABSENCE only, never by a parse failure that would let a real
    divergence read as "not checked".
    """
    root = (vault or DEFAULT_VAULT).joinpath(*BUILD_DIR)
    return all((root / s.register).is_file() for s in ISSUANCE_SITES)


def build_index_at(vault: Optional[Path], commit: str,
                   sites: Iterable = ISSUANCE_SITES) -> Index:
    """Parse every declared site AS COMMITTED at one vault commit (CL-335).

    R-CL335-1, ruled by Hussain 2026-10-20 (ledger addendum 819, "adopt e."):
    the register ratchet reads the vault at the commit its literal was
    measured at, recorded beside the literal, so its verdict is a function of
    the repo commit alone. `build_index()` reads the WORKING COPY, which every
    session's door writes uncommitted, so a fault logged anywhere turned the
    ratchet RED for every session (research/R-CL335-ratchet-vault-pin.md).
    git's own answer to one repository depending on another that moves
    independently is the same: the depending repository records the other's
    commit (gitsubmodules(7), the gitlink).

    The same parsers `build_index` uses; only the bytes' source differs. A
    commit the vault does not hold, or a register absent at it, RAISES
    `RegisterShapeChanged` naming the commit - never a silent empty read.
    Determinism: the input is git objects, which do not move.
    """
    import subprocess
    root = vault or DEFAULT_VAULT
    out: list = []
    for site in sites:
        rel = "/".join(BUILD_DIR + (site.register,))
        r = subprocess.run(["git", "-C", str(root), "show", f"{commit}:{rel}"],
                           capture_output=True)
        if r.returncode != 0:
            raise RegisterShapeChanged(
                f"{rel} is not readable at vault commit {commit!r} in {root}: "
                f"{r.stderr.decode('utf-8', errors='replace').strip()[:160]}. "
                f"A pin the vault does not hold is refused, never read as "
                f"empty (CL-335).")
        text = r.stdout.decode("utf-8", errors="replace")
        if site.kind == "table":
            out.extend(_parse_table_site(text, site))
        else:
            out.extend(_parse_heading_site(text, site))
    return Index(tuple(out))


def unfolded_cl_ids(index: Index, disposition: Optional[dict] = None) -> list:
    """The active fault ids with no disposition - the ratchet's quantity.

    One definition, read by the ratchet tests in `tests/test_one_register.py`,
    by `tools/ratchet_pin.py` when a fold measures the literal, and by the
    plants, so the number a fold writes and the number the test reads cannot
    be two filters. Sorted numerically.
    """
    disp = CL_DISPOSITION if disposition is None else disposition
    return sorted((i.local for i in index.issuances
                   if i.prefix == "CL" and i.is_active and i.local not in disp),
                  key=int)


def cl_ids_since_pin(pinned: Index, live: Index) -> list:
    """The fault ids active on `live` that the pinned index does not carry.

    CL-335's stated gap, named: under the pin a fault logged after it does not
    move the ratchet until the next fold re-pins. This is the NON-GATING line
    that names them; nothing fails on it. Such a row is still held the day it
    is logged by its FAULT_CLASS entry and its cluster (the door writes both).
    """
    at_pin = {i.local for i in pinned.issuances if i.prefix == "CL"}
    return sorted({i.local for i in live.issuances
                   if i.prefix == "CL" and i.is_active and i.local not in at_pin},
                  key=int)


class PinRefused(ValueError):
    """A ratchet pin move that would let the ratchet read an OLDER vault."""


def measure_pin(vault: Optional[Path], new: str, old: Optional[str],
                disposition: Optional[dict] = None,
                sites: Iterable = ISSUANCE_SITES,
                old_disposition=None) -> dict:
    """What a fold writes when it moves the ratchet literal (CL-335).

    Resolves `new` to its full commit id, REFUSES a move to a commit that is
    not a descendant of the current pin `old` (a stale fold re-measuring on
    the vault it saw when it started would hide the rows between; measured in
    research/cl335_ratchet_pin/mc_concurrency.py, where the same rule as a
    TEST read 6-13% false REDs and was dropped for this refusal), and returns
    the count at `new` with the ids, and what moved against `old`: the ids
    that left (folded) and the ids that arrived (logged), each named so the
    literal's comment can say which are the fold's own and which a peer's.

    `old_disposition` is what the CURRENT literal was measured against (repo
    HEAD's keys; `tools/ratchet_pin.py` reads them from git). Reading the old
    pin with the fold's NEW dispositions hides the fold's own folds from
    `left` - this function's first draft did exactly that, caught by its twin.
    """
    import subprocess
    root = str(vault or DEFAULT_VAULT)

    def _rev(rev: str) -> str:
        r = subprocess.run(["git", "-C", root, "rev-parse", "--verify",
                            f"{rev}^{{commit}}"], capture_output=True, text=True)
        if r.returncode != 0:
            raise PinRefused(f"vault commit {rev!r} is not in {root}")
        return r.stdout.strip()

    full = _rev(new)
    before = None
    if old:
        old_full = _rev(old)
        anc = subprocess.run(["git", "-C", root, "merge-base", "--is-ancestor",
                              old_full, full], capture_output=True)
        if anc.returncode != 0:
            raise PinRefused(
                f"vault commit {full[:7]} does not descend from the current pin "
                f"{old_full[:7]}: re-measure at the vault HEAD, never an older one")
        before = set(unfolded_cl_ids(
            build_index_at(vault, old_full, sites),
            disposition if old_disposition is None else old_disposition))
    ids = unfolded_cl_ids(build_index_at(vault, full, sites), disposition)
    out = {"pin": full, "count": len(ids), "ids": ids}
    if before is not None:
        out["left"] = sorted(before - set(ids), key=int)
        out["arrived"] = sorted(set(ids) - before, key=int)
    return out



# =================================================== DESIGN-CODE SPACES (CL-795)
#
# CL-795 / R-CL795-1 (F203; RATIFIED by Hussain as recommended, ledger
# addendum 1542 item 4): "four id spaces are declared in id_registry; nothing
# is renamed." Research: research/R-F203-arch-ratifications.md 11.3, 13.3.
#
# THE GAP (R3). A bare two-character code such as G4 has several meanings in
# this estate: the §43 gate, the scenario family of vault 02-scenarios/
# (G4-1..G4-4), and the register row GOV-G4. Measured 2026-12-02: 12 scenario
# families (D1-D5, E1-E3, G1-G4) share their code with a bare design code, and
# tools/id_namespace.py --check G4 returned only GOV-G4, while --check D5
# and --check E1 returned NOTHING ISSUES IT although §28 D5 and Fix 3's E1
# are both written. The note's own author had to tell §28's D5 from scenario
# D5-2 by hand.
#
# WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE. The ruling asks for the
# spaces to be DECLARED. Each is also READ from the document that issues it,
# so a code added there resolves without an edit here, and a source that stops
# parsing RAISES (RegisterShapeChanged) rather than reading as "no meaning",
# the silent-empty failure this module's docstring refuses.
#
# THE STATED LIMIT (note 13.3): this warns a reader who asks and stops no
# writer. Nothing is renamed: O1 (rename the families) costs 213 files of
# literals and the hash-pinned oracles; O2 (rename the design codes) cannot
# reach §43's gates. The prose convention that goes with it: a scenario family
# is written with its member suffix (G4-3) or the word "family".
#
# PREFIXES (R1: CHOSEN A PRIORI, there being no source that names these
# spaces). Short, upper-case, and disjoint from every register prefix above,
# so QUALIFIED never matches one: they qualify a code when a reader needs to,
# and are never written into a document by this module.

DESIGN_SPACES: tuple[Namespace, ...] = (
    Namespace(
        prefix="SCN",
        title="Scenario families",
        authority="the scenario register, vault 02-scenarios/ (§46)",
        status=SpaceStatus.OPEN,
        note="A family is the part of a scenario id before its member number: "
             "G4 is the family of G4-1..G4-4. Read off every scenario id "
             "written in 02-scenarios/.",
    ),
    Namespace(
        prefix="GATE",
        title="Governance gates",
        authority="ARCH-06 §43 (amended only under §51)",
        status=SpaceStatus.OPEN,
        note="G0-G8, read off §43's gate table. G1-CERT and G6-1..G6-3 are "
             "sub-clauses of a gate, not gates of their own.",
    ),
    Namespace(
        prefix="DD",
        title="ARCH-06 design decisions",
        authority="ARCH-06 (§21, §28) and Fix 3 as ratified into it",
        status=SpaceStatus.OPEN,
        note="D1-D4 are Fix 3's decisions; D5 and D6 are §28 [AMENDED v1.3]; "
             "D7 is §21 [AMENDED v1.4]. One space, because they were numbered "
             "as one series.",
    ),
    Namespace(
        prefix="ESC",
        title="Fix 3 escalation paths",
        authority="03-decisions/FIX3-progression-axis-mapping.md",
        status=SpaceStatus.CLOSED,
        note="E1-E7, the seven escalation paths Fix 3 catalogues; each is "
             "closed by a design decision. CLOSED: a catalogue of found gaps, "
             "not a series that grows.",
    ),
)

DESIGN_SPACE_BY_PREFIX = {n.prefix: n for n in DESIGN_SPACES}
if set(DESIGN_SPACE_BY_PREFIX) & set(NAMESPACE_BY_PREFIX):     # pragma: no cover
    raise RuntimeError("a design-code space reuses a register prefix")

#: A bare design code: one letter, one digit, nothing after. G4-3 is a
#: scenario MEMBER, not a code, and resolves through no design space.
DESIGN_CODE = re.compile(r"^[A-K][0-9]$")

# Each source: (prefix, vault-relative path or glob, pattern). The pattern's
# group 1 is the code; group 2, where present, is the text shown beside it.
_SCENARIO_ID = re.compile(r"(?<![A-Za-z0-9_-])([A-K][0-9])-[0-9]+(?![0-9])")
DESIGN_SOURCES: tuple = (
    ("GATE", "01-architecture/S43-governance-gates.md",
     re.compile(r"^(G[0-9])(?: \(redefined\))? \| (.*)$")),
    ("DD", "01-architecture/S28-infrastructure-and-deployment.md",
     re.compile(r"^\[AMENDED v[0-9.]+\] (D[0-9])\. (.*)$")),
    ("DD", "01-architecture/S21-decision-architecture.md",
     re.compile(r"^\[AMENDED v[0-9.]+\] (D[0-9])\. (.*)$")),
    ("DD", "03-decisions/FIX3-progression-axis-mapping.md",
     re.compile(r"^\*\*(D[0-9]) — (.*?)\*\*")),
    ("ESC", "03-decisions/FIX3-progression-axis-mapping.md",
     re.compile(r"^\| \*\*(E[0-9])\*\* \| \*\*(.*?)\*\*")),
    ("SCN", "02-scenarios/*.md", _SCENARIO_ID),
)


@dataclass(frozen=True)
class DesignMeaning:
    """One meaning of a bare design code: which space, and where it is written."""

    space: str
    code: str
    source: str
    line: int
    text: str


def design_index(vault: Optional[Path] = None) -> dict:
    """Every bare design code each declared source writes, first place first.

    Raises RegisterShapeChanged when a declared source is missing or yields
    nothing: an empty read would report "no other meaning", which is exactly
    the confident wrong answer the gap is about.
    """
    root = Path(vault or DEFAULT_VAULT)
    out: dict = {}
    for prefix, rel, pattern in DESIGN_SOURCES:
        paths = sorted(root.glob(rel)) if "*" in rel else [root / rel]
        found = 0
        for path in paths:
            if not path.is_file():
                raise RegisterShapeChanged(
                    f"design-code source {rel} is not in {root}: the {prefix} "
                    "space cannot be read, and reading it as empty would "
                    "report no meaning")
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            for n, line in enumerate(lines, 1):
                hits = (list(pattern.finditer(line)) if prefix == "SCN"
                        else [m for m in [pattern.match(line)] if m])
                for m in hits:
                    found += 1
                    code = m.group(1)
                    if (code, prefix) in out:
                        continue
                    text = (m.group(2).strip() if prefix != "SCN"
                            else f"scenario family {code} (written {m.group(0)} here)")
                    out[(code, prefix)] = DesignMeaning(
                        prefix, code, path.relative_to(root).as_posix(), n,
                        text[:160])
        if not found:
            raise RegisterShapeChanged(
                f"design-code source {rel} yields no {prefix} code: its shape "
                "changed, and an empty read would report no meaning")
    return out


def design_meanings(token: str, vault: Optional[Path] = None) -> list:
    """Every design-code meaning of token, one per space, never one picked.

    [] for anything that is not a bare design code (33, G4-3) or that no
    declared source writes (G9).
    """
    code = token.strip().upper()
    if not DESIGN_CODE.match(code):
        return []
    index = design_index(vault)
    return [index[(code, n.prefix)] for n in DESIGN_SPACES
            if (code, n.prefix) in index]
