"""The Look->Make universe bridge — the gap addendum 209's correction
names, closed. Built 2026-09-08 (addendum 210).

THE GAP (R3, named): "universe" meant two different files in two loops.
The fabric's graph widens by board admission and governed fetch; the
creation loop hunts config/instrument_universe.yaml, which NOTHING
writes — so a newly admitted, fetched, screened instrument became
prospectable but never became a hunt cell (found live: GRT/IMX/KSM/ONE,
admitted 2026-09-04, absent from the hunt for four days).

THE MECHANISM: the fabric derives ~~config/~~ data/prospecting/instrument_universe_synced.yaml
(R-CL244-5, 2026-10-17: a machine-written file is a live store and lives under data/;
the path owner is `prospecting/universe_files.py`)
from the SCREENED graph each tick — machine-written, regenerated freely,
byte-stable — and the creation loop merges it with the operator's
hand-ruled file at sweep start. THE HAND FILE IS NEVER TOUCHED: it is a
ruled contract with its own comments (addendum 132), and on any symbol
collision the hand entry WINS. Single-writer holds: the fabric is the
one producer of the synced file; the operator is the one producer of
the hand file.

What lands where, from the screening register's own buckets:
* approved crypto (kraken)   -> class 'crypto', tradeable via kraken spot;
* pending_screen crypto whose basis names §8 Group B -> 'research_only'
  (statistics allowed, trading refused — the ruled posture carried);
* approved equities (ibkr)   -> 'equities_singles';
* rejected_permanent         -> NOWHERE, by construction.

What the mechanism does that the triggering check did not require
(R3's test): it also DE-LISTS honestly — an instrument that leaves the
approved bucket vanishes from the synced file on the next tick, so a
revoked screening verdict withdraws the hunt cell without an operator
edit (the hand file, being ruled, still needs its own governance act).
And (F325 / CL-1405, R-CL1405-1, addendum 1701) a LAPSED one does too:
an approval past its `valid_until` is not copied once the tick's date is
given, so it stops being a hunt cell and stops reading PASS at testing.
"""

from __future__ import annotations

import json
import os
from typing import Dict, List, Mapping, Optional, Tuple

SYNCED_BASENAME = "instrument_universe_synced.yaml"


def lapsed_on(verdict: dict, on: Optional[str]) -> bool:
    """F325 / CL-1405 (R-CL1405-1, addendum 1701): an approval whose window
    closed before `on` answers for nothing (`ScreenVerdict.valid_until` is
    the last date, INCLUSIVE, the verdict answers for). No date, or no
    window on the row, is not called lapsed."""
    until = verdict.get("valid_until")
    return bool(on and until and verdict.get("bucket") == "approved"
                and str(until) < on)


def creation_symbol(instrument: str, venue: Optional[str]) -> str:
    """The creation loop's hunt symbol for a fabric (instrument, venue): the
    ONE spelling rule between the two loops (F336 / CL-1431, 2026-12-11).

    The fabric names a kraken instrument by its pair ("BTC-USD") and every
    ibkr instrument by its full vendor spelling ("SONY.US", "EURUSD.FOREX");
    creation hunts the vendor's symbol, which for crypto is the pair plus
    ".CC". `build_synced_universe` writes the synced file through this
    function and `attention_order` matches table rows through it, so the
    bridge and the hand-off cannot disagree about which instrument a row
    names. It is an exact map, never a cut to a base: a base would pair
    "AZN.US" with "AZN.LSE", and seven such namesakes sit in creation's
    universe (measured 2026-12-11, research/R-CL1431-attention-match.md)."""
    return f"{instrument}.CC" if venue == "kraken" else instrument


def row_symbols(instrument: str, venue: Optional[str]) -> List[str]:
    """Every creation symbol a fabric (instrument, venue) can be hunted
    under, for a JOIN keyed on the creation side (F336 / CL-1432,
    2026-12-11). With a venue it is `creation_symbol`'s one spelling; with
    none (a bare mapping, or a test row) it is either spelling the bridge
    can write, the instrument or the instrument plus ".CC". Never a base:
    "ASML.US" and "ASML.AS" are two keys, not one."""
    instrument = str(instrument)
    return ([creation_symbol(instrument, venue)] if venue
            else [instrument, creation_symbol(instrument, "kraken")])


def spawn_symbols(symbol: str) -> List[str]:
    """The keys a creation-side symbol is looked up under in a
    `row_symbols`-keyed map (F336 / CL-1432). The symbol itself, and, for a
    symbol with no "." at all, the same symbol plus ".CC": the pool's early
    crypto spawns are spelled by the bare pair ("BTC-USD", S-CL-001, before
    the bridge wrote ".CC"), which names exactly one kraken instrument. A
    symbol with a suffix is looked up exactly and never cut."""
    symbol = str(symbol)
    return [symbol] if "." in symbol else [symbol, f"{symbol}.CC"]


def lookup(keyed: Mapping, symbol: str):
    """`keyed`'s value for a creation-side `symbol` through `spawn_symbols`,
    or None (F336 / CL-1432)."""
    for k in spawn_symbols(symbol):
        if k in keyed:
            return keyed[k]
    return None


def build_synced_universe(buckets_path: str, *,
                          on: Optional[str] = None) -> Dict[str, List[dict]]:
    """Pure derivation: screening register in, class->entries out.

    With `on` (the tick's date), an approval past its window is NOT copied
    (F325 / CL-1405, refinement R4): the fabric tick re-screens it first
    (`screening_gate.sweep_lapsed`), and this refusal holds the line when
    that did not run (a crashed tick, a hand-run sync). A lapsed PASS then
    never reaches the synced file, so the testing gate finds no universe
    row and reads NO_RECORD, held until screened (addendum 665)."""
    with open(buckets_path, encoding="utf-8") as fh:
        buckets = json.load(fh)
    out: Dict[str, List[dict]] = {"crypto": [], "research_only": [],
                                  "equities_singles": []}
    for v in sorted(buckets.get("verdicts", []),
                    key=lambda v: v.get("instrument", "")):
        if lapsed_on(v, on):
            continue
        inst = v.get("instrument", "")
        bucket = v.get("bucket")
        basis = str(v.get("basis", ""))
        if v.get("venue") == "kraken":
            sym = creation_symbol(inst, "kraken")
            if bucket == "approved":
                out["crypto"].append({
                    "symbol": sym, "source": "eodhd",
                    "screening": basis[:160],
                    "basis": "screen_buckets verdict (synced)",
                    "trade_via": f"{inst} @ kraken",
                    "synced": "fabric universe bridge (addendum 210)"})
            elif bucket == "pending_screen" and "Group B" in basis:
                out["research_only"].append({
                    "symbol": sym, "source": "eodhd",
                    "field": "adjusted_close",
                    "reason": "section8-groupB research-only",
                    "nearest_halal": basis[:120],
                    "synced": "fabric universe bridge (addendum 210)"})
        elif v.get("venue") == "ibkr" and bucket == "approved":
            out["equities_singles"].append({
                "symbol": creation_symbol(inst, "ibkr"), "source": "eodhd",
                "field": "adjusted_close",
                "screening": basis[:160],
                "synced": "fabric universe bridge (addendum 210)"})
    return out


def write_synced(universe: Dict[str, List[dict]], path: str, *,
                 on: str) -> bool:
    """Byte-stable write; returns True when the file CHANGED (so callers
    can log the act only when there is one). The `synced_on` stamp lives
    in a comment, not the payload, so a same-content day is a no-op."""
    import yaml
    payload = yaml.safe_dump(universe, sort_keys=True,
                             default_flow_style=False, allow_unicode=True)
    header = (
        "# MACHINE-WRITTEN by the fabric universe bridge (addendum 210)\n"
        "# — regenerated from data/prospecting/screen_buckets.json each\n"
        "# tick; edit config/instrument_universe.yaml instead (the hand\n"
        "# file WINS on any symbol collision). Rejected instruments are\n"
        "# absent by construction; a revoked approval vanishes here on\n"
        "# the next tick.\n")
    body = header + payload
    old_body: Optional[str] = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
        old_body = "\n".join(l for l in old.splitlines()
                             if not l.startswith("# synced_on:"))
    new_full = body + f"# synced_on: {on}\n"
    if old_body is not None and old_body.strip() == body.strip():
        return False
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(path, new_full, encoding="utf-8")
    return True


def merge_universes(hand: Dict[str, List[dict]],
                    synced: Dict[str, List[dict]],
                    ) -> Dict[str, List[dict]]:
    """Creation's view: hand entries verbatim and FIRST; synced entries
    append only where the symbol is absent from the ENTIRE hand file
    (a hand ruling about a symbol governs whatever class it sits in)."""
    hand_symbols = {s.get("symbol") for entries in hand.values()
                    for s in entries}
    merged: Dict[str, List[dict]] = {k: list(v) for k, v in hand.items()}
    for cls, entries in synced.items():
        for e in entries:
            if e.get("symbol") in hand_symbols:
                continue
            merged.setdefault(cls, []).append(e)
    return merged


def sync_and_report(buckets_path: str, synced_path: str, *, on: str,
                    ) -> Tuple[bool, Dict[str, int]]:
    universe = build_synced_universe(buckets_path, on=on)
    changed = write_synced(universe, synced_path, on=on)
    return changed, {k: len(v) for k, v in universe.items()}


# ---------------------------------------------------------------------------
# The ATTENTION half of Look->Make (2026-09-09, ledger addendum 225).
# ---------------------------------------------------------------------------

def attention_order(cells: List[dict],
                    targeting_rows: List[dict]) -> Tuple[List[dict], int]:
    """Reorder one class's hunt cells by the fabric's CURRENT attention.

    THE GAP (R3, named): addendum 210's bridge carries MEMBERSHIP (who is
    huntable) but nothing carried ATTENTION — the targeting table, the
    fabric's whole output, had no consumer on the Make side. Measured
    2026-09-09: 2 of 86 instruments creation tried in four days appeared
    in the table; 20 of the week's 21 top movers were never tried (health
    replay, addendum 224). "Targeting rows become spawns within one
    batch" (the spec's Look->Make joint) cannot hold if the sweep reaches
    table rows in catalogue order.

    THE MECHANISM: a stable partition — cells whose symbol is in the
    targeting table move to the FRONT of the class queue, ranked by the
    table's own index_value (descending, the fabric's ranking, not a new
    one); everything else keeps its existing order behind them. A
    REORDERING, never a filter: coverage quotas, the all-timeframes walk,
    reask floors and every gate are untouched — nothing is dropped, and
    with no table (or an empty one) the order is exactly what it was.
    What this does that the check does not require: it re-reads per
    sweep pass, so attention follows the fabric tick by tick rather than
    freezing at loop start.

    Returns (ordered_cells, n_front) — n_front so the sweep can log how
    many cells the handoff actually moved (an unlogged handoff would be
    unfalsifiable).

    *(F336 / CL-1431, 2026-12-11.)* A row is matched to its cells through
    `creation_symbol` (instrument, venue), the bridge's own spelling rule,
    exactly. Before, the CELL was cut to its base before the first "." and
    the row was not, so "SONY.US" and "EURUSD.FOREX" rows never matched and
    only crypto was ever fronted: all 461 "attention handoff" lines in the
    live bg_run.log read "across ['crypto']". A row with no venue (a bare
    mapping; a stored table row always carries one) matches either spelling
    the bridge can write for it, the instrument or the instrument plus
    ".CC", and still never a base.
    """
    rank: Dict[str, float] = {}
    for row in targeting_rows or []:
        inst = row.get("instrument")
        if not inst:
            continue
        syms = row_symbols(str(inst), row.get("venue"))
        try:
            value = float(row.get("index_value") or 0.0)
        except (TypeError, ValueError):
            value = 0.0
        for sym in syms:
            rank.setdefault(sym, value)

    def symbol_of(cell: dict) -> str:
        return str(cell.get("symbol", ""))

    if not rank:
        return list(cells), 0
    front = [c for c in cells if symbol_of(c) in rank]
    back = [c for c in cells if symbol_of(c) not in rank]
    front.sort(key=lambda c: -rank[symbol_of(c)])   # stable: ties keep order
    return front + back, len(front)


def load_targeting_rows(path: str) -> List[dict]:
    """Read the fabric's targeting table, tolerating absence (an empty
    list, never a crash — the fabric may not have written one yet)."""
    import json
    import os
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as fh:
            tt = json.load(fh)
    except (OSError, ValueError):
        return []
    rows = tt if isinstance(tt, list) else tt.get("rows", [])
    return rows if isinstance(rows, list) else []


#: The table's mode in which creation is BOUND to it (targeting_table.MODES).
SOLE_SOURCE = "sole_source"


def load_targeting_view(path: str) -> dict:
    """The fabric's targeting table as creation reads it: its rows AND its
    `mode` and `cutover_ref` (F336 / CL-1416, the O-B reader; R-CL1416-1 Q1
    RULED B, addendum 1757, built PROVISIONAL).

    `load_targeting_rows` keeps the rows only, so no consumer could ever see
    a cutover (research/R-CL1416-creation-sole-source.md, step 1, O-B).
    `present` is False when no table is on disk: a missing table is not an
    empty one. A bare list (an early table) reads as shadow."""
    view = {"present": False, "rows": [], "mode": None, "cutover_ref": None}
    if not os.path.exists(path):
        return view
    view["present"] = True
    view["rows"] = load_targeting_rows(path)
    try:
        with open(path, encoding="utf-8") as fh:
            tt = json.load(fh)
    except (OSError, ValueError):
        return view
    if isinstance(tt, dict):
        view["mode"] = tt.get("mode", "shadow")
        view["cutover_ref"] = tt.get("cutover_ref")
    else:
        view["mode"] = "shadow"
    return view


def source_binding(view: Mapping) -> Tuple[bool, str]:
    """(bind, why): whether creation hunts ONLY the table's instruments.

    Q1 = B (addendum 1757): until the pre-registered comparison rules a
    cutover (Q3, addendum 163; data/prospecting/cutover_preregistration.md),
    the table reorders creation's queue and filters nothing. Creation binds
    only to a table whose mode is `sole_source` AND which names its
    `cutover_ref`, the comparison record. Each other state binds nothing,
    and the reason says which. A refusal is a state the constructor would
    refuse, or a sole source that names no instrument: the latter is a
    fabric fault, never a ruling to hunt nothing, so creation keeps its
    whole universe and says so."""
    if not view.get("present"):
        return False, "no targeting table: creation hunts its whole universe"
    mode = view.get("mode")
    ref = str(view.get("cutover_ref") or "").strip()
    if mode == "shadow":
        return False, ("shadow: the table reorders creation's queue and "
                       "filters nothing (R-CL1416-1 Q1 = B)")
    if mode != SOLE_SOURCE:
        return False, (f"REFUSED: mode {mode!r} is not a table mode; creation "
                       "hunts its whole universe")
    if not ref:
        return False, ("REFUSED: sole_source without a cutover_ref (Q3, "
                       "addendum 163); creation hunts its whole universe")
    # Break test #3 (2026-12-18): rows that name no instrument bound creation
    # and kept no cell, the same fault as an empty table. Count named rows.
    named = [r for r in (view.get("rows") or [])
             if isinstance(r, dict) and r.get("instrument")]
    if not named:
        return False, ("REFUSED: sole_source with no named rows names nothing "
                       "to hunt, a fabric fault; creation hunts its whole universe")
    return True, (f"SOLE SOURCE: creation hunts only the table's "
                  f"{len(named)} instrument(s), cutover_ref {ref}")


def bind_to_table(cells: List[dict], targeting_rows: List[dict]
                  ) -> Tuple[List[dict], int]:
    """(kept, n_dropped): the cells whose symbol a table row names, matched
    through `row_symbols`, exactly and never by base (CL-1431). Order is
    kept. Called only once `source_binding` says bind."""
    names = set()
    for row in targeting_rows or []:
        inst = row.get("instrument")
        if inst:
            names.update(row_symbols(str(inst), row.get("venue")))
    kept = [c for c in cells if str(c.get("symbol", "")) in names]
    return kept, len(cells) - len(kept)
