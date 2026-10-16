"""The IDENTITY of a series — what bytes a verdict stood on, and where a later
vintage differs from them (F29 `RESTATED-CACHES`, fault CL-120).

**THE GAP, NAMED BEFORE THE BUILD (R3).** CL-120: *"A judged trial carries no
fingerprint of the bytes it was scored on, while the `.US` caches it read are
back-adjusted and restated on every refresh."* The creation loop refreshes a
cache whose last bar is older than today (`scripts/loop_background.py`
`prepare_instrument`, under `--continuous`), and `market_data._publish`
rewrites the CSV and its sidecar in place, so the bytes a judged row was
scored on are gone the next trading day. The row carried a DATE
(`record.data_as_of`, the newest bar) and the sidecar carried a DATE
(`fetched_on`) — and a date is not an identity: MO.US's 1990-01-02 adjusted
close read 1.9844 in the fetch of 2026-09-02 and 0.0277 in the fetch of
2026-10-15, a factor of 72, under the same date semantics. Measured
2026-10-16 (`scripts/f23_race_triangle.py` `measure_restatement`): 40 of 74
`.US` pairs fetched on two days differ on their shared history, 22 by a
back-adjustment. The vendor says this is by design — *"Adjusted closes are
recomputed, not stored. Every new dividend re-scales the whole history behind
it"* (EODHD, historical-data API documentation, read 2026-10-16).

**What the estate does in the gap's absence:** nothing can say whether the
series the loop reads today is the series a verdict stood on, nor where it
differs; the holdout discipline compares a cell's reads across vintages
without being able to say so; 0 of 5,485 judged rows and 0 of 169,417 trial
rows carry an identity of their input.

WHAT THIS MODULE IS, AND WHAT IT REFUSES TO BE
==============================================
Three things, each a pure function of its input and nothing else:

* **`fingerprint_text`** — the identity of a cache FILE as published: a SHA-256
  over its CSV body with line endings normalised, 16 hex, plus one digest per
  CALENDAR YEAR of lines (the line's first four characters). Written into
  every sidecar by `market_data._publish` under the same pair lock as the
  file. The header line is excluded so that a column added to a format does
  not read as a restatement of every bar; a changed VALUE does.
* **`fingerprint_rows`** — the identity of a series AS CONSUMED: `(date,
  value)` rows after whatever a reader applied (the trusted-prefix cut, the
  on-read split adjustment), hashed over `date,repr(float)` so that two
  floats that parse equal hash equal whatever text they came from. Written
  into every judged row by `judge_survivor`, and into the held-out batch's
  registration basis BEFORE the holdout statistic exists.
* **`locate`** — given an OLD fingerprint (digests only, no bars) and the NEW
  rows, WHERE the series differs and what shape the difference has. The old
  bars need not exist any more: the per-year digests are enough to say which
  years changed, and the new rows are truncated at the old last bar before the
  last shared year is compared, so an EXTENSION is never mistaken for a
  change to the year it extends.

**IT RECORDS. IT DOES NOT REFUSE.** `hypothesis_registry.py`'s principle,
applied by `cache_provenance.py` before this: *"A gate refuses; a record
records."* A differing digest is a RESTATEMENT — the vendor's documented
behaviour — and never by itself a defect claim; whether a restated trial is
re-judged is the fault row's own *"its own question"*, Hussain's, and nothing
here decides it.

THE CLASSIFICATION, FIXED BEFORE THE GATE RAN (research note §0)
=================================================================
Over the years both vintages hold (the old's last year compared on the new
bars up to the old's last date):

* **SAME** — no shared year differs, the new ends where the old ended;
* **EXTENDED** — no shared year differs, the new carries bars after the old's
  last bar (the healthy daily refresh);
* **BACK_ADJUSTED** — every shared year up to some year T differs and every
  shared year after T is unchanged: the whole history behind a point was
  re-scaled (a dividend or split applied retroactively, or a methodology
  change when T is the last year), `through` = T;
* **CORRECTED** — the differing years are not such a prefix: isolated bars
  were corrected;
* **RESPANNED** — the new vintage begins on a different first date (history
  prepended or dropped), reported with both firsts, and the shared years
  classified as above.

`extended` is reported beside the kind, since a restatement and an extension
land together on every live refresh.

R1 — BASIS. SHA-256 and 16 hex: the estate's own working pattern
(`scripts/record_kc4_decomposition.py` `data_hash`, 2026-08-26). Calendar-year
blocks: chosen a priori as the coarsest granularity at which the vendor's
documented event — a dividend re-scaling all history before an ex-date —
reads as a prefix, and the finest that keeps a sidecar small (about 37 blocks
for a series from 1990). A block digest is 8 hex: 32 bits, enough to detect
a change in one block, not meant as a global identity (the whole digest is).

DETERMINISM: no clock; no randomness; the same rows give the same bytes on
every platform (line endings normalised, floats via `repr`).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Dict, Iterable, Mapping, Optional, Sequence, Tuple

ALGO = "sha256"
#: Hex characters of the whole-series digest (the KC4 pattern's width).
DIGEST_HEX = 16
#: Hex characters of one year-block digest.
BLOCK_HEX = 8
#: The length of a block key — a calendar year, the first four characters of
#: an ISO date.
_YEAR = 4

KINDS = ("SAME", "EXTENDED", "BACK_ADJUSTED", "CORRECTED", "RESPANNED")


class FingerprintMisuse(Exception):
    """A fingerprint was asked for something that cannot carry one."""


@dataclass(frozen=True)
class Fingerprint:
    """The identity of one series — the whole digest and the per-year blocks."""

    digest: str
    bars: int
    first: Optional[str]
    last: Optional[str]
    #: ``{year: 8-hex digest}`` over the lines of that year, in file order.
    blocks: Dict[str, str] = field(default_factory=dict)
    #: What was hashed: ``csv-text`` (a cache file as published) or
    #: ``consumed-rows`` (a `(date, value)` series as a reader held it).
    basis: str = "csv-text"

    def as_record(self) -> dict:
        return {"algo": ALGO, "digest": self.digest, "bars": self.bars,
                "first": self.first, "last": self.last, "basis": self.basis,
                "blocks": dict(self.blocks)}

    def compact(self) -> dict:
        """The identity WITHOUT the blocks — what a judged row carries. The
        blocks live on the sidecar and the vintage ledger; a row carrying
        them would grow every judged row by the series' year count."""
        return {"algo": ALGO, "digest": self.digest, "bars": self.bars,
                "first": self.first, "last": self.last, "basis": self.basis}

    @classmethod
    def from_record(cls, rec: Mapping) -> "Fingerprint":
        if not rec or not rec.get("digest"):
            raise FingerprintMisuse(
                "a record without a digest is not a fingerprint; an absent "
                "identity must read UNRECORDED, never as an empty one")
        return cls(digest=str(rec["digest"]), bars=int(rec.get("bars") or 0),
                   first=rec.get("first"), last=rec.get("last"),
                   blocks={str(k): str(v) for k, v in
                           (rec.get("blocks") or {}).items()},
                   basis=str(rec.get("basis") or "csv-text"))


@dataclass(frozen=True)
class Change:
    """Where a NEW vintage differs from an OLD fingerprint, and how."""

    kind: str
    #: Shared years whose block differs, in order.
    changed_years: Tuple[str, ...]
    #: For BACK_ADJUSTED: the last year of the changed prefix.
    through: Optional[str]
    #: The new vintage carries bars after the old's last bar.
    extended: bool
    old_first: Optional[str]
    old_last: Optional[str]
    new_first: Optional[str]
    new_last: Optional[str]
    old_bars: int
    new_bars: int
    #: Shared years, for the reader that wants the denominator.
    shared_years: int
    #: True when ONLY the first shared year differs: at year granularity a
    #: correction inside the first year and a back-adjustment through it are
    #: the same evidence, and the kind says BACK_ADJUSTED while this says the
    #: shape could not tell. Stated, never hidden.
    ambiguous: bool = False

    @property
    def history_differs(self) -> bool:
        return self.kind in ("BACK_ADJUSTED", "CORRECTED", "RESPANNED")

    def as_record(self) -> dict:
        return {"kind": self.kind, "changed_years": list(self.changed_years),
                "through": self.through, "extended": self.extended,
                "ambiguous": self.ambiguous,
                "old_first": self.old_first, "old_last": self.old_last,
                "new_first": self.new_first, "new_last": self.new_last,
                "old_bars": self.old_bars, "new_bars": self.new_bars,
                "shared_years": self.shared_years}


# ---- the two hashes --------------------------------------------------------

def _sha(parts: Iterable[bytes]) -> "hashlib._Hash":
    h = hashlib.sha256()
    for p in parts:
        h.update(p)
        h.update(b"\n")
    return h


def _digest_lines(lines: Sequence[str]) -> Tuple[str, Dict[str, str]]:
    whole = _sha(ln.encode("utf-8") for ln in lines).hexdigest()[:DIGEST_HEX]
    blocks: Dict[str, "hashlib._Hash"] = {}
    for ln in lines:
        key = ln[:_YEAR]
        if key not in blocks:
            blocks[key] = hashlib.sha256()
        blocks[key].update(ln.encode("utf-8"))
        blocks[key].update(b"\n")
    return whole, {k: v.hexdigest()[:BLOCK_HEX] for k, v in blocks.items()}


def csv_body_lines(text: str) -> list:
    """The data lines of a cache CSV: line endings normalised, the header
    dropped, trailing blank lines dropped. A line is kept VERBATIM otherwise —
    the digest is of what was published, not of a parse of it."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    body = [ln for ln in lines[1:] if ln.strip()]
    return body


def fingerprint_text(text: str) -> Fingerprint:
    """The identity of a cache file as PUBLISHED (`basis="csv-text"`)."""
    body = csv_body_lines(text)
    whole, blocks = _digest_lines(body)
    first = body[0][:10] if body else None
    last = body[-1][:10] if body else None
    return Fingerprint(digest=whole, bars=len(body), first=first, last=last,
                       blocks=blocks, basis="csv-text")


def canonical_row(row) -> str:
    """``date,repr(value)[,repr(value)...]`` — the one spelling of a row.

    `repr` of a float is its shortest round-trip form, so ``1.0`` and
    ``1.00`` in two files hash equal while ``1.0`` and ``1.0001`` do not. A
    value that is not a number is refused: a row the judge could not have
    scored is not something a verdict can stand on."""
    date = str(row[0])
    vals = []
    for v in row[1:]:
        try:
            vals.append(repr(float(v)))
        except (TypeError, ValueError) as exc:
            raise FingerprintMisuse(
                f"row {row!r} carries a non-numeric value; a fingerprint is "
                f"of what a reader could score ({exc})")
    return ",".join([date] + vals)


def fingerprint_rows(rows: Sequence) -> Fingerprint:
    """The identity of a series as CONSUMED (`basis="consumed-rows"`)."""
    rows = list(rows)
    lines = [canonical_row(r) for r in rows]
    whole, blocks = _digest_lines(lines)
    first = str(rows[0][0])[:10] if rows else None
    last = str(rows[-1][0])[:10] if rows else None
    return Fingerprint(digest=whole, bars=len(rows), first=first, last=last,
                       blocks=blocks, basis="consumed-rows")


# ---- locating a change -----------------------------------------------------

def _blocks_truncated(lines: Sequence[str], through: Optional[str]) -> Dict[str, str]:
    """Per-year blocks over the lines whose date is at or before `through`."""
    kept = [ln for ln in lines if through is None or ln[:10] <= through]
    return _digest_lines(kept)[1]


def locate(old: Fingerprint, new_lines: Sequence[str]) -> Change:
    """Where the NEW vintage (its canonical lines, same basis as `old`)
    differs from the OLD fingerprint, by the classification in the module
    docstring. The old bars need not exist."""
    new_fp_whole, new_blocks_full = _digest_lines(new_lines)
    new_first = new_lines[0][:10] if new_lines else None
    new_last = new_lines[-1][:10] if new_lines else None
    # Compare the last shared year on the new bars UP TO the old's last bar,
    # so an extension inside that year is not read as a change to it.
    new_blocks = _blocks_truncated(new_lines, old.last)
    shared = [y for y in old.blocks if y in new_blocks]
    changed = tuple(y for y in shared if old.blocks[y] != new_blocks[y])
    extended = bool(new_last and old.last and new_last > old.last)
    respanned = bool(old.first and new_first and old.first != new_first)
    ambiguous = False
    if changed:
        prefix = tuple(shared[: len(changed)])
        if changed == prefix:
            kind, through = "BACK_ADJUSTED", changed[-1]
            ambiguous = len(changed) == 1
        else:
            kind, through = "CORRECTED", None
    else:
        kind, through = ("EXTENDED" if extended else "SAME"), None
    if respanned:
        kind = "RESPANNED"
    return Change(kind=kind, changed_years=changed, through=through,
                  extended=extended, old_first=old.first, old_last=old.last,
                  new_first=new_first, new_last=new_last, old_bars=old.bars,
                  new_bars=len(new_lines), shared_years=len(shared),
                  ambiguous=ambiguous)


def locate_text(old: Fingerprint, new_text: str) -> Change:
    """`locate` for a cache file's text (basis ``csv-text``)."""
    return locate(old, csv_body_lines(new_text))


def locate_rows(old: Fingerprint, new_rows: Sequence) -> Change:
    """`locate` for a consumed series (basis ``consumed-rows``)."""
    return locate(old, [canonical_row(r) for r in new_rows])


# ---- the verdict a reader gives a judged row --------------------------------

VERDICTS = ("SAME", "EXTENDED", "RESTATED", "DIFFERS", "UNRECORDED",
            "ABSENT", "UNREADABLE")


def verdict_for_row(row: Mapping, current_text: Optional[str],
                    old_vintage: Optional[Mapping] = None) -> dict:
    """What a judged row's SOURCE identity says against the cache as it is
    now. `current_text` is the cache file's text today (None: the file is
    absent); `old_vintage` is the vintage ledger's row for the digest the
    judged row names (`market_data.vintage_record`) — its year blocks and
    span — without which a differing digest can be seen but not located.
    RECORDS; refuses nothing.

    * UNRECORDED — the row predates the fingerprint (no `data` block, or no
      source digest in it);
    * ABSENT — no cache file to compare against;
    * SAME / EXTENDED — the history the judge read is unchanged;
    * RESTATED — a year the judge read differs; `change` says where and how.
    """
    data = row.get("data") or {}
    src = (data.get("source") or {})
    if not src.get("digest"):
        return {"verdict": "UNRECORDED", "change": None,
                "why": "the row carries no source digest (written before "
                       "F29, or the source could not be read at judge time)"}
    if current_text is None:
        return {"verdict": "ABSENT", "change": None,
                "why": "no cache file to compare against"}
    try:
        vin = dict(old_vintage or {})
        if vin and vin.get("digest") not in (None, src["digest"]):
            vin = {}                    # a ledger row for another vintage is no help
        old = Fingerprint(digest=str(src["digest"]),
                          bars=int(src.get("bars") or vin.get("bars") or 0),
                          first=src.get("first") or vin.get("first"),
                          last=src.get("last") or vin.get("last"),
                          blocks={str(k): str(v) for k, v in
                                  (src.get("blocks") or vin.get("blocks") or {}).items()},
                          basis="csv-text")
        now = fingerprint_text(current_text)
        if now.digest == old.digest:
            return {"verdict": "SAME", "change": None, "why": "identical bytes"}
        if not old.blocks:
            return {"verdict": "DIFFERS", "change": None,
                    "why": "the digests differ and no year blocks were found "
                           "to locate the change — an extension and a "
                           "restatement read alike here (the vintage ledger "
                           "beside the cache carries the blocks)"}
        change = locate_text(old, current_text)
    except Exception as exc:                            # noqa: BLE001
        return {"verdict": "UNREADABLE", "change": None,
                "why": f"{type(exc).__name__}: {str(exc)[:200]}"}
    if change.history_differs:
        return {"verdict": "RESTATED", "change": change.as_record(),
                "why": f"{change.kind}: years {list(change.changed_years)}"
                       + (f" through {change.through}" if change.through else "")}
    return {"verdict": change.kind, "change": change.as_record(),
            "why": "the history the judge read is unchanged"
                   + (" and the series has new bars" if change.extended else "")}


# ---- the blocks a writer records --------------------------------------------

#: The sidecar keys `market_data._publish` writes (F29). Named here so the
#: writer and every reader spell them once.
SIDECAR_DIGEST = "content_digest"
SIDECAR_BLOCKS = "content_blocks"
SIDECAR_ALGO = "content_algo"


def source_from_sidecar(sidecar: Optional[Mapping], *, file: str) -> dict:
    """The SOURCE identity a judged row carries: the cache file's published
    digest and vintage date, read from its sidecar at judge time. A sidecar
    without the digest (written before F29, or unreadable) is recorded as
    such — the row then reads UNRECORDED, never as an empty identity."""
    sc = sidecar or {}
    digest = sc.get(SIDECAR_DIGEST)
    # The year blocks are NOT copied onto the row: they live on the sidecar
    # and on the vintage ledger beside the cache, keyed by this digest, and
    # a row carrying them would grow by the series' year count.
    out = {"file": file, "digest": digest or None,
           "bars": sc.get("bars"), "first": sc.get("first"),
           "last": sc.get("last"), "fetched_on": sc.get("fetched_on"),
           "vendor": sc.get("vendor"), "field": sc.get("field")}
    if not digest:
        out["why"] = ("the cache sidecar carries no content digest: written "
                      "before F29, or not readable at judge time")
    return out


def judged_data_block(series: Sequence, *, source: Optional[Mapping],
                      prior_rows: Optional[Sequence[Mapping]] = None) -> dict:
    """The `data` block of one judged row (F29, CL-120).

    `series` is the series exactly as handed to the judge — after the
    trusted-prefix cut and the on-read split adjustment — so `consumed` is
    the identity of what was SCORED. `source` is `source_from_sidecar`'s
    block for the cache file it came from, or None where the loop could not
    name one. `prior_rows` are this cell's earlier judged rows (the holdout
    discipline's own input, in store order): the block counts how many of
    them stood on ANOTHER consumed vintage and how many carry no identity
    at all — recorded for the discipline's reader, never read by the gate.
    """
    consumed = fingerprint_rows(series).compact()
    other = unrecorded = same = 0
    for r in prior_rows or ():
        prior = ((r.get("data") or {}).get("consumed") or {}).get("digest")
        if not prior:
            unrecorded += 1
        elif prior != consumed["digest"]:
            other += 1
        else:
            same += 1
    src = dict(source) if source else {
        "file": None, "digest": None, "blocks": {},
        "why": "the loop did not name a source file for this series"}
    return {
        "consumed": consumed,
        "source": src,
        "prior_reads": {"same_vintage": same, "other_vintage": other,
                        "unrecorded": unrecorded},
        "basis": ("F29 (CL-120): `consumed` is sha256 over `date,repr(value)` "
                  "of the series as handed to the judge (after the trusted-"
                  "prefix cut and the on-read split adjustment); `source` is "
                  "the cache file's published digest from its sidecar, with "
                  "its year blocks and vintage date. Recorded; gates nothing "
                  "(whether a restated trial is re-judged is Hussain's)."),
    }
