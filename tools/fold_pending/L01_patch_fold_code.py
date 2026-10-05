"""Station 7(b)/(c): CL_DISPOSITION, the fault-log Site, and the one-register
test's extension. Run from the repo root AFTER Hussain's ruling on the site
count. Idempotent: refuses if already applied.
"""
from pathlib import Path

p = Path("adaptive_apex/governance/id_registry.py"); s = p.read_text(encoding="utf-8")
assert "CL_DISPOSITION: dict" not in s, "already applied"

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:70]
    s = s.replace(old, new)

# --- the fault-log Site, APPENDED LAST (index 0 is the live register) -------
rep('''    Site(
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
)
''', '''    Site(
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
''')

rep('''ISSUANCE_SITES: tuple[Site, ...] = (
    Site(
        register="open-items.md",
        kind="table",
        # `Order` added 2026-10-02''', '''#: The fault log's exact header, read off the file 2026-10-05 (ten cells).
FAULT_LOG_HEADER = ("ID", "Fault", "Where", "What happens today",
                    "Evidence (measured / quoted)", "Why it matters", "Owner",
                    "Needs a ruling", "Register row", "Status")

ISSUANCE_SITES: tuple[Site, ...] = (
    Site(
        register="open-items.md",
        kind="table",
        # `Order` added 2026-10-02''')

# --- CL_DISPOSITION beside CPB_DISPOSITION ----------------------------------
rep('''    "39f": "HC-39f",
}
''', '''    "39f": "HC-39f",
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
    # L01 — the pilot's trade unit (addendum %%N%%)
    "37": "CR-PILOT-TRADE-UNIT",
    "38": "CR-PILOT-TRADE-UNIT",
    # the station-1 control: built (addenda 550, 564, 568, 569), closed 2026-10-05
    "89": FOLDED_DONE,
}
''')
p.write_text(s, encoding="utf-8", newline="\n")

# --- tests/test_one_register.py --------------------------------------------
t = Path("tests/test_one_register.py"); u = t.read_text(encoding="utf-8")
def rep2(old, new):
    global u
    assert u.count(old) == 1, old[:70]
    u = u.replace(old, new)

rep2('''def test_only_one_site_is_open_for_issuance(index):
    """The structural form of "one register", from this row's angle."""
    from adaptive_apex.governance.id_registry import NAMESPACE_BY_PREFIX
    open_sites = [s for s in ISSUANCE_SITES if not s.closed]
    assert len(open_sites) == 1, [s.key for s in open_sites]
    assert open_sites[0].register == "open-items.md"
    # And the spaces it issues into are the only OPEN ones.
    open_spaces = {p for p, n in NAMESPACE_BY_PREFIX.items()
                   if n.status is SpaceStatus.OPEN}
    issued_live = {i.prefix for i in index.issuances
                   if i.site_key == open_sites[0].key}
    assert issued_live <= open_spaces
''', '''def test_only_one_site_is_open_for_issuance(index):
    """The structural form of "one register", from this row's angle.

    **AMENDED 2026-10-05 (Hussain's ruling, quoted in the addendum that
    commits this): the premise is "one register issues WORK".** The fault log
    at the end of the same file issues FAULT ids — its own preamble: *"THIS
    IS NOT A SECOND REGISTER ... no build order, no resolutions, no plans"* —
    and had to be declared an issuance site so a register row citing a fault
    cites something (`--check CL-37` read NOTHING ISSUES IT). So: exactly one
    open site whose header is the Seq header (work), at most one open site
    whose header is the fault log's (fault ids), both in open-items.md, and
    nothing else open. A second WORK site still fails here.
    """
    from adaptive_apex.governance.id_registry import (
        FAULT_LOG_HEADER, NAMESPACE_BY_PREFIX)
    open_sites = [s for s in ISSUANCE_SITES if not s.closed]
    work = [s for s in open_sites if s.header == ISSUANCE_SITES[0].header]
    faults = [s for s in open_sites if s.header == FAULT_LOG_HEADER]
    assert len(work) == 1, [s.key for s in work]
    assert len(faults) <= 1, [s.key for s in faults]
    assert len(open_sites) == len(work) + len(faults), [s.key for s in open_sites]
    assert all(s.register == "open-items.md" for s in open_sites)
    # And the spaces they issue into are OPEN ones.
    open_spaces = {p for p, n in NAMESPACE_BY_PREFIX.items()
                   if n.status is SpaceStatus.OPEN}
    for site in open_sites:
        issued_live = {i.prefix for i in index.issuances if i.site_key == site.key}
        assert issued_live <= open_spaces, (site.key, issued_live - open_spaces)
    # The fault log issues ONLY fault ids.
    for site in faults:
        assert {i.prefix for i in index.issuances if i.site_key == site.key} <= {"CL"}
''')

rep2('''    key = ISSUANCE_SITES[0].key
    from adaptive_apex.governance.id_registry import NAMESPACE_BY_PREFIX
    in_register = {i.qualified for i in index.issuances if i.site_key == key}
    stray = [i for i in index.issuances
             if i.site_key != key
             and i.is_active''', '''    key = ISSUANCE_SITES[0].key
    from adaptive_apex.governance.id_registry import (
        FAULT_LOG_SITE, NAMESPACE_BY_PREFIX)
    in_register = {i.qualified for i in index.issuances if i.site_key == key}
    # A fault id is not a live WORK row: the fault log's own preamble says
    # so, and CL_DISPOSITION (below) is what maps each fault to its row.
    stray = [i for i in index.issuances
             if i.site_key != key
             and i.site_key != FAULT_LOG_SITE.key
             and i.is_active''')

u = u.rstrip("\n") + '''


# --------------------------------------------------------------------------
# THE FAULT-LOG FOLD — one mechanism cluster per session from 2026-10-05
# (vault 05-build/fault-build-order.md). Same two directions as the CPB fold,
# with one difference stated: the CPB map had to be COMPLETE on the day it
# landed, because its file was closed. The fault log is OPEN and is folded a
# cluster at a time, so completeness is a RATCHET here — the set of active
# fault ids with no disposition may only shrink — and a fold session that
# leaves it larger has un-folded something.
# --------------------------------------------------------------------------

from adaptive_apex.governance.id_registry import CL_DISPOSITION   # noqa: E402

#: MEASURED 2026-10-05, after the first fold (L01: CL-37, CL-38; the control
#: CL-89): %%NCL%% fault rows, 3 with a disposition. May only fall.
UNFOLDED_CL_BASELINE = %%UNFOLDED%%


def _cl(index):
    return [i for i in index.issuances if i.prefix == "CL"]


def test_the_fault_log_parses_as_an_issuance_site(index):
    """The probe that NOTHING ISSUES IT used to print: every bold CL id is seen."""
    ids = sorted(int(i.local) for i in _cl(index))
    assert ids and ids[0] == 1 and ids == list(range(1, len(ids) + 1)), ids[:5]


def test_the_unfolded_fault_set_may_only_shrink(index):
    undeclared = sorted(i.local for i in _cl(index)
                        if i.is_active and i.local not in CL_DISPOSITION)
    assert len(undeclared) <= UNFOLDED_CL_BASELINE, (
        f"{len(undeclared)} fault ids have no disposition against a baseline of "
        f"{UNFOLDED_CL_BASELINE}: a fault was logged or a fold was undone — "
        f"either fold it (vault 05-build/fault-build-order.md) or lower the "
        f"baseline only when a cluster lands")


def test_every_register_id_a_fault_disposition_names_is_a_live_register_row(index):
    key = ISSUANCE_SITES[0].key
    live = {i.qualified for i in index.issuances if i.site_key == key}
    dangling = [f"CL-{local} -> {row}"
                for local, disposition in sorted(CL_DISPOSITION.items())
                if disposition not in LITERALS
                for row in disposition.split() if row not in live]
    assert not dangling, dangling


def test_a_planted_unfolded_fault_is_caught(index):
    """The probe must fire before its zero is worth anything."""
    planted = dict(CL_DISPOSITION)
    planted.pop("37")
    undeclared = [i.local for i in _cl(index) if i.is_active and i.local not in planted]
    assert "37" in undeclared and len(undeclared) == UNFOLDED_CL_BASELINE + 1
    planted = dict(CL_DISPOSITION)
    planted["37"] = "CR-PILOT-TRADE-UNIT-RENAMED"
    key = ISSUANCE_SITES[0].key
    live = {i.qualified for i in index.issuances if i.site_key == key}
    assert planted["37"] not in live


def test_the_fault_disposition_map_does_not_invent_faults(index):
    issued = {i.local for i in _cl(index)}
    phantom = sorted(set(CL_DISPOSITION) - issued)
    assert not phantom, phantom
'''
t.write_text(u, encoding="utf-8", newline="\n")

# --- tools/id_namespace.py: a CL id's disposition printed as CPB's is --------
n = Path("tools/id_namespace.py"); v = n.read_text(encoding="utf-8")
old_imp = "    CPB_DISPOSITION, DEFAULT_VAULT, FOLDED_DONE, FOLDED_HERE, FOLDED_STRUCK,"
new_imp = ("    CL_DISPOSITION, CPB_DISPOSITION, DEFAULT_VAULT, FOLDED_DONE, FOLDED_HERE,\n"
           "    FOLDED_STRUCK,")
assert v.count(old_imp) == 1; v = v.replace(old_imp, new_imp)
anchor = "            d = CPB_DISPOSITION.get(i.local)"
assert v.count(anchor) == 1
# find the `if i.prefix == "CPB":` block start (the line before the anchor)
k = v.index(anchor)
line_start = v.rfind("\n", 0, k) + 1
indent = v[line_start:k]
block_if = v.rfind("\n", 0, line_start)
cl_block = (
    "        if i.prefix == \"CL\":\n"
    "            d = CL_DISPOSITION.get(i.local)\n"
    "            if d is None:\n"
    "                print(\"      REGISTER ROW: none yet — logged, not yet folded\"\n"
    "                      \" (the method is vault 05-build/fault-build-order.md;\"\n"
    "                      \" tests/test_one_register.py lets the unfolded set only shrink)\")\n"
    "            elif d in (FOLDED_HERE, FOLDED_STRUCK, FOLDED_DONE):\n"
    "                print(f\"      REGISTER ROW: {d} — no row is owed\")\n"
    "            else:\n"
    "                print(f\"      REGISTER ROW: {d}\"\n"
    "                      \"   <- act on this, not on the fault row\")\n"
)
# insert the CL block right before the line that opens the CPB block
cpb_if = v.rfind("        if i.prefix == \"CPB\":", 0, k)
assert cpb_if != -1
v = v[:cpb_if] + cl_block + v[cpb_if:]
n.write_text(v, encoding="utf-8", newline="\n")
print("fold code applied: id_registry (FAULT_LOG_HEADER, Site, FAULT_LOG_SITE, CL_DISPOSITION), test_one_register extended, id_namespace prints CL dispositions")

# --- the ratchet's baseline is MEASURED at apply time, never typed ------------
import os, sys  # noqa: E402
sys.path.insert(0, os.getcwd())
from adaptive_apex.governance.id_registry import DEFAULT_VAULT  # noqa: E402
reg = (DEFAULT_VAULT / "05-build" / "open-items.md").read_text(encoding="utf-8")
n_cl = sum(1 for l in reg.splitlines() if l.startswith("| **CL-"))
u2 = t.read_text(encoding="utf-8").replace("%%UNFOLDED%%", str(n_cl - 3)).replace("%%NCL%%", str(n_cl))
t.write_text(u2, encoding="utf-8", newline="\n")
print(f"baseline: {n_cl} fault rows, unfolded {n_cl - 3}")
