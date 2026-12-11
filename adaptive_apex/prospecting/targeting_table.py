"""The targeting table — the provenance-carrying instrument list the fabric
hands to the creation loop's data gate.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The placement ruling makes this
table the data gate's sole instrument source after cutover — and no type in
the repo can carry an instrument WITH the screening verdict, the ranking
basis, and the fabric provenance that hand-over needs. What the system does
in its absence: the data gate chooses its own instruments from a hand-built
selection, which is exactly what the fabric exists to replace.

TWO RULINGS ARE ENFORCED IN THE CONSTRUCTORS, NOT IN A CHECK DOWNSTREAM
========================================================================
* **Q5 fail-closed (addendum 163):** a row whose screening status is not
  APPROVED cannot exist. `pending_screen` instruments may receive sentinel
  statistics, but the TABLE is the hand-over surface, and an unscreened or
  failed instrument on it would be a compliance breach constructed in code.
  There is no override parameter, deliberately.
* **Q3 shadow-first (addendum 163):** a table's mode is `shadow` until a
  cutover reference names the PRE-REGISTERED comparison record that ruled the
  cutover. `sole_source` without that reference is refused — the contract
  cannot be claimed before the comparison it was ruled on exists.

R1 rides on every row: `rank_basis` (why this instrument, on what evidence)
and `screen_ref` (which cached verdict admitted it) are required non-blank.
A row that cannot say why it is on the table is not a targeting decision, it
is an instrument nobody can audit.

The store follows `screening_store`'s posture: versioned, count-checked,
loading re-validates every row through the constructors, and a file the
constructors refuse is refused whole — never best-effort parsed.

DETERMINISM: no clock. `generated_on` and `recorded_on` are supplied.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Tuple

STORE_VERSION = 1

#: The one admissible screening status on the hand-over surface.
APPROVED = "approved"

#: Q3's two contract modes. `shadow`: the table runs beside the incumbent
#: hand-built selection and binds nothing. `sole_source`: the ruled contract.
MODES = ("shadow", "sole_source")


class TargetingTableMisuse(Exception):
    """The table was asked to carry something the rulings forbid."""


@dataclass(frozen=True)
class TargetingRow:
    instrument: str
    venue: str
    patch_id: str
    asset_class: str
    #: R1 — why this instrument is on the table, on what evidence.
    rank_basis: str
    #: Which cached screening verdict admitted it (bucket entry or record id).
    screen_ref: str
    screen_status: str = APPROVED
    index_value: Optional[float] = None
    pinned: bool = False
    pin_reason: Optional[str] = None
    recorded_on: str = ""
    #: P-R33 hand-over (added 2026-09-02, addendum 179): the instrument's
    #: edge-family bucket and its k/(k+2) membership weight from the
    #: current versioned cut. BOTH GRAINS RIDE THE SAME TABLE — the
    #: creation loop may pool rows sharing a bucket_id (remedy route 1 /
    #: R-CL-26 multi-instrument) or take any row as a singular
    #: instrument; the fabric expresses no preference. None = the
    #: instrument was uncomparable in the cut (waits alone, never
    #: assumed similar) or no cut exists yet.
    bucket_id: Optional[str] = None
    bucket_weight: Optional[float] = None
    #: P-R38 condition stamps (2026-09-03): priors and routing hints for
    #: the spawner (R-CL-30). NEVER gates — the emission computes them
    #: AFTER ranking, the constructors take no decision from them, and
    #: the judge has no access. A stamp used as a filter anywhere is a
    #: defect (spec wording, test-pinned by the strip-stamps mutation).
    stamps: Optional[Mapping[str, object]] = None
    #: F323 / CL-1417 — contract Q1's ruled fields 5 to 7 (C-O2, ruled by
    #: Hussain 2026-12-10, "yes to q1", research/R-FABRIC-CONTRACT-2026-12-10.md
    #: section 4.1). (5) WHICH CODE WROTE IT: `live_root.code_identity`'s
    #: kind, release id and commit. (6) WHICH DATA IT STOOD ON: the series
    #: as the sentinel consumed it (`fingerprint_rows(...).compact()`) and
    #: the source file with its csv-text digest where the provider names one
    #: (else `file` None and a `why`). (7) A POINTER TO ITS DECISION RECORD
    #: in `fabric_ledger.jsonl`: the ledger, the row's own sentinel LOOK, its
    #: patch's INDEX_VALUE and FOCUS_DECISION and its manual-lane PIN where
    #: this tick wrote them, and `decision`, the one that placed it.
    #: Optional so a table written before them still loads (it reads None:
    #: absent, never fabricated); `emission.run_tick`, the one writer, fills
    #: all three, and a present field is shape-checked below (R1).
    code_ref: Optional[Mapping[str, object]] = None
    data_ref: Optional[Mapping[str, object]] = None
    ledger_record: Optional[Mapping[str, object]] = None

    def __post_init__(self):
        if self.screen_status != APPROVED:
            raise TargetingTableMisuse(
                f"{self.instrument}@{self.venue}: screen_status "
                f"{self.screen_status!r} on the hand-over surface. Only "
                f"{APPROVED!r} rows may exist — Q5's fail-closed ruling, and "
                "there is no override parameter, deliberately."
            )
        for name in ("instrument", "venue", "patch_id", "asset_class",
                     "rank_basis", "screen_ref", "recorded_on"):
            if not (getattr(self, name) or "").strip():
                raise TargetingTableMisuse(
                    f"{self.instrument or '<blank>'}: {name} is required "
                    "non-blank — a row that cannot state it is not auditable (R1)"
                )
        if self.pinned and not (self.pin_reason or "").strip():
            raise TargetingTableMisuse(
                f"{self.instrument}@{self.venue}: pinned without a reason — "
                "P-R29 requires the one-line reason on the table itself"
            )
        _check_provenance(self)


#: The kinds `live_root.code_identity` returns.
CODE_KINDS = ("release", "tree")
#: The ledger pointers a row may carry besides `ledger` and `decision`.
LEDGER_POINTERS = ("look", "index", "focus", "lane")


def _blank(v) -> bool:
    return not (str(v).strip() if v is not None else "")


def _check_provenance(r: "TargetingRow") -> None:
    """F323 / CL-1417: a provenance field that is present says something
    checkable — R1's "never blank" applied to fields 5 to 7."""
    who = f"{r.instrument}@{r.venue}"
    c = r.code_ref
    if c is not None:
        if not isinstance(c, Mapping) or c.get("kind") not in CODE_KINDS:
            raise TargetingTableMisuse(
                f"{who}: code_ref must be a mapping whose kind is one of "
                f"{CODE_KINDS} (live_root.code_identity), got {c!r}")
        if _blank(c.get("release_id")) and _blank(c.get("commit")) \
                and _blank(c.get("why")):
            raise TargetingTableMisuse(
                f"{who}: code_ref names neither a release nor a commit and "
                "says not why — it names no code (R1)")
    d = r.data_ref
    if d is not None:
        consumed = d.get("consumed") if isinstance(d, Mapping) else None
        source = d.get("source") if isinstance(d, Mapping) else None
        if not isinstance(consumed, Mapping) or _blank(consumed.get("digest")):
            raise TargetingTableMisuse(
                f"{who}: data_ref.consumed carries no digest — the identity "
                "of the series the row stood on (fingerprint.fingerprint_rows)")
        if not isinstance(source, Mapping) or (
                _blank(source.get("file")) and _blank(source.get("why"))):
            raise TargetingTableMisuse(
                f"{who}: data_ref.source names no file and says not why — an "
                "absent source reads 'not named', never an empty identity")
        if not _blank(source.get("file")) and _blank(source.get("digest")) \
                and _blank(source.get("why")):
            raise TargetingTableMisuse(
                f"{who}: data_ref.source names a file with no digest and no "
                "reason — a file name is not an identity (F29)")
    lr = r.ledger_record
    if lr is not None:
        if not isinstance(lr, Mapping) or _blank(lr.get("ledger")) \
                or _blank(lr.get("look")):
            raise TargetingTableMisuse(
                f"{who}: ledger_record must name the ledger and the row's own "
                "sentinel LOOK")
        named = {lr.get(k) for k in LEDGER_POINTERS if not _blank(lr.get(k))}
        if lr.get("decision") not in named:
            raise TargetingTableMisuse(
                f"{who}: ledger_record.decision {lr.get('decision')!r} is not "
                f"one of the row's own pointers {sorted(named)} — it points "
                "nowhere")


@dataclass(frozen=True)
class TargetingTable:
    generated_on: str
    #: Provenance: which fabric ledger produced this table.
    ledger_ref: str
    rows: Tuple[TargetingRow, ...] = ()
    mode: str = "shadow"
    #: Required when mode == "sole_source": names the pre-registered
    #: comparison record the cutover was ruled on (Q3).
    cutover_ref: Optional[str] = None
    spec_version: str = "amos_edge_prospecting_v4"
    #: P-R29 / C-G12 (F327 / CL-1409, 2026-12-11): every PIN and PARK in
    #: force, each `{patch_id, event, reason, recorded_on, entry_id,
    #: instruments_held_out}`, SHOWN on the table ("shown on the targeting
    #: table", amos_edge_prospecting_v4.yaml manual_lane). A parked patch's
    #: instruments leave `rows` (creation reads rows) and the park stays
    #: visible here with its reason, never a silent absence.
    manual_lane: Tuple[Mapping, ...] = ()

    def __post_init__(self):
        for m in self.manual_lane:
            if m.get("event") not in ("PIN", "PARK") or                     not str(m.get("reason") or "").strip():
                raise TargetingTableMisuse(
                    f"manual lane entry {m.get('patch_id')!r}: a PIN or PARK "
                    "is shown with its one-line reason (P-R29), never bare")
        if self.mode not in MODES:
            raise TargetingTableMisuse(f"mode {self.mode!r} is not one of {MODES}")
        if self.mode == "sole_source" and not (self.cutover_ref or "").strip():
            raise TargetingTableMisuse(
                "sole_source without a cutover_ref: the contract cannot be "
                "claimed before the pre-registered comparison that ruled the "
                "cutover exists (Q3, addendum 163)"
            )
        if not (self.generated_on or "").strip() or not (self.ledger_ref or "").strip():
            raise TargetingTableMisuse(
                "generated_on and ledger_ref are required — a table without "
                "provenance is an instrument list, not a targeting decision"
            )
        seen = set()
        for r in self.rows:
            key = (r.instrument, r.venue)
            if key in seen:
                raise TargetingTableMisuse(
                    f"{r.instrument}@{r.venue}: appears twice — membership "
                    "attribution (P-R16) splits by patch weight, never by "
                    "duplicating the row"
                )
            seen.add(key)


def _row_to_json(r: TargetingRow) -> dict:
    return {
        "instrument": r.instrument, "venue": r.venue, "patch_id": r.patch_id,
        "asset_class": r.asset_class, "rank_basis": r.rank_basis,
        "screen_ref": r.screen_ref, "screen_status": r.screen_status,
        "index_value": r.index_value, "pinned": r.pinned,
        "pin_reason": r.pin_reason, "recorded_on": r.recorded_on,
        "bucket_id": r.bucket_id, "bucket_weight": r.bucket_weight,
        "stamps": dict(r.stamps) if r.stamps is not None else None,
        # F323 / CL-1417: fields 5 to 7, None on a row built without them.
        "code_ref": _plain(r.code_ref),
        "data_ref": _plain(r.data_ref),
        "ledger_record": _plain(r.ledger_record),
    }


def _plain(v):
    """A nested mapping as plain dicts for JSON (None stays None)."""
    if isinstance(v, Mapping):
        return {k: _plain(x) for k, x in v.items()}
    return v


def save(table: TargetingTable, path) -> int:
    payload = {
        "store_version": STORE_VERSION,
        "spec_version": table.spec_version,
        "generated_on": table.generated_on,
        "ledger_ref": table.ledger_ref,
        "mode": table.mode,
        "cutover_ref": table.cutover_ref,
        "row_count": len(table.rows),
        "rows": [_row_to_json(r) for r in table.rows],
        "manual_lane": [_plain(m) for m in table.manual_lane],
    }
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(p, json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return len(table.rows)


def load(path) -> TargetingTable:
    p = Path(path)
    if not p.exists():
        raise TargetingTableMisuse(
            f"{p}: no targeting table at this path. A missing table is not an "
            "empty table — the data gate must not read the two the same."
        )
    try:
        payload = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise TargetingTableMisuse(f"{p}: not valid JSON — {exc}") from exc
    if payload.get("store_version") != STORE_VERSION:
        raise TargetingTableMisuse(
            f"{p}: store_version {payload.get('store_version')!r}, this reader "
            f"handles {STORE_VERSION}. Refused, never best-effort parsed."
        )
    rows_json = payload.get("rows")
    if not isinstance(rows_json, list):
        raise TargetingTableMisuse(f"{p}: 'rows' is not a list")
    if payload.get("row_count") != len(rows_json):
        raise TargetingTableMisuse(
            f"{p}: header states {payload.get('row_count')} rows, file holds "
            f"{len(rows_json)} — a census that disagrees with what it counts "
            "is evidence of neither."
        )
    try:
        rows = tuple(TargetingRow(**d) for d in rows_json)
        return TargetingTable(
            generated_on=payload["generated_on"],
            ledger_ref=payload["ledger_ref"],
            rows=rows,
            mode=payload.get("mode", "shadow"),
            cutover_ref=payload.get("cutover_ref"),
            spec_version=payload.get("spec_version", "amos_edge_prospecting_v4"),
            manual_lane=tuple(payload.get("manual_lane") or ()),
        )
    except (KeyError, TypeError) as exc:
        raise TargetingTableMisuse(
            f"{p}: row or header refused on load — {type(exc).__name__}: {exc}"
        ) from exc
