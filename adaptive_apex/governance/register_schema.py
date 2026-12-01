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

**WHAT IT DOES NOT DO, stated.** It reads only the table the test reads;
the legacy and superseded tables and `retired-items.md` are not the test's
and are not read here. It keys a breach on (check, row id), so a row that
already breaks a check at HEAD may be edited and still break it, and that is
not refused (inherited, by the census rule). A register missing its declared
header raises `RegisterShapeChanged` at HEAD or in the commit, and that is
`register_shape`'s to report: here it is a refusal naming the cause.

**ONE COPY OF THE SCHEMA.** The vocabulary, the one-line limit and the
verdict words below are the test's constants, restated because library code
does not import a test module; `tests/test_cl1009_register_schema_route.py`
asserts they EQUAL the test's, so the two cannot drift apart.
"""
from __future__ import annotations

from typing import Iterable, List, Optional, Set, Tuple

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
    "row-shape": "id_registry.Issuance.cell (CL-107): a row at the header's width",
    "status-vocabulary": "test_the_status_column_is_a_claim_from_a_declared_vocabulary",
    "built-item-one-line": "test_every_row_built_today_is_one_line",
    "built-names-verifier": "test_a_built_claim_names_what_verified_it",
    "no-copied-verdict": "test_no_row_copies_back_a_computed_verdict",
}

Breach = Tuple[str, str]


def violations(text: str) -> Set[Breach]:
    """Every (check, row id) breach of the live register table in `text`."""
    from adaptive_apex.governance.id_registry import ISSUANCE_SITES, _parse_table_site
    out: Set[Breach] = set()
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
    added = sorted(b for b in new - old if b[1] not in allowed)
    return [f"{REGISTER_PATH}: row {rid} breaks the register schema ({check}: "
            f"{CHECKS[check]}); HEAD's row did not. Write the cell in the "
            f"declared form (Status opens with one of {', '.join(STATUS_VOCABULARY)}; "
            f"a BUILT row keeps its Item to {ITEM_MAX_CHARS} characters and fills "
            f"Verified by)"
            for check, rid in added]
