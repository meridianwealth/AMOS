"""Does a register commit make the register's declared schema WORSE? (F46 / CL-1009)

**THE GAP, NAMED BEFORE THE BUILD (R3).** The register's schema is declared
and checked in one place, `tests/test_register_schema_conformance.py`
(REG-37c): a row's Status opens with a word from a declared vocabulary, a row
claiming BUILT keeps its Item to one line and names what verified it, and no
row copies back a computed verdict. The vault commit route
(`safe_commit.plan`, run with `--repo` on the vault) proves line preservation,
pins, end-of-line bytes and control bytes; it never read a row's SHAPE against
that schema. So on 2026-11-29 six Status-cell writes landed through the route
(vault cf591cc, 89cb4f3, fe64619, 622fad1, ba9e597, 7c54757), each a closing
word the vocabulary does not carry (FIXED, DONE) or a struck word at the
cell's start, and the test was first seen as an UNKNOWN red inside an
unrelated close (F128 -256) the next day.

**WHAT THIS DOES.** `violations(text)` reads the live register table of
`05-build/open-items.md` (`id_registry.ISSUANCE_SITES[0]`, the one table the
test reads) through the register's own parser and returns each breach as a
`(check, row id)` pair. `regressions(head_txt, new_txt)` returns the pairs the
NEW text carries that HEAD's does not: the census rule (`commit_guard.
census_regressions`), so a commit is refused only for what it makes worse and
never for a red it inherits. `safe_commit.plan` calls it on the register path.

**WHAT THE CHECK DOES NOT REQUIRE, AND THIS DOES (R3's test).** The test
ratchets two counts (over-long Items, off-vocabulary Statuses) against
baselines and is satisfied while a count stays under them. The guard refuses
any NEW offending row, which is the test docstring's own stated intent
("every new row conforms"), so one row cleaned elsewhere cannot buy room for
a new breach. It also refuses a row the commit makes MIS-SHAPED (a cell count
unlike the header), which the test only meets as an exception from `cell()`.

**THE ORDER COLUMN (F46 / CL-1014, 2026-12-01).** `Order` is DERIVED from
`Status` by `tools/register_order.py` (DONE exactly when the Status leads with
a settled word); a Status write that settles a row moves it, and nothing on
the route regenerated or refused it. I30 drifted so when CL-1009's own cell
fix (vault 18d91c5) rewrote its DONE (not a settled word) as CLOSED (one), as
I60/I61 had on 2026-11-18. `order_drift` asks the tool's own `plan_write`
which Order cells it would rewrite; a Seq drifted in the commit and not at
HEAD is refused as `order-derived`. The route REFUSES rather than
regenerates: it lands only bytes the committer reviewed (the pin rule).

**WHAT IT DOES NOT DO, stated.** ~~It reads only the table the test reads;
the legacy and superseded tables and `retired-items.md` are not the test's
and are not read here.~~ *(Corrected 2026-12-22, F46 / CL-1496, session A11:
the schema checks read only the table the test reads, but ROW SHAPE is now
read on every table site of the register, below.)* `retired-items.md` is not
read here.

**ROW SHAPE ON EVERY TABLE SITE OF THE REGISTER (F46 / CL-1496, 2026-12-22).**
The gap: `row-shape` was read only on `ISSUANCE_SITES[0]`, so on 2026-12-21
vault ae042223 landed CL-1131 and CL-1133 in the FAULT LOG with 11 cells
under a 10-cell header (a bare pipe inside `level|cross_up`); the route named
nothing, and the hand-off check, the claim's ruling check and the dispatcher
then raised `RowShapeUnknown` on them until 3afb0aae. `violations` now reads
every table site declared on the register (`shape_sites`: the legacy and
superseded tables and the fault log) for shape, through the readers' own
parser, keyed on the row id as the live table's rows are. A site whose header
reads at HEAD and not in the commit is `site-absent`, keyed on the site's key,
so the shape read never passes a table by finding nothing; a site already
absent at HEAD is inherited, by the census rule. What it does that the check
need not (R3): the refusal names the cause (a literal pipe) and the cure
(`\\|`), and the census rule lets an inherited mis-shaped row be edited. It keys a breach on (check, row id), so a row that
already breaks a check at HEAD may be edited and still break it, and that is
not refused (inherited, by the census rule). A register missing its declared
header raises `RegisterShapeChanged` at HEAD or in the commit, and that is
`register_shape`'s to report: here it is a refusal naming the cause.

**A SETTLED FAULT-LOG ROW DECLARES ITS RESIDUAL (F257 / CL-1223 D3, R-CL1223-1
PROVISIONAL; `research/R-CL946-close-queue-backlog.md` sections 43 to 47).**
The gap: every open-row reader (`tools/fold_clusters.py`, `red_routing`, the
rulings queue, the dispatcher) reads a Status cell's FIRST word, so a settled
word written over remaining work ("FIXED ... Still OPEN: the throughput gap",
CL-946) counts the row finished, and the work is carried by no row any reader
sees. 15% of settlings state remaining work (12 of 80 hand-labelled, 8.8% to
24.4%) and 6.3% name no carrier (section 47). Nothing on the route asked.
`settling_breaches` reads the FAULT-LOG table (`id_registry.FAULT_LOG_SITE`)
at HEAD and in the commit: a row that reads OPEN at HEAD and settled in the
commit (a TRANSITION, read by `red_routing.row_reads_open`, the readers' own
reading) must carry, outside struck text, `Residual: none` or
`Residual: CL-n[, CL-m ...]`, every named row reading OPEN in the committed
text. A residual not yet logged is logged through the door
(`tools/log_fault.py`) in or before the settling commit. It is a breach
`settled-residual-undeclared` of `regressions`, so the route's one escape
(`--allow-register-schema CL-n`, named in the message) applies and no new
bypass exists. It reads transitions only, so no inherited row can refuse.

What it does that a check need not (R3): the remaining work becomes a row the
first-word readers already count; no reader changes.

Stated limits: the declaration is forced, not proven true (Herzig 2013: a
controlled field is wrong about a third of the time); a `Residual: none` over
real work is watched by section 46's trial, not refused. A row ABSENT at HEAD
and born settled is not a transition and is not read (the door logs rows
OPEN). A Hussain act left over (an install, a rebase) is declared like any
residual; this check cannot tell it from engineering work.

**THE BACKLOG IS COUNTED AND READ (F345 / CL-1459,
`research/R-CL1459-settled-residual-backlog.md`).** The guard above reads
transitions only, so a row settled before it landed is never asked.
`undeclared_settled` names every settled row with no valid declaration, and
`tools/residual_backlog.py` appends, after a row is read against the code and
the record, a dated note carrying the declaration in this grammar and its
basis: the census is the reading's progress, and the readers already count a
carrier it names. A declaration so written is as forced and as fallible as
the guard's (the stated limit above); the census says which rows were read,
not that each reading is right.

**ONE COPY OF THE SCHEMA.** The vocabulary, the one-line limit and the
verdict words below are the test's constants, restated because library code
does not import a test module; `tests/test_cl1009_register_schema_route.py`
asserts they EQUAL the test's, so the two cannot drift apart.
"""
from __future__ import annotations

import re
from typing import Dict, Iterable, List, Optional, Set, Tuple

#: The register file this reads, as a path relative to the vault root.
REGISTER_PATH = "05-build/open-items.md"

#: = `tests/test_register_schema_conformance.py` `ITEM_MAX_CHARS` (REG-37c).
ITEM_MAX_CHARS = 120

#: = that test's `STATUS_VOCABULARY`: CLAIMS a row may make about itself.
STATUS_VOCABULARY = (
    "OPEN", "OPEN-NOT-BLOCKING", "BLOCKED", "BUILT", "DEFERRED", "CLOSED",
    "STRUCK", "RESOLVED", "WITHDRAWN",
)

#: Computed verdicts that `tools/done_index.py` owns (that test's
#: `test_no_row_copies_back_a_computed_verdict`).
VERDICT_WORDS = ("BUILT-AND-VERIFIED", "CLAIMED-NOT-VERIFIED")

#: The checks, by the name a refusal prints, each with the test node it mirrors.
CHECKS = {
    "row-shape": ("id_registry.Issuance.cell (CL-107): a row at the header's width, in the "
                  "live table, the fault log and every other table site of the register "
                  "(CL-1496); a literal pipe inside a cell is written \\|"),
    "site-absent": ("CL-1496: a table site the register declares (id_registry.ISSUANCE_SITES) "
                    "is present at HEAD and absent from the commit"),
    "status-vocabulary": "test_the_status_column_is_a_claim_from_a_declared_vocabulary",
    "built-item-one-line": "test_every_row_built_today_is_one_line",
    "built-names-verifier": "test_a_built_claim_names_what_verified_it",
    "no-copied-verdict": "test_no_row_copies_back_a_computed_verdict",
    "order-derived": ("tests/test_register_order_is_derived.py: the Order column "
                      "is not what tools/register_order.py derives; regenerate it "
                      "(--write on the working copy, or plan_write on a blob)"),
    "settled-residual-undeclared": (
        "CL-1223: a fault-log row settled in this commit must say `Residual: none` "
        "or `Residual: CL-n[, CL-m]`, each named row reading OPEN in the commit; "
        "log a residual not yet logged through tools/log_fault.py first"),
}

#: The one declaration a settling transition carries (CL-1223 D3, section 46).
RESIDUAL_CHECK = "settled-residual-undeclared"
_RESIDUAL_TOKEN = re.compile(r"Residual:")
_RESIDUAL_DECL = re.compile(
    r"Residual:\s*(none|CL-\d+(?:\s*,\s*CL-\d+)*)(?=$|[\s.,;:)\]*_])")

Breach = Tuple[str, str]


def shape_sites() -> Tuple[object, ...]:
    """Every TABLE site declared on the register file after the live table:
    the legacy and superseded tables and the fault log (F46 / CL-1496). Their
    rows are read for SHAPE only; the schema checks stay the live table's."""
    from adaptive_apex.governance.id_registry import ISSUANCE_SITES
    return tuple(s for s in ISSUANCE_SITES[1:]
                 if s.register == REGISTER_PATH.rsplit("/", 1)[-1] and s.kind == "table")


def violations(text: str) -> Set[Breach]:
    """Every (check, row id) breach of the live register table in `text`, plus
    a row of any other table site on the register whose cell count is not its
    header's (`row-shape`, F46 / CL-1496), and such a site whose header is
    absent (`site-absent`, keyed on the site's key)."""
    from adaptive_apex.governance.id_registry import (
        ISSUANCE_SITES, RegisterShapeChanged, _parse_table_site)
    out: Set[Breach] = set()
    for site in shape_sites():
        try:
            rows = _parse_table_site(text, site)
        except RegisterShapeChanged:
            out.add(("site-absent", site.key))
            continue
        out |= {("row-shape", i.qualified) for i in rows if not i.shape_ok}
    for i in _parse_table_site(text, ISSUANCE_SITES[0]):
        if not i.shape_ok:
            out.add(("row-shape", i.qualified))
            continue
        status = i.cell("Status")
        if not status.lstrip("* ").startswith(STATUS_VOCABULARY):
            out.add(("status-vocabulary", i.qualified))
        if "BUILT" in status:
            if len(i.cell("Item")) > ITEM_MAX_CHARS:
                out.add(("built-item-one-line", i.qualified))
            if not i.cell("Verified by").strip(" -—"):
                out.add(("built-names-verifier", i.qualified))
        if any(w in status for w in VERDICT_WORDS):
            out.add(("no-copied-verdict", i.qualified))
    return out


class OrderUnderivable(ValueError):
    """`tools/register_order.py` could not prove an Order-only rewrite."""


def order_drift(text: str) -> List[str]:
    """The Seqs whose WRITTEN `Order` cell differs from the one
    `tools/register_order.py` derives from the same text (F46 / CL-1014).

    The derivation is that tool's own `plan_write`, never a copy of it: the
    Seqs it would rewrite are exactly the drifted ones. `--write` regenerates
    the working copy; for a HEAD-plus-mine blob, `plan_write(text)[0]` is the
    blob with only the moved Order cells rewritten."""
    from tools.register_order import WriteRefused, plan_write
    try:
        return list(plan_write(text)[1])
    except WriteRefused as e:
        raise OrderUnderivable(str(e)) from e


def residual_declaration(status: str) -> Optional[Tuple[str, ...]]:
    """The CL ids a Status cell declares as its residual: () for `Residual: none`,
    None when no declaration is present or any `Residual:` in the cell is not
    in the grammar. Struck text is removed first, as every reader removes it."""
    from adaptive_apex.governance.red_routing import _STRUCK_SPAN
    text = _STRUCK_SPAN.sub("", status or "")
    starts = [m.start() for m in _RESIDUAL_TOKEN.finditer(text)]
    if not starts:
        return None
    ids: List[str] = []
    for k in starts:
        m = _RESIDUAL_DECL.match(text, k)
        if m is None:
            return None
        if m.group(1) != "none":
            ids += [t.strip() for t in m.group(1).split(",")]
    return tuple(ids)


def _fault_rows(text: str) -> Dict[str, object]:
    from adaptive_apex.governance.id_registry import FAULT_LOG_SITE, _parse_table_site
    out: Dict[str, object] = {}
    for i in _parse_table_site(text, FAULT_LOG_SITE):
        if i.prefix == "CL" and i.qualified not in out:
            out[i.qualified] = i
    return out


def undeclared_settled(text: str) -> List[str]:
    """The BACKLOG (F345 / CL-1459): every fault-log CL row that reads settled
    (not OPEN, by `red_routing.row_reads_open`, the readers' own reading) and
    carries no valid declaration (`residual_declaration` is None), in number
    order. `settling_breaches` reads transitions only, so these rows, settled
    before the guard landed (vault 23fbe81, 2026-12-18) or born settled, are
    never asked again; this names them, so a read of the backlog is countable
    and a regrowth is visible. `tools/residual_backlog.py` prints it and
    appends the declaration a row's reading supports. Read on the live vault
    2026-12-22: 1,216 of 1,328 settled rows."""
    from adaptive_apex.governance.red_routing import row_reads_open
    out = [rid for rid, row in _fault_rows(text).items()
           if not row_reads_open(row) and residual_declaration(row.cell("Status")) is None]
    return sorted(out, key=lambda r: int(r.split("-", 1)[1]))


def settling_breaches(head_txt: Optional[str], new_txt: str) -> Dict[str, str]:
    """{row id: why} for every fault-log row SETTLED by this commit without a
    valid residual declaration (CL-1223 D3). A row is settled by the commit when
    it reads OPEN at HEAD and not in `new_txt`; nothing else is read. A HEAD
    with no fault-log table has no transitions; a commit with none raises
    `RegisterShapeChanged`, which `regressions` names."""
    from adaptive_apex.governance.id_registry import RegisterShapeChanged
    from adaptive_apex.governance.red_routing import row_reads_open
    if head_txt is None:
        return {}
    try:
        old = _fault_rows(head_txt)
    except RegisterShapeChanged:
        return {}
    new = _fault_rows(new_txt)
    out: Dict[str, str] = {}
    for rid, row in new.items():
        before = old.get(rid)
        if before is None or not row_reads_open(before) or row_reads_open(row):
            continue
        decl = residual_declaration(row.cell("Status"))
        if decl is None:
            out[rid] = "no `Residual: none` or `Residual: CL-n` in the grammar"
            continue
        shut = [c for c in decl if c not in new or not row_reads_open(new[c])]
        if shut:
            out[rid] = ("its residual names " + ", ".join(shut)
                        + ", which does not read OPEN in this commit")
    return out


def regressions(head_txt: Optional[str], new_txt: Optional[str],
                allow: Iterable[str] = ()) -> List[str]:
    """Refusal reasons for the breaches `new_txt` adds over `head_txt`.

    Empty means nothing is made worse. `allow` names row ids whose new breach
    is deliberate (the committer's word, recorded in the message by
    `tools/safe_commit.py`). A deleted register is not this module's to judge
    (the route's line guards are). A text whose declared header is missing is
    named, never passed."""
    from adaptive_apex.governance.id_registry import RegisterShapeChanged
    if new_txt is None:
        return []
    try:
        new = violations(new_txt)
    except RegisterShapeChanged as e:
        return [f"{REGISTER_PATH}: the commit's register has no live table ({e})"]
    try:
        old = violations(head_txt) if head_txt is not None else set()
    except RegisterShapeChanged:
        old = set()
    allowed = set(allow)
    try:
        new |= {("order-derived", s) for s in order_drift(new_txt)}
        old |= {("order-derived", s) for s in
                (order_drift(head_txt) if head_txt is not None else [])}
    except OrderUnderivable as e:
        return [f"{REGISTER_PATH}: the Order column cannot be derived from the "
                f"commit's register ({e})"]
    try:
        settled = settling_breaches(head_txt, new_txt)
    except RegisterShapeChanged as e:
        return [f"{REGISTER_PATH}: the commit's register has no fault-log table ({e})"]
    added = sorted(b for b in new - old if b[1] not in allowed)
    residual = [f"{REGISTER_PATH}: row {rid} is settled by this commit and breaks the "
                f"register schema ({RESIDUAL_CHECK}: {why}). {CHECKS[RESIDUAL_CHECK]}; "
                f"a deliberate exception is --allow-register-schema {rid}"
                for rid, why in sorted(settled.items()) if rid not in allowed]
    return [_refusal(check, rid) for check, rid in added] + residual


def _refusal(check: str, rid: str) -> str:
    if check == "site-absent":
        return (f"{REGISTER_PATH}: the table site {rid!r} reads at HEAD and not in this "
                f"commit ({check}: {CHECKS[check]}); its header must stay as declared")
    if check == "row-shape":
        return (f"{REGISTER_PATH}: row {rid} breaks the register schema ({check}: "
                f"{CHECKS[check]}); HEAD's row did not. Its cell count is not its "
                f"header's, so every reader of the row raises RowShapeUnknown: escape "
                f"each literal pipe in its cells as \\| (or write the word 'or')")
    return (f"{REGISTER_PATH}: row {rid} breaks the register schema ({check}: "
            f"{CHECKS[check]}); HEAD's row did not. Write the cell in the "
            f"declared form (Status opens with one of {', '.join(STATUS_VOCABULARY)}; "
            f"a BUILT row keeps its Item to {ITEM_MAX_CHARS} characters and fills "
            f"Verified by)")
