"""Which standing-loop code reads the vendor's ADJUSTED close outside the break door? — CL-1474.

**THE GAP, NAMED BEFORE THE BUILD (R3).** F70 / CL-1442 (c02ff031) reads a
vendor split left INSIDE an adjusted series (`series/adjusted_breaks`) at
three places only: `market_data._split_adjusted` (and `_as`),
`split_records.adjusted_daily_witness` and `series/adjusted_source.resolve`.
Every other reader of the vendor's `adjusted_close` gets the column as the
vendor wrote it, and nothing listed those readers, so nothing could say which
ones the break reading leaves out, or keep a new one out. The fault row
(CL-1474) counted them by grep: 37 files of `adaptive_apex/` and `scripts/`
naming both `adjusted_close` and `_ohlcv`. Measured at the build (1c5c10c1),
9 of the 37 are in a standing loop's reach, and most of those WRITE or
DECLARE the column rather than read it as a price.

**WHAT IT DOES.** Over each standing loop's reach (F98's own
`store_write_census.loop_reach`, as `cache_reader_census` does, so the
censuses cannot disagree about what runs) it finds every READ of the adjusted
close:
  * an attribute load `<bar>.adjusted_close` (a vendor `Bar`);
  * a subscript or `.get` by the literal `"adjusted_close"` (a CSV row);
  * a call to `get_daily_ohlcv`, whose rows carry the adjusted close at index 5.
A keyword `adjusted_close=` in a call BUILDS a bar and is not a read; a site
inside the door's own files is the door. A read in a function that also calls
the door (`cut_adjusted`, `_split_adjusted`, `_split_adjusted_as`,
`_adjusted_cut`, `adjusted_source.resolve`/`.load`) is DOOR. Any other read is
a FINDING unless declared in `DECLARED_SITES` with a checked reason, and a
declaration matching no read is STALE.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** The fault's count is a
number; this is a list, per loop, with each reader's reason for standing
outside the door written beside it, so that the day `CUT_SERVED` turns on
the readers it will NOT reach are named, and a new reader cannot join them
unremarked.

**THE HONEST LIMITS, CARRIED.** Static, so it over-approximates what runs; a
read through a positional index of rows from any source other than
`get_daily_ohlcv`, or through a variable holding the field name, is
invisible. Scripts outside every loop's reach (research gates, one-off
fetchers) are out of scope by construction: they decide nothing a loop acts
on.

DETERMINISM: pure functions over files; no clock, no randomness.
"""
from __future__ import annotations

import ast
import pathlib
from typing import Dict, List, Optional, Set, Tuple

from adaptive_apex.governance import store_write_census as _swc

REPO = pathlib.Path(__file__).resolve().parents[2]

FIELD = "adjusted_close"
DOOR, DECLARED, FINDING = "DOOR", "DECLARED", "FINDING"

#: The door's own files: the break reading lives here (CL-1442).
DOOR_FILES = frozenset((
    "adaptive_apex/data_vendors/market_data.py",
    "adaptive_apex/data_vendors/split_records.py",
    "adaptive_apex/series/adjusted_source.py",
    "adaptive_apex/series/adjusted_breaks.py",
))

#: A function calling one of these reads its adjusted close through the door.
#: `adjusted_source`'s readers count only when called on that module, since
#: `resolve` and `load` are common names elsewhere (aux_feeds has its own).
DOOR_CALLS = frozenset(("cut_adjusted", "_split_adjusted", "_split_adjusted_as",
                        "_adjusted_cut"))
DOOR_MODULE_CALLS = frozenset((("adjusted_source", "resolve"), ("adjusted_source", "load")))

#: (file, function, kind) -> why this read stands outside the door, checked by
#: reading the code at f4e6f46f. kind is "attr", "key" or "ohlcv_call".
DECLARED_SITES: Dict[Tuple[str, str, str], str] = {
    # F47 / CL-1480 (2026-12-21): the three breadth writers were NOT REACHED
    # (CL-1474, cfb5508b), on the reading that their incremental windows carry no
    # history. Their STORES do (each symbol's whole series, on one basis since
    # CL-1499), so the reading is made where each store is READ.
    ("adaptive_apex/data_vendors/aux_feeds.py", "_ask_constituent", "attr"):
        "WRITER, READ THROUGH THE DOOR: vendor bars into the constituent-volume store, held on one "
        "adjustment basis per symbol (CL-1499: overlap re-read, whole re-fetch on a restatement); "
        "the store's one reader, scripts/build_breadth_series.main, reads each symbol through "
        "aux_feeds.breadth_door (split_records.cut_adjusted), passed by produce_breadth. That read is "
        "positional, so this census cannot see it: tests/test_cl1480_breadth_break_reading.py pins it",
    ("adaptive_apex/data_vendors/aux_feeds.py", "produce_etf_and_leaders", "ohlcv_call"):
        "NOT A PRICE READ: unpacks the rows and keeps only the volume (index 6)",
    ("adaptive_apex/data_vendors/aux_feeds.py", "produce_own_volume", "ohlcv_call"):
        "WRITER: refreshes a stale {sym}_ohlcv.csv companion (refresh=True); the rows returned are discarded",
    ("adaptive_apex/data_vendors/breadth_pit_feed.py", "_ask", "attr"):
        "WRITER, READ THROUGH THE DOOR: one constituent's vendor adjusted closes into its held "
        "point-in-time file (whole history, one basis: refresh_name's overlap re-read); the files' "
        "reader, research/pit_companion.CacheProvider.all_series, reads each through "
        "split_records.cut_adjusted (F47 / CL-1480)",
    ("adaptive_apex/data_vendors/breadth_pit_feed.py", "_ask_code", "attr"):
        "WRITER, READ THROUGH THE DOOR: as _ask, for a delisted code",
    ("adaptive_apex/runtime/regime_estimator.py", "_closes", "key"):
        "EVENT FIELD, NOT A CACHE READ: the last fallback key of a bar event the loop built; the "
        "price in it is whatever the loop's bar source served, read nowhere else here",
    ("adaptive_apex/testing/withholding.py", "parse", "key"):
        "RATIO, NOT A PRICE: f = adjusted_close / close per day, for a dividend's gross yield; a "
        "split in both columns cancels in f, and a split left in the adjusted column alone is a "
        "step of DIVIDEND_CEILING or more, which is never counted (floor < y < DIVIDEND_CEILING)",
    ("scripts/loop_background.py", "_session_plan", "ohlcv_call"):
        "NOT A PRICE READ OF THE ADJUSTED CLOSE: reads the file's open and RAW close and carries "
        "the open onto the judged series by that day's close ratio, so a split or dividend on "
        "either side cancels within the day",
}


def _calls_door(fn: ast.AST) -> bool:
    for n in ast.walk(fn):
        if isinstance(n, ast.Call):
            f = n.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
            if name in DOOR_CALLS:
                return True
            if (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)
                    and (f.value.id, f.attr) in DOOR_MODULE_CALLS):
                return True
    return False


def read_sites(src: str, rel: str) -> List[dict]:
    """Every read of the adjusted close in one file, with its enclosing function."""
    tree = ast.parse(src)
    out: List[dict] = []
    seen: Set[Tuple[int, str]] = set()

    def visit(node, fn_name, fn_node):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                visit(child, child.name, child)
                continue
            kind = None
            if (isinstance(child, ast.Attribute) and child.attr == FIELD
                    and isinstance(child.ctx, ast.Load)):
                kind = "attr"
            elif (isinstance(child, ast.Subscript) and isinstance(child.slice, ast.Constant)
                  and child.slice.value == FIELD and isinstance(child.ctx, ast.Load)):
                kind = "key"
            elif isinstance(child, ast.Call):
                f = child.func
                name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
                if name == "get_daily_ohlcv":
                    kind = "ohlcv_call"
                elif (name == "get" and child.args and isinstance(child.args[0], ast.Constant)
                      and child.args[0].value == FIELD):
                    kind = "key"
            if kind is not None and (child.lineno, kind) not in seen:
                seen.add((child.lineno, kind))
                out.append({"file": rel, "line": child.lineno, "fn": fn_name, "kind": kind,
                            "door": fn_node is not None and _calls_door(fn_node)})
            visit(child, fn_name, fn_node)

    visit(tree, "<module>", None)
    return out


def census(repo=REPO, loops: Optional[Dict[str, str]] = None) -> dict:
    """Per standing loop's reach: every adjusted-close read. `findings` are the
    undeclared reads outside the door; `stale` the declarations matching no read."""
    repo = pathlib.Path(repo).resolve()
    loops = loops if loops is not None else _swc.loop_scripts(repo)
    by_file: Dict[str, Set[str]] = {}
    for name, script in sorted(loops.items()):
        files, _ = _swc.loop_reach(script, repo)
        for f in files:
            by_file.setdefault(f, set()).add(name)
    sites, matched = [], set()
    for rel in sorted(by_file):
        if not rel.endswith(".py") or rel in DOOR_FILES:
            continue
        try:
            src = pathlib.Path(repo, rel).read_text(encoding="utf-8", errors="replace")
            got = read_sites(src, rel)
        except (OSError, SyntaxError):
            continue
        for s in got:
            key = (s["file"], s["fn"], s["kind"])
            if s["door"]:
                s["verdict"] = DOOR
            elif key in DECLARED_SITES:
                matched.add(key)
                s["verdict"], s["declared"] = DECLARED, DECLARED_SITES[key]
            else:
                s["verdict"] = FINDING
            s["loops"] = sorted(by_file[rel])
            sites.append(s)
    return {"sites": sites,
            "findings": [s for s in sites if s["verdict"] == FINDING],
            "stale": sorted(k for k in DECLARED_SITES if k not in matched),
            "not_reached": sorted({(s["file"], s["fn"]) for s in sites
                                   if s["verdict"] == DECLARED
                                   and s["declared"].startswith("NOT REACHED")})}
