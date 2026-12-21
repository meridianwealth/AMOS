"""The API-only data layer — the vendor is the source, disk is a cache.

**THE RULING THIS IMPLEMENTS (operator, 2026-08-28, addendum 132):** price
data on disk is retired; every series the loop consumes is fetched via
the APIs, through this one module, into a DISPOSABLE cache
(`data/cache/`, gitignored) that can be deleted wholesale at any time and
refetches on demand. No loop code opens a price file directly any more —
the file that exists is an artifact of the fetch, never the source.

One entry point: `get_daily(spec, *, fetched_on, refresh=False)` where
`spec` is an entry from `config/instrument_universe.yaml` (or an
equivalent dict): `symbol`, `source`, and optionally `field`.

Sources:
* ``eodhd`` — equities/ETFs (``TICKER.US`` etc.), crypto composites
  (``BTC-USD.CC``), forex (``EURUSD.FOREX``). Daily and up; the deep
  intraday gap is the vendor's, recorded in addendum 131.
* ``kraken`` — deliberately NOT used for history (public OHLC caps at
  720 candles per interval); it remains the TRADING venue, not the data
  vendor, and asking it for history would silently truncate.

Every cache file carries a provenance sidecar (vendor, symbol, field,
window, fetched_on). `get_daily` returns ``[(iso_date, close), ...]``.

Weekly bars derive locally via `to_weekly` — a resample is not a fetch,
and a bar-size change stays a NEW hypothesis (route 3) when tested.

COMPLETENESS IS DECLARED AT THE WRITE (L04, CL-62 / CL-83, 2026-10-05)
=======================================================================
R-TB-4 ratified on 2026-08-14 that *"Completeness is declared, not
inferred"*, and until this date no sidecar this module wrote carried the
declaration — 0 of 3,087 on disk, so R-TB-4 and R-TB-3 were not merely
unenforced on the cache but INAPPLICABLE to it. Every write site now asks
`bar_completeness.completeness` how many bars had closed at the moment of
the fetch and emits the full `series/provenance.py` schema, so
`load_provenance`, `trusted_prefix` and `load_trusted_bars` work on a cache
file. **The returned series is UNCHANGED** — nothing is dropped here; the
declaration travels beside the data and the consumer's own rule decides.
"""

from __future__ import annotations

import csv
import io
import json
import pathlib
from datetime import date, datetime, timezone
from typing import Optional

from adaptive_apex.data_vendors import bar_completeness as _bc
from adaptive_apex.governance.locked_append import pair_lock
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

REPO = pathlib.Path(__file__).resolve().parents[2]
CACHE = REPO / "data" / "cache"

#: Where the series the loop reads begins. ~~Earlier than anything the estate
#: trades has existed.~~ *(Struck 2026-10-13, F70 / CL-212: false — the vendor
#: serves CTAS from 1983, FUJIY from 1980, SKFRY from 1985, AAPL from 1980.)*
#: It stays 1990 deliberately: the judge's holdout is a fraction of the
#: dated series, so an earlier start would move every holdout boundary into
#: bars that selected cells. History before it is the PRE-SAMPLE block, kept
#: apart in `series/presample.py`.
DEFAULT_START = date(1990, 1, 1)


def _observed_now() -> str:
    """The moment of THIS fetch, in UTC. OpenTelemetry's `ObservedTimestamp`.

    This is the collector's clock and is labelled as such; it is read at the
    I/O boundary where the vendor is actually called, never inside a
    decision path — the determinism rule bars the second, not the first, and
    a fetch that could not say when it happened could establish no bar's
    completeness at all. Every entry point takes `observed_at` so a test or
    a replay threads its own moment instead.
    """
    return datetime.now(timezone.utc).isoformat()


def _completeness_sidecar(series, *, symbol: str, interval: str,
                          observed_at: Optional[str], source: str,
                          vendor_close_times=None,
                          timestamp_convention: str = "open",
                          data_venue: Optional[str] = None) -> dict:
    """The provenance fields for one freshly fetched series.

    `data_venue` (F281 / CL-1154, PROVISIONAL R-CL1154-1): the venue the bars
    were FETCHED from, passed EXPLICITLY by the one call site that knows it
    (the Binance intraday fetch in `get_bars`), never parsed out of `source`.
    `venue` stays `bar_completeness.venue_for(symbol)`, the pricing and
    calendar venue. Omitted, no `data_venue` is written.

    Returns `{}` and never raises: a sidecar that cannot be enriched is a
    sidecar in its old shape, which `bar_completeness.read_sidecar` reports
    as UNDECLARED. A fetch must not fail because the declaration could not
    be computed — that would turn a reporting gap into an outage.
    """
    try:
        moment = observed_at or _observed_now()
        result = _bc.completeness(
            series, observed_at=moment, symbol=symbol, interval=interval,
            timestamp_convention=timestamp_convention,
            vendor_close_times=vendor_close_times)
        fields = _bc.sidecar_fields(
            result, symbol=symbol,
            venue=_bc.venue_for(symbol) or "unregistered",
            source=source, series_id=f"{symbol}@{interval}")
        if data_venue:
            fields["data_venue"] = data_venue
        return fields
    except Exception as exc:                       # noqa: BLE001
        return {"completeness_basis": "UNDECLARED",
                "completeness_reason": f"not computed: {exc!r}"}


class MarketDataMisuse(Exception):
    pass


def _api_key() -> str:
    import os
    key = os.environ.get("EODHD_API_KEY")
    if key:
        return key
    # CL-244 (addendum 717/783): the file is the LIVE tree's `.env`, which a
    # frozen release beside the repo does not carry; `secret_env` resolves it
    # through the release's stamp and reads `REPO / ".env"` in the tree as before.
    try:
        from adaptive_apex import secret_env as _SE
        key = _SE.get("EODHD_API_KEY", path=_SE.env_file_path(REPO))
    except Exception:
        key = None
    if key:
        return key
    raise MarketDataMisuse("EODHD_API_KEY not found")


def _read_cached(path, parse):
    """Read a cache CSV UNDER THE PAIR LOCK, and parse it with `parse`.

    L06 `CR-CACHE-PAIR-WRITE` (2026-10-05, fault CL-61). Three daemons share
    `data/cache/` and this module rewrote a CSV and its sidecar with two
    in-place `write_text` calls, so a reader could land on a half-written file.
    MEASURED on this machine (`scripts/mc_cache_pair_write.py`): without the
    lock, 283 of 3,617 reads were clean — 2,042 short, 1,272 unparseable, and
    1,953 with a sidecar disagreeing with the CSV beside it.

    THE READER MUST LOCK TOO. Locking only the writer leaves 1,684 short reads
    (the gate's arm F), which is what a careless reading of CL-61 produces.

    NOT tmp + `os.replace`, which is what CL-61 prescribes: on this platform it
    fails 99%+ of writes with `PermissionError [WinError 5]`, because a Windows
    reader's open handle denies the delete a replace needs. See
    `research/R-CL61-cache-pair-write.md` §4 and §5.

    *(Dated note 2026-10-22, CL-351.)* The door also FINISHES a publish a
    kill or a busy outside reader left pending, and serves the newest
    COMMITTED pair: a pending file still refused is read in place of the
    live one. And it checks the pair is one pair: where the CSV is newer
    than its sidecar — which a whole publish never leaves (the CSV is staged
    first; measured 0 of 4,991 live pairs on 2026-10-22) — the digest of the
    very text parsed is compared with the sidecar's `content_digest`, and a
    disagreement raises `CachePairMismatch`, which every caller here reads as
    a MISS and refetches (the disposable-cache ruling, addendum 132). The
    journal is therefore never the only guard (SQLite's lesson: a lost
    journal must be detected, not trusted).
    """
    side = path.with_suffix(".provenance.json")
    with pair_lock(path):
        rec = _recover_pair(path)
        csv_p = _served(path)
        side_p = _served(side)
        from adaptive_apex.runtime.durable_replace import open_shared
        with open_shared(str(csv_p), encoding="utf-8") as fh:
            text = fh.read()
        _check_pair(path, csv_p, side_p, text, recovered=bool(rec))
        # CL-359: the sidecar read UNDER THE SAME LOCK as the text parsed, so
        # a joint consumer (the trusted-prefix rule, the source identity)
        # pairs this series with ITS record, never with one a later publish
        # wrote. `served_sidecar` hands it out.
        side_text = _read_text_or_none(side_p)
        rows = list(csv.DictReader(io.StringIO(text)))
    _TOUCHED[str(path)] = "read"          # F29: the file this process served from
    _SERVED_SIDECAR[str(path)] = side_text
    return parse(rows)


def _read_text_or_none(p: pathlib.Path) -> Optional[str]:
    """The text of `p` through a shared open, or None where it is absent or
    unreadable. Never raises: a missing sidecar is 'none recorded'."""
    try:
        from adaptive_apex.runtime.durable_replace import open_shared
        with open_shared(str(p), encoding="utf-8") as fh:
            return fh.read()
    except (OSError, ValueError):
        return None


#: CL-359 (F103): the sidecar TEXT served with each cache CSV this process
#: last read through the door or published, by path — read under the same
#: pair lock as the CSV (or the exact text written). None where the pair had
#: no sidecar. A path absent from the map was never served here.
_SERVED_SIDECAR: dict = {}

_NOT_SERVED = object()


def served_sidecar(path):
    """(served, text): whether this process's data layer last served `path`,
    and the sidecar text served WITH it (None where it had none).

    THE JOINT CONSUMER'S READ (CL-359). A reader that holds a series from
    `get_bars` / `get_daily` and needs the record describing THAT series
    takes it here. Re-opening the sidecar later reads whatever the newest
    publish left, which pairs one vintage's record with another's series:
    measured 52 mixed pairs in 12,683 joined reads under a publisher
    (`research/R-CL351-cache-pair-journal.md` §3, E2). `served` False means
    the series did not come from this layer in this process; the caller
    must then read the pair itself (`read_pair`) or say it read separately.
    """
    got = _SERVED_SIDECAR.get(str(pathlib.Path(path)), _NOT_SERVED)
    if got is _NOT_SERVED:
        return False, None
    return True, got


class PairRead:
    """One cache CSV and the sidecar describing it, read under ONE pair-lock
    acquisition and checked to be one pair (CL-359). `sidecar_state` is
    OK / ABSENT / AMBIGUOUS (both spellings present and differing, which
    `provenance.resolve_sidecar` refuses); `digest_state` is AGREE (the
    sidecar's `content_digest` is the digest of `text`), NO_DIGEST (a
    sidecar written before F29, or not a JSON object: uncheckable, stated)
    or NO_SIDECAR. A disagreement never reaches here: `read_pair` raises
    `CachePairMismatch`."""

    __slots__ = ("path", "text", "sidecar_path", "sidecar_text", "spelling",
                 "sidecar_state", "digest", "digest_state")

    def __init__(self, path, text, sidecar_path, sidecar_text, spelling,
                 sidecar_state, digest, digest_state):
        self.path = path
        self.text = text
        self.sidecar_path = sidecar_path
        self.sidecar_text = sidecar_text
        self.spelling = spelling
        self.sidecar_state = sidecar_state
        self.digest = digest
        self.digest_state = digest_state

    @property
    def rows(self) -> int:
        """Data rows: non-blank lines after the header (`rows_in`'s count)."""
        lines = self.text.splitlines()
        return sum(1 for line in lines[1:] if line.strip()) if lines else 0


def read_pair(path) -> PairRead:
    """Read a cache CSV AND its sidecar as one pair: both under one
    acquisition of the pair lock every publish takes, the committed pending
    served where a rename is still refused (nothing is written: a census in
    the suite must not finish a live publish), and the sidecar's `content_digest` compared with the
    digest of the very text read — always, not only on the door's cheap
    trigger, because a joint consumer's whole answer stands on the pair.

    CL-359 (F103). Raises `CachePairMismatch` (recorded as a publish event)
    where the sidecar describes other bytes, and FileNotFoundError where the
    CSV is absent. Both sidecar spellings are read, as
    `provenance.resolve_sidecar` reads them, so a reader of either spelling
    gets the same answer here.
    """
    path = pathlib.Path(path)
    from adaptive_apex.series import fingerprint as _fp
    from adaptive_apex.series import provenance as _pv
    append_p, replace_p = _pv.sidecar_candidates(path)
    from adaptive_apex.runtime import durable_replace as _dr
    with pair_lock(path):
        # READ-ONLY, unlike the door: it finishes nothing. A COMMITTED
        # pending pair is served as the door would serve it (the pending
        # where a rename is still refused); an UNCOMMITTED one (a publish
        # killed while staging) moved nothing live, so the live pair is read.
        committed = _dr.pending_state(_pair_paths(path)) == "COMMITTED"
        csv_p = _served(path) if committed else path
        with _dr.open_shared(str(csv_p), encoding="utf-8") as fh:
            text = fh.read()
        rep_served = _served(replace_p) if committed else replace_p
        have = [(p, name, _read_text_or_none(p))
                for p, name in ((append_p, "canonical"),
                                (rep_served, "suffix-replaced"))]
        have = [h for h in have if h[2] is not None]
    digest = _fp.fingerprint_text(text).digest
    if not have:
        return PairRead(path, text, None, None, None, "ABSENT", digest,
                        "NO_SIDECAR")
    if len(have) == 2 and have[0][2] != have[1][2]:
        return PairRead(path, text, None, None, None, "AMBIGUOUS", digest,
                        "NO_SIDECAR")
    side_p, spelling, side_text = have[0]
    try:
        sc = json.loads(side_text.lstrip("\ufeff"))
    except ValueError:
        sc = None
    want = sc.get(_fp.SIDECAR_DIGEST) if isinstance(sc, dict) else None
    if not want:
        return PairRead(path, text, side_p, side_text, spelling, "OK", digest,
                        "NO_DIGEST")
    if want != digest:
        _record_event(path, "mismatch", csv_digest=digest, sidecar_digest=want,
                      reader="read_pair")
        raise CachePairMismatch(
            f"{path.name}: the sidecar describes {want}, the CSV is {digest}; "
            "the two files are not one pair")
    return PairRead(path, text, side_p, side_text, spelling, "OK", digest,
                    "AGREE")


class CachePairMismatch(Exception):
    """A cache CSV whose sidecar describes a DIFFERENT series (CL-351): a
    publish cut between its two renames with its journal lost, or a pair
    mixed by hand. A miss, never data: the caller refetches."""


#: Where a cache publish's deferrals, recoveries and mismatches are recorded,
#: one JSON row each (CL-351). Beside the pairs, so a test's temporary cache
#: records into its own folder and never into the live one.
PUBLISH_EVENTS = "publish_events.jsonl"


def _events_path(path) -> pathlib.Path:
    p = pathlib.Path(path)
    try:
        p.resolve().relative_to(CACHE.resolve())
        return CACHE / PUBLISH_EVENTS
    except (ValueError, OSError):
        return p.parent / PUBLISH_EVENTS


def _record_event(path, kind: str, **fields) -> None:
    """Append one publish event. Never raises: the record of a deferral must
    not turn a deferral into a failure. `observed_at` is this process's
    clock at the I/O boundary, labelled as such (as `_observed_now`)."""
    try:
        from adaptive_apex.governance.locked_append import append_line
        row = {"observed_at": _observed_now(), "kind": kind,
               "file": pathlib.Path(path).name, **fields}
        append_line(_events_path(path), json.dumps(row, ensure_ascii=False))
    except Exception:                                  # noqa: BLE001
        pass


def _pair_paths(path) -> list:
    path = pathlib.Path(path)
    return [path, path.with_suffix(".provenance.json")]


def _served(p: pathlib.Path) -> pathlib.Path:
    """The file a reader is served for `p`: its committed pending where a
    recovery could not yet apply it, else `p` itself."""
    from adaptive_apex.runtime.durable_replace import pending_path
    pend = pathlib.Path(pending_path(p))
    return pend if pend.exists() else p


def _recover_pair(path) -> Optional[dict]:
    """Under the pair lock: finish or discard what a cut publish left
    pending (`durable_replace.recover_set`), recording what it did. None
    where nothing was pending."""
    from adaptive_apex.runtime import durable_replace as _dr
    paths = _pair_paths(path)
    if _dr.pending_state(paths) == "CLEAN":
        return None
    out = _dr.recover_set(paths)
    ev = {"state": out["state"],
          "applied": [pathlib.Path(p).name for p in out["applied"]],
          "discarded": [pathlib.Path(p).name for p in out["discarded"]]}
    if out["refused"]:
        ev["refused"] = out["refused"]["error"]
        ev["holders"] = _dr.holders(out["refused"]["path"])
    _record_event(path, "recovered" if not out["refused"] else "recovery_refused", **ev)
    return out


def _check_pair(path, csv_p: pathlib.Path, side_p: pathlib.Path, text: str,
                *, recovered: bool) -> None:
    """Raise `CachePairMismatch` where the sidecar served does not describe
    the text served. Hashes only when it can matter: the CSV newer than its
    sidecar, or a recovery just ran. A sidecar without a digest (written
    before F29) cannot be checked and passes, as before."""
    try:
        csv_t = csv_p.stat().st_mtime_ns
        side_t = side_p.stat().st_mtime_ns
    except OSError:
        return
    if not recovered and csv_t <= side_t:
        return
    sc = read_sidecar(path)
    from adaptive_apex.series import fingerprint as _fp
    want = (sc or {}).get(_fp.SIDECAR_DIGEST)
    if not want:
        return
    got = _fp.fingerprint_text(text).digest
    if got != want:
        _record_event(path, "mismatch", csv_digest=got, sidecar_digest=want,
                      csv_newer=csv_t > side_t)
        raise CachePairMismatch(
            f"{pathlib.Path(path).name}: the sidecar describes {want}, the CSV "
            f"is {got}; read as a miss and refetched")


#: F03 (CL-39; the discarded Binance OHLCV fields, RULED KEEP, Hussain "yes",
#: ledger addendum 665's note of 2026-10-12): open, high, low and volume are
#: kept in a COMPANION file beside each Binance series, in its own folder, so
#: the existing two-column close files and their 16 readers are untouched and
#: no `*_{interval}.csv` glob can pick a companion up as a series. RESEARCH
#: data only (Binance volume is not Kraken's); filled at each series' next
#: refresh, since every fetch already pages the full history. Since
#: R-CL570-1 (addendum 1083) a rule on crypto may read its finished open, high
#: and low through `series/range_input.py`; the label stands for VOLUME.
COMPANION_DIR = CACHE / "binance_ohlcv"


def companion_path(symbol: str, interval: str):
    """Where the OHLCV companion of a Binance series lives."""
    safe = symbol.replace("/", "-").replace(".", "_")
    return COMPANION_DIR / f"{safe}_{interval}.csv"


def _write_companion(symbol: str, interval: str, rows, *,
                     fetched_on: str, completeness=None) -> None:
    """Publish the companion THROUGH `_publish`, so it is a CSV and its own
    sidecar written as one unit under the pair lock like every cache file
    (the one-write-pair rule, `tests/test_cache_pair_write.py`). A failure is
    swallowed and leaves the close file, the series of record, as it was.

    F43 / CL-83 (2026-11-19, session A1): `completeness` is the close file's
    own declaration (`_completeness_sidecar`), computed once from the same
    klines and the vendor's own close times. Before this the companion's
    sidecar declared nothing (538 of 538 on 2026-11-19), so a reader could
    only borrow the close file's count when the two sidecars agreed
    (`series/range_input.py` `_trusted_count`) or drop the newest row blind.
    Its `series_id` names the companion, not the close series."""
    if not rows:
        return
    try:
        path = companion_path(symbol, interval)
        path.parent.mkdir(parents=True, exist_ok=True)
        body = "\n".join(",".join(str(x) for x in r) for r in rows)
        declared = dict(completeness or {})
        if "series_id" in declared:
            declared["series_id"] = f"{symbol}@{interval}:ohlcv"
        _publish(path, "date,open,high,low,close,volume\n" + body, {
            **declared,
            "symbol": symbol, "vendor": "binance-public-klines",
            "interval": interval, "fetched_on": fetched_on, "bars": len(rows),
            "first": rows[0][0], "last": rows[-1][0],
            "fields": "open,high,low,close,volume",
            "companion_of": f"{symbol.replace('/', '-').replace('.', '_')}_{interval}.csv",
            "note": "F03 companion (CL-39, ruled KEEP 2026-10-12); RESEARCH "
                    "data only for volume, Binance volume is not Kraken's; "
                    "open, high and low readable by a rule under R-CL570-1"})
    except Exception:
        pass


#: F29 (CL-120): the vintage ledger beside the cache — one row per publish of
#: each cache file, carrying the published digest, its year blocks, and WHERE
#: it differs from the previous vintage. The cache file is overwritten in
#: place by design (addendum 132); this is the record of what each overwrite
#: replaced, without keeping the bars.
VINTAGES = CACHE / "vintages"

#: F29, after prod-49's finding on the no-op drive (logged through the fault
#: door the same day, FIXED here): the cache files
#: this PROCESS has read or published, by path. A reader asking which bytes a
#: series came from asks `source_identity`, which answers ONLY for a file the
#: data layer actually served from — never by re-deriving a path beside the
#: live cache and opening it, which turned a drive whose `get_bars` was
#: faked into a reader of the live estate (I5 HERMETIC, `mc_loop_stage_noop`).
_TOUCHED: dict = {}


def source_identity(symbol: str, interval: str) -> dict:
    """The SOURCE block for a series `get_bars(spec, interval=...)` served —
    the sidecar identity of the file this process read or published for it
    (`series.fingerprint.source_from_sidecar`), or a block saying the data
    layer served no file for it (a faked `get_bars`, a series handed in from
    elsewhere), in which case NOTHING is opened. 4h/8h are served from the
    1h file, which `cache_path` already names."""
    from adaptive_apex.series import fingerprint as _fp
    p = cache_path(symbol, interval)
    op = _TOUCHED.get(str(p))
    if op is None:
        return {"file": None, "digest": None,
                "why": (f"the data layer read or published no cache file for "
                        f"{symbol}@{interval} in this process; the series came "
                        "from elsewhere, so no file identity is claimed")}
    # CL-359: the identity is the sidecar SERVED WITH the series, never the
    # sidecar on disk now, which a publish since may have replaced.
    served, side_text = served_sidecar(p)
    if served:
        try:
            sc = json.loads(side_text.lstrip("\ufeff")) if side_text else None
        except ValueError:
            sc = None
        sc = sc if isinstance(sc, dict) else None
    else:
        sc = read_sidecar(p)
    out = _fp.source_from_sidecar(sc, file=p.name)
    out["op"] = op
    return out


def served_path(symbol: str, interval: str) -> Optional[str]:
    """The cache file this process's data layer served for `symbol`@`interval`,
    or None where it served none (a faked `get_bars`, a series from elsewhere).
    F199 / CL-972 (R-CL972-1): the PIT replay's first-print leg reads that
    file's vintage ledger. ASKED of the data layer, like `source_identity`,
    never re-derived by a caller beside the live cache (F29's I5 rule)."""
    p = cache_path(symbol, interval)
    return str(p) if str(p) in _TOUCHED else None


def cache_path(symbol: str, interval: str) -> pathlib.Path:
    """The cache file `get_bars(spec, interval=...)` reads or writes for
    `symbol` — the one spelling of the stem, so a reader can name the file a
    series came from (F29) without re-deriving it."""
    safe = symbol.replace("/", "-").replace(".", "_")
    if interval in ("1d", "daily"):
        suffix = "daily"
    elif interval in _RESAMPLE_FROM_1H:
        suffix = "1h"             # 4h / 8h are resampled from the 1h file
    else:
        suffix = interval
    return CACHE / f"{safe}_{suffix}.csv"


def read_sidecar(path) -> Optional[dict]:
    """The sidecar beside a cache file, or None where it is absent or not a
    JSON object. Never raises: a reader asking for a series' identity must
    get 'none recorded', not a crash, when the record is not there."""
    try:
        side = pathlib.Path(path).with_suffix(".provenance.json")
        # CL-351: a sidecar pending a deferred publish is the COMMITTED one
        # (it is staged last, so it exists only once the whole pair is
        # staged); it describes the CSV the door serves, so it is the
        # identity a reader asking here is owed.
        from adaptive_apex.runtime.durable_replace import open_shared, pending_path
        for cand in (pathlib.Path(pending_path(side)), side):
            try:
                with open_shared(str(cand), encoding="utf-8") as fh:
                    raw = json.loads(fh.read())
                break
            except FileNotFoundError:
                continue
        else:
            return None
        return raw if isinstance(raw, dict) else None
    except (OSError, ValueError):
        return None


def vintage_path(path) -> pathlib.Path:
    """Where a cache file's vintage ledger lives: `vintages/<stem>.jsonl`
    BESIDE THE FILE, in the file's own folder.

    CL-483 (F96, 2026-11-12): it was `VINTAGES/<stem>.jsonl` whatever folder
    the file was published to, so a publish into a test's temporary cache
    appended to the live ledgers, and two files of one stem in different
    folders (the loop's `X_daily.csv` beside the presample and fx-candle
    stores' `X_daily.csv`) shared one ledger, each publish compared against
    the other file (`research/R-F96-suite-writes-repo-cache.md` section 1).
    For a file in the cache root this is `VINTAGES` exactly, so no live
    series' ledger moves; the subfolder stores' ledgers start beside them.
    The rows those stores already wrote into the root ledgers stay where they
    are (append-only)."""
    p = pathlib.Path(path)
    return p.parent / "vintages" / (p.stem + ".jsonl")


#: CL-686 (R-CL686-1, RULED by Hussain 2026-11-13, "1"; ledger 0266d802): the
#: frozen, committed list of the rows the old shared-folder key (CL-483) wrote
#: into other files' ledgers. Never a live store: a classification made once,
#: by the residue's own signature (`tools/vintage_residue.py`), and corrected
#: only by an appended `restore` entry. No ledger row is ever edited, voided or
#: removed; `read_vintages(..., as_recorded=True)` still returns every row.
RESIDUE_MANIFEST = pathlib.Path(__file__).resolve().parents[2] / "config" / "vintage_residue.jsonl"
_RESIDUE_CACHE: dict = {}


def residue_listed(ledger_name: str, manifest=None) -> frozenset:
    """{(row, digest, observed_at)} listed as residue for one ledger file
    name, restores applied in file order. A listing names the row's position
    in the RECORD and its identity, so it can never strike a different row:
    a ledger elsewhere (a test's temporary cache) whose row at that position
    carries another digest or observation is untouched."""
    m = pathlib.Path(manifest or RESIDUE_MANIFEST)
    try:
        stamp = m.stat().st_mtime_ns
    except OSError:
        return frozenset()
    key = (str(m), stamp)
    table = _RESIDUE_CACHE.get(key)
    if table is None:
        table = {}
        for line in _jsonl_rows.lines(m.read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            ident = (int(e["row"]), e.get("digest"), e.get("observed_at"))
            s = table.setdefault(e["ledger"], set())
            if e.get("restore"):
                s.discard(ident)
            else:
                s.add(ident)
        table = {k: frozenset(v) for k, v in table.items()}
        _RESIDUE_CACHE.clear()
        _RESIDUE_CACHE[key] = table
    return table.get(ledger_name, frozenset())


def read_vintages(path, *, as_recorded: bool = False) -> list:
    """Every vintage row of a cache file, oldest first; `[]` where none.

    The rows listed as CL-483 residue (`residue_listed`) are left out, so
    every reader and the writer's own previous-row comparison see only the
    file's own history (R-CL686-1). `as_recorded=True` returns the ledger
    exactly as written, which is what the residue tool classifies."""
    p = vintage_path(path)
    if not p.exists():
        return []
    out = []
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    if as_recorded:
        return out
    listed = residue_listed(p.name)
    if not listed:
        return out
    return [r for i, r in enumerate(out)
            if (i, r.get("digest"), r.get("observed_at")) not in listed]


def vintage_record(path, digest: str) -> Optional[dict]:
    """The ledger row of the vintage of `path` whose digest is `digest` —
    its year blocks and span, what a reader needs to LOCATE a restatement
    against a judged row that names only the digest. None where no row
    carries it (the vintage predates the ledger, or the ledger was lost)."""
    for row in read_vintages(path):
        if row.get("digest") == digest and row.get("blocks"):
            return dict(row)
    return None


def vintage_blocks(path, digest: str) -> Optional[dict]:
    """`vintage_record`'s year blocks alone."""
    rec = vintage_record(path, digest)
    return dict(rec["blocks"]) if rec else None


def _record_vintage(path, text: str, sidecar: dict, replaced: Optional[str] = None) -> None:
    """Append this publish's vintage row. Never raises and never stops a
    publish: a fetch must not fail because its record could not be written.
    The row carries the whole digest, EVERY year block (so a later reader can
    locate against it by digest alone), and the change against the previous
    row of the same file, classified by `series.fingerprint.locate`.

    `replaced` (R-F14L-1, PROVISIONAL): the text this publish replaced, for a
    daily or OHLCV file. When the change restates history, the replaced year
    blocks are kept (`series.kept_blocks.keep`) and the row names them under `kept`."""
    try:
        from adaptive_apex.governance.locked_append import append_line
        from adaptive_apex.series import fingerprint as _fp
        new = _fp.fingerprint_text(text)
        prev = None
        rows = read_vintages(path)
        if rows:
            try:
                prev = _fp.Fingerprint.from_record(rows[-1])
            except _fp.FingerprintMisuse:
                prev = None
        located = _fp.locate_text(prev, text) if prev else None
        change = located.as_record() if located else None
        kept = None
        if replaced is not None and located is not None and located.history_differs:
            try:
                from adaptive_apex.series import kept_blocks as _kb
                kept = _kb.keep(vintage_path(path).parent, pathlib.Path(path).stem,
                                replaced, prev, located)
            except Exception as exc:                   # noqa: BLE001
                kept = {"refused": f"{type(exc).__name__}: {str(exc)[:120]}"}
        row = {"file": pathlib.Path(path).name, "fetched_on": sidecar.get("fetched_on"),
               "observed_at": sidecar.get("observed_at"),
               "vendor": sidecar.get("vendor"), "field": sidecar.get("field"),
               **new.as_record(),
               "previous_digest": prev.digest if prev else None,
               "change": change}
        if kept is not None:
            row["kept"] = kept
        # F14 / R-F14L-2 (PROVISIONAL, ledger 0766b79b): the newest bar's FULL stamp.
        # The fingerprint keeps it as a date only, which cannot bound when an
        # intraday bar arrived; `series.vintage_arrival` reads this field.
        body = _fp.csv_body_lines(text)
        row["last_stamp"] = body[-1].split(",", 1)[0] if body else None
        append_line(vintage_path(path), json.dumps(row, ensure_ascii=False))
    except Exception:                                  # noqa: BLE001
        pass


def _publish(path, text: str, sidecar: dict, *, indent: int = 2) -> None:
    """Write a cache CSV and its sidecar as ONE unit, under the pair lock.

    The pair is the unit because L04 put the bar-completeness declaration in
    the sidecar: a CSV published without its sidecar is a completeness answer
    about a different series. ~~`write_text` is kept deliberately — under the
    lock there is nothing for an atomic rename to add, and a rename would
    break any reader that does not hold the lock.~~

    *(Struck 2026-10-20, F98 / CL-336.)* The lock serialises a writer
    against its readers; it does nothing against a KILL. A restart
    tree-kills the writer mid-`write_text`, Windows releases the dead
    process's lock, and the next reader takes it and reads a torn or empty
    CSV. Measured (`scripts/mc_f98_store_writes.py`, pause arm): an in-place
    write killed after its open reads EMPTY. And the rename no longer breaks
    a reader outside the lock: the remedy L06 measured failing 1,302 of
    1,315 writes was `os.replace` (MoveFileEx); the writer below is F52's
    POSIX-semantics rename with a bounded retry, which replaces a file a
    reader holds whenever that reader shares delete and retries the rest.
    So the pair is now staged as two flushed temps and renamed back to back
    under the same lock (`durable_replace.write_texts`): neither file can
    tear; a kill BETWEEN the two renames leaves a new CSV beside the old
    sidecar, whose `content_digest` then disagrees with the CSV (a stated
    limit, the window being the time between two renames). ~~A rename a
    reader blocks past the retry budget falls back to the old in-place
    write (R-F98-2), so a publish is never refused where it used to land.~~

    *(Struck 2026-10-22, CL-351.)* That fallback was the in-place write F98
    removed, reached whenever a reader outside the lock held the CSV past
    ~311 ms — and one plain read of the largest cache file holds it 443 ms,
    measured. The pair is now published with `if_refused="defer"`: staged
    whole under `.pending` names, renamed in order, and a refused rename
    leaves the rest COMMITTED and pending (recorded with the process that
    held the file) for the next door read or the next publish's
    `recover_pending` to apply. No cache file is written in place. The
    stated limit above stays, now detected: the door reader compares the
    sidecar's digest with the CSV it parses whenever the CSV is the newer
    file, and reads a disagreement as a miss.

    F29 (CL-120): the sidecar carries the IDENTITY of the text it describes —
    `content_digest` (sha256, 16 hex, over the CSV body with line endings
    normalised) and `content_blocks` (one 8-hex digest per calendar year) —
    computed from the exact text written, so a reader of the sidecar can say
    which bytes a verdict stood on after this file has been overwritten. The
    vintage ledger row is appended AFTER the pair, outside the pair lock,
    under its own append lock; its absence never fails a publish.
    """
    from adaptive_apex.series import fingerprint as _fp
    CACHE.mkdir(parents=True, exist_ok=True)
    fp = _fp.fingerprint_text(text)
    sidecar = dict(sidecar)
    sidecar[_fp.SIDECAR_ALGO] = _fp.ALGO
    sidecar[_fp.SIDECAR_DIGEST] = fp.digest
    sidecar[_fp.SIDECAR_BLOCKS] = fp.blocks
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    replaced = None
    with pair_lock(path):
        # R-F14L-1 (PROVISIONAL): the text this publish replaces, read under the
        # same lock, for a daily or OHLCV file only.
        from adaptive_apex.series import kept_blocks as _kb
        if _kb.keepable(path) and pathlib.Path(path).exists():
            try:
                replaced = pathlib.Path(path).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                replaced = None
        # CL-351 (R-CL351-1, self-resolved, PROVISIONAL): "defer", never
        # "in_place" — a rename a reader still holds past the budget leaves
        # the pair committed and pending for the next recovery, so no cache
        # file is ever written in place, and so none can be torn by a kill.
        r = _dr.write_texts(((path, text),
                             (path.with_suffix(".provenance.json"),
                              json.dumps(sidecar, indent=indent))),
                            encoding="utf-8", if_refused="defer")
        if r == _dr.DEFERRED:
            held = [str(p) for p in _pair_paths(path)
                    if pathlib.Path(_dr.pending_path(p)).exists()]
            _record_event(path, "deferred",
                          pending=[pathlib.Path(p).name for p in held],
                          holders=_dr.holders(held[0]) if held else [])
    _TOUCHED[str(path)] = "publish"       # F29: the file this process served from
    _SERVED_SIDECAR[str(path)] = json.dumps(sidecar, indent=indent)  # CL-359: the text written
    _record_vintage(path, text, sidecar, replaced=replaced)
    recover_pending()


def recover_pending(cache=None) -> dict:
    """Finish every pair a deferred or cut publish left pending under the
    cache — the root and its pair folders — each under ITS OWN pair lock, so
    an outside reader's staleness is bounded by the next publish of ANY
    series, not only the next read of its own. Run after every publish (a
    listing costs milliseconds against a fetch of seconds). Never raises:
    {"found", "applied", "still_pending"}."""
    out = {"found": 0, "applied": 0, "still_pending": 0}
    try:
        from adaptive_apex.runtime import durable_replace as _dr
        root = pathlib.Path(cache) if cache is not None else CACHE
        dirs = [root] + [d for d in (root / "binance_ohlcv", root / "splits") if d.is_dir()]
        seen = set()
        for d in dirs:
            if not d.is_dir():
                continue
            for e in d.iterdir():
                n = e.name
                if not n.endswith(_dr.PENDING_SUFFIX):
                    continue
                base = n[:-len(_dr.PENDING_SUFFIX)]
                if base.endswith(".provenance.json"):
                    csv_name = base[:-len(".provenance.json")] + ".csv"
                elif base.endswith(".csv"):
                    csv_name = base
                else:
                    continue
                key = d / csv_name
                if key in seen:
                    continue
                seen.add(key)
                out["found"] += 1
                with pair_lock(key):
                    rec = _recover_pair(key)
                if rec and not rec["refused"] and rec["state"] == "COMMITTED":
                    out["applied"] += 1
                elif rec and rec["refused"]:
                    out["still_pending"] += 1
    except Exception:                                  # noqa: BLE001
        pass
    return out


def eod_rows(symbol: str, start: str, end: str) -> list:
    """The vendor's raw daily rows for `symbol` from `start` to `end` — the
    pre-sample block's fetch (`series/presample.py`, F70 CL-212), kept in
    THIS module because it is the single history channel (`tests/
    test_single_history_channel.py`, CP-VENDOR-1). Not through
    `EodhdAdapter.fetch_ohlcv`: its truncation guard reads a request from
    1900 that returns ten years as a silent truncation and raises, which is
    exactly the answer a pre-sample request expects. Writes nothing; the
    caller publishes what it keeps."""
    import urllib.request
    url = (f"https://eodhd.com/api/eod/{symbol}?from={start}&to={end}"
           f"&fmt=json&api_token={_api_key()}")
    req = urllib.request.Request(url, headers={"User-Agent": "apex-data-layer"})
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.loads(r.read())
    return out if isinstance(out, list) else []


#: The longest window ONE 1-minute request may span. Measured 2026-10-19
#: (research/HANDOVER-F14-fx-aligned-candle.md §3): 120 days answered in
#: ~3.7 s with 126,450 bars; 150 days answered HTTP 422. A caller asking
#: for more is refused here rather than truncated by the vendor.
MINUTE_WINDOW_MAX_DAYS = 120


def eodhd_minutes(symbol: str, start_epoch: int, end_epoch: int) -> list:
    """The vendor's raw 1-minute rows for `symbol` over [start, end) in
    epoch seconds — the FX aligned-candle build's fetch (F14, CL-327,
    addendum 797), kept in THIS module because it is the single history
    channel (CP-VENDOR-1). ONE request, no loop, no cache and no writes: the
    builder (`series/fx_candle.py`) aggregates as it fetches and publishes
    daily candles only, and the call budget (`data_vendors/
    fx_minute_budget.py`) decides which windows to ask for.

    Each row is the vendor's own: `timestamp` (the minute's START, epoch
    seconds, UTC), `gmtoffset`, `datetime`, `open`, `high`, `low`, `close`.
    A refusal raises `IntradayUnavailable` carrying `code` and `headers`, the
    attributes `refusal.refusal_from_exception` reads (F14 / CL-66), so the
    fetch memory can classify it; a 404 is the vendor holding no such
    ticker."""
    import urllib.error
    import urllib.request
    start_epoch, end_epoch = int(start_epoch), int(end_epoch)
    if end_epoch <= start_epoch:
        raise MarketDataMisuse(f"{symbol}: empty minute window "
                               f"[{start_epoch}, {end_epoch})")
    if end_epoch - start_epoch > MINUTE_WINDOW_MAX_DAYS * 86400:
        raise MarketDataMisuse(
            f"{symbol}: a 1m request spans at most {MINUTE_WINDOW_MAX_DAYS} "
            f"days; asked for {(end_epoch - start_epoch) / 86400:.1f}")
    # The vendor's `to` is inclusive of a bar starting exactly on it; the
    # window is half-open, so ask to one second before `end`.
    url = ("https://eodhd.com/api/intraday/"
           f"{symbol}?interval=1m&from={start_epoch}&to={end_epoch - 1}"
           f"&fmt=json&api_token={_api_key()}")
    req = urllib.request.Request(url, headers={"User-Agent": "apex-data-layer"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            out = json.loads(r.read())
    except urllib.error.HTTPError as exc:
        meaning = ("the vendor holds no bars for this symbol"
                   if exc.code in (404, 410) else
                   "the plan's entitlement, not the data"
                   if exc.code in (401, 402, 403) else
                   "the window is longer than the vendor serves"
                   if exc.code == 422 else "the vendor's answer")
        err = IntradayUnavailable(
            f"{symbol}: EODHD intraday 1m refused with HTTP {exc.code} — "
            f"{meaning}")
        err.code = exc.code
        err.headers = dict(exc.headers or {}) if exc.headers else {}
        raise err from exc
    return [r for r in out if isinstance(r, dict)] if isinstance(out, list) else []


#: Binance's own page size for one klines request.
BINANCE_KLINES_LIMIT = 1000


def binance_minutes(symbol: str, start_ms: int, end_ms: int) -> list:
    """Binance's public 1-minute klines for a crypto `symbol` (``*-USD.CC``,
    asked as the USDT pair, as `get_bars` asks) over [start_ms, end_ms), one
    request per page of `BINANCE_KLINES_LIMIT`. F131 (CL-517): the fills of a
    sub-hour decision are priced from these. No cache and no writes: the
    minute store (`series/minute_bars.py`) keeps what it is given.

    Each row is (open_ms, close, close_time_ms), the vendor's index 0, 4 and
    6 ("Open time", "Close", "Close time", Binance Spot REST). A page that
    returns nothing ends the walk; an HTTP refusal raises
    `IntradayUnavailable` carrying `code` (the fetch memory's reading)."""
    import time as _time
    import urllib.error
    import urllib.request
    start_ms, end_ms = int(start_ms), int(end_ms)
    if end_ms <= start_ms:
        raise MarketDataMisuse(f"{symbol}: empty minute window")
    base = symbol.replace("-USD.CC", "USDT")
    out: list = []
    cursor = start_ms
    while cursor < end_ms:
        url = ("https://api.binance.com/api/v3/klines?symbol="
               f"{base}&interval=1m&startTime={cursor}&endTime={end_ms - 1}"
               f"&limit={BINANCE_KLINES_LIMIT}")
        req = urllib.request.Request(url, headers={"User-Agent": "apex-data-layer"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                batch = json.loads(r.read())
        except urllib.error.HTTPError as exc:
            err = IntradayUnavailable(
                f"{symbol}: Binance 1m klines refused with HTTP {exc.code}")
            err.code = exc.code
            err.headers = dict(exc.headers or {}) if exc.headers else {}
            raise err from exc
        if not isinstance(batch, list) or not batch:
            break
        for b in batch:
            out.append((int(b[0]), float(b[4]),
                        int(b[6]) if len(b) > 6 else int(b[0]) + 59_999))
        if len(batch) < BINANCE_KLINES_LIMIT:
            break
        cursor = int(batch[-1][0]) + 60_000
        _time.sleep(0.12)
    return out


#: F14 / CL-984, R-CL984-1 option (c1), BUILT PROVISIONAL 2026-12-02 (session A9;
#: research/R-CL984-daily-field-alternation.md sections 14-16). When True, a
#: non-US EQUITY's daily file means `adjusted_close` for every reader, the field
#: creation judged it on, so the 14 non-US forward legs and the judge stand on one
#: series. HELD False: flipping it moves what the live forward legs step on, which
#: waits for Hussain's yes on R-CL984-1. On his yes, set True and retire
#: `tests/test_cl984_c1_adjusted_default.py::test_the_live_act_is_held_until_the_ruling`.
#: RULED 2026-12-02 (Hussain, ledger addendum 1542 item 19, "(c1) as built;
#: NON_US_ADJUSTED_DEFAULT turns on and its held test retires"): ON, session A9.
#: It reaches the standing loops only through an adopted release.
NON_US_ADJUSTED_DEFAULT = True


def _declared_adjusted(symbol: str) -> bool:
    """True where (c1) declares `adjusted_close` for a non-US equity: the
    declaration is on, and the symbol carries corporate actions
    (`split_records.applies_to`: an exchange suffix that is not FX, crypto,
    an index, a commodity, a bond or money)."""
    if not NON_US_ADJUSTED_DEFAULT or not symbol or symbol.upper().endswith(".US"):
        return False
    from adaptive_apex.data_vendors import split_records as _sr
    return _sr.applies_to(symbol)


def default_field(symbol: str) -> str:
    """The daily price field read when a universe entry names none — ONE
    declaration, read by `get_daily` and by the pre-sample block
    (`series/presample.py`), so a block is the same quantity as the series it
    precedes. `adjusted_close` for `.US`; `adjusted_close` for a non-US equity
    once (c1) is declared (`NON_US_ADJUSTED_DEFAULT`, held False until ruled);
    else `close`."""
    if symbol.upper().endswith(".US") or _declared_adjusted(symbol):
        return "adjusted_close"
    return "close"


def field_of(spec: dict):
    """(field, how) for one universe entry: the field a daily read of it reads,
    and whether the entry NAMED it ("named") or the declaration supplied it
    ("default"). The one resolution `get_daily` uses, so a runner that records
    the field it stepped on (CL-984 (r1), the forward legs' dated seam) records
    what was read."""
    named = (spec or {}).get("field")
    if named:
        return named, "named"
    return default_field(((spec or {}).get("symbol") or "").strip()), "default"


def _split_adjusted(symbol: str, series: list) -> list:
    """F70 (CL-213): the series adjusted for the vendor's split records,
    applied only where the data confirm each record (`series/split_adjust`).

    The CACHE keeps the vendor's bars as served; the adjustment is a pure
    function of those bars and the cached records, applied on every read, so
    deleting either file returns the other to the vendor's state. Records are
    read from the cache only (`split_records.records_for` never calls the
    vendor) — fetching them is the explicit data act `tools/data_acts.py`.
    Never raises: a fetch must not fail because a record could not be read,
    and the raw series is what every caller received before this existed.
    """
    try:
        a = split_adjustment(symbol, series)
        return a.series if a is not None else _adjusted_cut(symbol, series, None)
    except Exception:                                  # noqa: BLE001
        return series


def _adjusted_cut(symbol: str, series: list, field) -> list:
    """F70 / CL-1442 (PROVISIONAL, R-CL1442-1 (a)): where `split_adjustment`
    consults nothing because the series is a daily read on the vendor's
    ADJUSTED close, that series is still read at its own split records
    (`series/adjusted_breaks`) and served from its newest break no second
    reference refutes. No ratio is ever applied to it (seed 739539 stands);
    `split_adjustment`'s None contract is unchanged, since
    `tools/data_acts.py` reports through it. Never raises."""
    if not (series and len(str(series[0][0])) <= 10
            and (field or default_field(symbol)) == "adjusted_close"):
        return series
    from adaptive_apex.data_vendors import split_records as _sr
    return _sr.cut_adjusted(symbol, series, kind="daily")


def _split_adjusted_as(symbol: str, series: list, field: str) -> list:
    """`_split_adjusted` for a daily series read on a field OTHER than the
    declared one (`get_daily`'s `foreign` path). CL-1114 (L1): keyed on the
    field actually read, so a non-US equity's `close` series gets a split
    reading instead of the "adjusted by definition" pass-through. Never
    raises, as `_split_adjusted`."""
    try:
        a = split_adjustment(symbol, series, field=field)
        return a.series if a is not None else _adjusted_cut(symbol, series, field)
    except Exception:                                  # noqa: BLE001
        return series


def split_adjustment(symbol: str, series: list, field=None):
    """The ONE decision `_split_adjusted` applies, with its per-record
    readings — or None where nothing is consulted (not an equity; a daily
    series read on the adjusted close; no record file). `tools/data_acts.py`
    reports through this same function, so the report is what the read does.
    May raise; the read path catches.

    `field` is the daily field the series was ACTUALLY read on (None: the
    declared `default_field`). CL-1114 (L1): the guard below keyed on the
    default alone, so a non-US daily series read on `close` (`get_daily`'s
    `foreign` path) was served raw with no split reading at all."""
    from adaptive_apex.data_vendors import split_records as _sr
    if not _sr.applies_to(symbol):
        return None
    if (series and len(str(series[0][0])) <= 10
            and (field or default_field(symbol)) == "adjusted_close"):
        # A daily series read on the vendor's ADJUSTED close is adjusted
        # by definition: a record applied to it can only write a false
        # jump (planted, seed 739539). Never touched.
        return None
    _state, recs = _sr.records_for(symbol)
    if not recs:
        return None
    from adaptive_apex.series.split_adjust import adjust
    return adjust(symbol, series, recs,
                  witness=_sr.adjusted_daily_witness(symbol, series))


def _field_changed(path, field: str) -> bool:
    """True when the cached daily file's sidecar names a DIFFERENT price field
    from `field`. F14 / CL-984: the daily cache is keyed by symbol only, and the
    creation path names `adjusted_close` for every symbol while the default reads
    `close` outside the US, so the same file alternated between the two (15
    non-US files since 2026-11-01; up to 96% one-day and 11.4% annual return
    gaps between the fields: research/R-CL984-daily-field-alternation.md). A
    caller that NAMES its field is never served the other one: this makes that
    a cache MISS. Read through the shared reader (CL-351); an unreadable or
    absent sidecar is not judged here."""
    side = pathlib.Path(path).with_suffix(".provenance.json")
    from adaptive_apex.runtime import durable_replace as _dr
    try:
        meta = json.loads(_dr.read_shared_text(side, encoding="utf-8"))
    except (OSError, ValueError):
        return False
    held = meta.get("field")
    return bool(held) and held != field


def _one_series(symbol: str) -> bool:
    """True where the vendor's `close` and `adjusted_close` are ONE series: a
    symbol that is not `.US` and carries no corporate actions
    (`split_records.applies_to` False: FX, crypto, an index, a commodity, a
    bond or money). F14 / CL-1290, derived from data: on the live cache
    2026-12-10 the two fields agree on all 178,758 rows of the 57 such
    `_ohlcv` files (53 CC, 4 FOREX); no other class is cached daily, so the
    rule's reach beyond FX and crypto is UNMEASURED
    (research/R-CL1268-CL1290-daily-field.md section 2)."""
    if not symbol or symbol.upper().endswith(".US"):
        return False
    from adaptive_apex.data_vendors import split_records as _sr
    return not _sr.applies_to(symbol)


#: F14 / CL-1268: why a vendor bar's value is refused (named in the sidecar).
REFUSED_BAR_REASON = ("the asked field is zero, absent or not finite; refused, "
                      "never replaced by the raw close (CL-1268)")


def _verification_for(symbol: str, interval: str) -> dict:
    """F14 / CL-1201: the read's verification scope and state (`verification_gate.require_scope`), which
    raises `VendorVerificationAbsent` only for an ENFORCED scope with no logged sample pull."""
    from adaptive_apex.data_vendors import verification_gate as _vg
    return _vg.require_scope(_vg.scope_of(symbol, interval))


def _production_adapter():
    """F14 / CL-1201: the EODHD adapter every production library read uses, built with the registry made
    from the logged verifications (`verification_gate.production_registry`), never the bypass the
    adapter's contract reserves for the sample-pull script."""
    from adaptive_apex.data_vendors.eodhd_adapter import EodhdAdapter
    from adaptive_apex.data_vendors.verification_gate import production_registry
    return EodhdAdapter(api_key=_api_key(), verification_registry=production_registry())


def _daily_value(b, field: str):
    """The bar's value of `field`, or None when it must be REFUSED: zero,
    absent, non-numeric or not finite. F14 / CL-1268: before this,
    `getattr(b, field) or b.close` put the RAW close into an adjusted series
    under a sidecar saying `adjusted_close`, a zero close vanished with no
    trace, and a NaN entered the series."""
    import math as _math
    v = getattr(b, field, None)
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if (v and _math.isfinite(v)) else None


def get_daily(spec: dict, *, fetched_on: str, end: Optional[date] = None,
              refresh: bool = False,
              observed_at: Optional[str] = None) -> list:
    """Daily closes for one universe entry, API-first, cache-through.

    `observed_at` is the fetch MOMENT (ISO UTC) and defaults to now at the
    write. It is the observer's clock and is recorded under that name; the
    bar's own close is derived separately and recorded as `origin_close`.

    F14 / CL-1290: ONE field declaration per daily file, `default_field`. A
    caller naming `adjusted_close` for a one-series symbol (FX, crypto) is
    served from, and writes, the declared file, since the two fields are one
    series there. A caller naming a field that is a DIFFERENT series from the
    declared one is fetched its own field, never served from or published
    over the declared file, so no two callers can alternate one file.
    F14 / CL-1268: a bar whose value is refused (`_daily_value`) is left out
    and named in the sidecar's `refused_bars`.
    """
    symbol = (spec.get("symbol") or "").strip()
    source = (spec.get("source") or "eodhd").strip().lower()
    field, _how = field_of(dict(spec, symbol=symbol))
    declared = default_field(symbol) if symbol else field
    if field != declared and _one_series(symbol):
        field = declared                     # one series: one file, one field
    foreign = field != declared              # a different series: never published
    if not symbol:
        raise MarketDataMisuse("a universe entry needs a symbol")
    if source == "kraken":
        raise MarketDataMisuse(
            "kraken is the trading venue, not the data vendor: its public "
            "OHLC caps at 720 candles and would silently truncate history. "
            "Fetch the composite via eodhd instead.")
    if source != "eodhd":
        raise MarketDataMisuse(f"unknown source {source!r}")

    safe = symbol.replace("/", "-").replace(".", "_")
    path = CACHE / f"{safe}_daily.csv"
    # F14 / CL-984: only a caller that NAMES its field is protected; a caller
    # that names none reads whatever the file holds, which is the open choice
    # of which field a symbol's daily file means (an ask, not this build).
    # R-CL984-1 (c1), provisional: once the default is a DECLARATION for a
    # non-US equity, it is protected like a named field, so a no-field reader
    # of a file the other field left behind re-fetches rather than keep the
    # alternation alive from the stale side.
    named = bool(spec.get("field")) or _declared_adjusted(symbol)
    # F14 / CL-1290: a one-series symbol's file is the same series under
    # either field, so a field difference there is never a miss (a miss is
    # what let a named reader rewrite the tester's file, with an older
    # `fetched_on`, and withdraw its newest bar).
    stale_field = (named and not _one_series(symbol)
                   and _field_changed(path, field))
    if path.exists() and not refresh and not foreign and not stale_field:
        try:
            return _split_adjusted(symbol, _read_cached(
                path, lambda rows: [(r["date"], float(r["value"])) for r in rows]))
        except CachePairMismatch:          # CL-351: a mixed pair is a MISS
            pass

    # F14 / CL-1201 (O3, PROVISIONAL): the adapter is built on the logged record, never the bypass,
    # and this read's scope travels on its sidecar; an ENFORCED unverified scope refuses here.
    _verification = _verification_for(symbol, "1d")
    adapter = _production_adapter()
    bars = adapter.fetch_ohlcv(symbol, DEFAULT_START,
                               end or date.fromisoformat(fetched_on),
                               expect_delisting=True)
    series, refused = [], []
    for b in bars:
        value = _daily_value(b, field)
        if value is None:
            refused.append(str(b.date))
        else:
            series.append((str(b.date), value))
    if not series:
        raise MarketDataMisuse(f"{symbol}: the vendor returned nothing")
    if foreign:
        # F14 / CL-1290: another series than the file declares: served to
        # its caller, never published over the declared file.
        return _split_adjusted_as(symbol, series, field)
    sidecar = {
        "symbol": symbol, "vendor": "EODHD", "field": field,
        "interval": "1d", "verification": _verification,
        "fetched_on": fetched_on, "bars": len(series),
        "first": series[0][0], "last": series[-1][0],
        "note": "disposable cache of an API fetch (addendum 132); "
                "delete freely, it refetches on demand",
    }
    if refused:                              # F14 / CL-1268: named, never hidden
        sidecar["refused_bars"] = {"count": len(refused), "field": field,
                                   "dates": refused[:50],
                                   "reason": REFUSED_BAR_REASON}
    sidecar.update(_completeness_sidecar(
        series, symbol=symbol, interval="1d", observed_at=observed_at,
        source="eodhd"))
    _publish(path, "date,value\n" + "\n".join(f"{d},{v}" for d, v in series),
             sidecar)
    return _split_adjusted(symbol, series)


def get_daily_ohlcv(spec: dict, *, fetched_on: str, end: Optional[date] = None,
                    refresh: bool = False,
                    observed_at: Optional[str] = None) -> list:
    """Full daily OHLCV for one universe entry, API-first, cache-through.

    Added 2026-09-02 (prospecting stage 8, capability-register B2): the
    vendor has ALWAYS returned open/high/low/close/volume and `get_daily`'s
    cache discards everything but one close per bar — so capacity, Amihud
    illiquidity and range-based volatility were blocked by our own cache
    schema, not by the vendor. This is the additive fix: a parallel
    `{sym}_ohlcv.csv` cache; `get_daily` and its close-only cache are
    UNCHANGED, so every existing consumer keeps its exact contract.

    Returns [(iso_date, open, high, low, close, adjusted_close, volume)].
    """
    symbol = (spec.get("symbol") or "").strip()
    source = (spec.get("source") or "eodhd").strip().lower()
    if not symbol:
        raise MarketDataMisuse("a universe entry needs a symbol")
    if source != "eodhd":
        raise MarketDataMisuse(
            f"get_daily_ohlcv: source {source!r} unsupported — eodhd only "
            "(kraken remains the trading venue, not the data vendor)")

    safe = symbol.replace("/", "-").replace(".", "_")
    path = CACHE / f"{safe}_ohlcv.csv"
    if path.exists() and not refresh:
        try:
            return _read_cached(path, lambda rows: [
                (r["date"], float(r["open"]), float(r["high"]),
                 float(r["low"]), float(r["close"]),
                 float(r["adjusted_close"]), float(r["volume"]))
                for r in rows])
        except CachePairMismatch:          # CL-351: a mixed pair is a MISS
            pass

    # F14 / CL-1201 (O3, PROVISIONAL): as `get_daily`.
    _verification = _verification_for(symbol, "ohlcv")
    adapter = _production_adapter()
    bars = adapter.fetch_ohlcv(symbol, DEFAULT_START,
                               end or date.fromisoformat(fetched_on),
                               expect_delisting=True)
    series = [(str(b.date), float(b.open), float(b.high), float(b.low),
               float(b.close), float(b.adjusted_close), float(b.volume))
              for b in bars if b.close]
    if not series:
        raise MarketDataMisuse(f"{symbol}: the vendor returned nothing")
    header = "date,open,high,low,close,adjusted_close,volume\n"
    sidecar = {
        "symbol": symbol, "vendor": "EODHD", "fields": "ohlcv+adj",
        "interval": "1d", "verification": _verification,
        "fetched_on": fetched_on, "bars": len(series),
        "first": series[0][0], "last": series[-1][0],
        "note": "disposable OHLCV cache (stage 8 act 1, addendum 173); "
                "delete freely, it refetches on demand",
    }
    # The OHLCV rows are 7-tuples; element 0 is the date, which is what the
    # completeness owner reads. CL-62's Where cell did not name this site.
    sidecar.update(_completeness_sidecar(
        series, symbol=symbol, interval="1d", observed_at=observed_at,
        source="eodhd"))
    _publish(path, header + "\n".join(",".join(str(v) for v in row)
                                      for row in series), sidecar)
    return series


#: Intervals the bar layer accepts. "1d" routes to `get_daily`;
#: intraday routes per source below. Weekly stays a LOCAL resample.
INTERVALS = ("15m", "1h", "4h", "8h", "1d")

#: Binance kline interval names for the fetchable grains; 4h/8h derive
#: locally from 1h (a resample is not a fetch — same rule as weekly).
_BINANCE_NATIVE = {"15m": "15m", "1h": "1h"}
#: Cut from 1h by the CLOCK on read (F14 / CL-518, `series/clock_bars.py`), never by position.
_RESAMPLE_FROM_1H = {"4h": 4, "8h": 8}


class IntradayUnavailable(MarketDataMisuse):
    """The interval exists; the vendor path for this instrument does not
    (yet). Carries WHICH upgrade unlocks it, so a caller can record a
    cell as vendor-blocked rather than absent."""



#: EODHD intraday: native intervals the estate uses, and the vendor's
#: maximum span per request (its documented limits: 1m 120 days, 5m 600
#: days, 1h 7200 days). 15m is not native there; it resamples from 5m.
_EODHD_NATIVE = {"1h": ("1h", 7200), "15m": ("5m", 600)}
_EODHD_RESAMPLE = {"15m": 3}          # the last 5m close of each 15m slot (`series/clock_bars.py`)
#: Non-US intraday history begins here at the vendor (its own FAQ).
_EODHD_INTRADAY_START = "2020-10-01"


def _clock_cut_hours(symbol: str, hourly: list, interval: str) -> list:
    """A 4h or 8h series from the 1h one, by the symbol's own clock (CL-518)."""
    from adaptive_apex.series import clock_bars as _CB
    return _CB.cut_for(symbol, hourly, span_minutes=60 * _RESAMPLE_FROM_1H[interval], step_minutes=60)


def _precut_15m(path, interval: str) -> bool:
    """True for an EODHD intraday cache of a CLOCK-CUT interval whose sidecar
    carries no cut mark: written before the clock cut (F14 / CL-518, 8f1a9e87)
    by a release without it, so its bars are every third 5-minute bar BY
    POSITION. F14 / CL-963 (measured 2026-11-20): 287 such 15m files remained
    in the live cache, all fetched 2026-11-10, while every one fetched from
    2026-11-16 carried the mark. Such a file is read as a cache MISS, the same
    as a missing file: re-fetched and cut by the clock, never served as if it
    were cut. A file with no sidecar is not judged here (the pair reader's own
    mismatch rule, CL-351, holds)."""
    if interval not in _EODHD_RESAMPLE:
        return False
    side = pathlib.Path(path).with_suffix(".provenance.json")
    from adaptive_apex.runtime import durable_replace as _dr
    try:
        # CL-351: through the shared reader, never a plain open in a loop's reach
        meta = json.loads(_dr.read_shared_text(side, encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return meta.get("vendor") == "eodhd-intraday" and "cut" not in meta


def _eodhd_intraday(symbol: str, interval: str, *, fetched_on: str,
                    refresh: bool = False,
                    observed_at: Optional[str] = None) -> list:
    """Intraday closes for a non-crypto symbol from EODHD, into the same
    disposable cache the Binance branch uses, with provenance. Raises
    IntradayUnavailable (never returns a partial series silently) when
    the vendor refuses (plan lapsed: 403) or serves nothing."""
    if interval in _RESAMPLE_FROM_1H:
        hourly = _eodhd_intraday(symbol, "1h", fetched_on=fetched_on,
                                 refresh=refresh, observed_at=observed_at)
        return _clock_cut_hours(symbol, hourly, interval)
    native, max_days = _EODHD_NATIVE[interval]
    safe = symbol.replace("/", "-").replace(".", "_")
    path = CACHE / f"{safe}_{interval}.csv"
    if path.exists() and not refresh and not _precut_15m(path, interval):
        # F70 (CL-213): the vendor's intraday bars are UNADJUSTED; 98 of 107
        # recorded splits sat in the cached US 1h series as raw jumps.
        try:
            return _split_adjusted(symbol, _read_cached(
                path, lambda rows: [(r["date"], float(r["value"])) for r in rows]))
        except CachePairMismatch:          # CL-351: a mixed pair is a MISS
            pass
    import time as _time
    import urllib.error
    import urllib.request
    from datetime import datetime, timezone, timedelta
    start = datetime.strptime(_EODHD_INTRADAY_START, "%Y-%m-%d").replace(
        tzinfo=timezone.utc)
    end = datetime.strptime(fetched_on[:10], "%Y-%m-%d").replace(
        tzinfo=timezone.utc) + timedelta(days=1)
    # F14 / CL-1201 (O3, PROVISIONAL): this path reaches the vendor by urllib, past any adapter, so the
    # per-scope gate is asked here; RECORD mode names the scope on the sidecar, ENFORCED refuses.
    _verification = _verification_for(symbol, interval)
    series = []
    cursor = start
    while cursor < end:
        window_end = min(cursor + timedelta(days=max_days), end)
        url = ("https://eodhd.com/api/intraday/"
               f"{symbol}?interval={native}&from={int(cursor.timestamp())}"
               f"&to={int(window_end.timestamp())}&fmt=json"
               f"&api_token={_api_key()}")
        req = urllib.request.Request(
            url, headers={"User-Agent": "apex-data-layer"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                batch = json.loads(r.read())
        except urllib.error.HTTPError as exc:
            # F14 / CL-66: the STATUS travels with the refusal (`code`,
            # `headers`, the attributes `refusal.refusal_from_exception`
            # reads), and the sentence says what the status means. Until
            # 2026-10-19 every status read "the plan's entitlement, not the
            # data", and a 404 - the vendor holding no bars for this symbol,
            # 57 asks for each of 300.HK and the .TSE names in one week - was
            # filed as a FAULT that could only be asked again.
            meaning = ("the vendor holds no bars for this symbol"
                       if exc.code in (404, 410) else
                       "the plan's entitlement, not the data"
                       if exc.code in (401, 402, 403) else
                       "the vendor's answer")
            err = IntradayUnavailable(
                f"{symbol}: EODHD intraday {native} refused with HTTP "
                f"{exc.code} — {meaning}")
            err.code = exc.code
            err.headers = dict(exc.headers or {}) if exc.headers else {}
            raise err from exc
        if isinstance(batch, list):
            for b in batch:
                close = b.get("close")
                ts = b.get("timestamp")
                if close is None or ts is None:
                    continue
                stamp = datetime.fromtimestamp(
                    int(ts), timezone.utc).strftime("%Y-%m-%d %H:%M")
                series.append((stamp, float(close)))
        cursor = window_end
        _time.sleep(0.12)
    if not series:
        raise IntradayUnavailable(
            f"{symbol}: EODHD served no {native} bars since "
            f"{_EODHD_INTRADAY_START}")
    # F319 / CL-1393: the vendor serves some bars twice at one stamp (483 in
    # 66 live files, 13 with differing values). On the NATIVE rows, before the
    # clock cut (a 5m repeat at a slot's end would close the slot twice), and
    # before the declaration below, so the file, its trusted count and every
    # reader agree: an identical repeat is kept once, a conflicting one keeps
    # neither row, and both are recorded on the sidecar.
    from adaptive_apex.series import repeated_stamps as _rs
    _repeats = _rs.collapse(series)
    series = list(_repeats.bars)
    if not series:
        raise IntradayUnavailable(
            f"{symbol}: every {native} bar EODHD served conflicted with a repeat of its own stamp")
    if interval in _EODHD_RESAMPLE:
        from adaptive_apex.series import clock_bars as _CB
        series = _CB.cut_for(symbol, series, span_minutes=15, step_minutes=5)
        if not series:
            raise IntradayUnavailable(f"{symbol}: no {interval} slot closed in the {native} bars served")
    sidecar = {
        "symbol": symbol, "vendor": "eodhd-intraday",
        "native_interval": native, "interval": interval, "verification": _verification,
        **({"cut": "clock-v1"} if interval in _EODHD_RESAMPLE else {}),
        "fetched_on": fetched_on, "bars": len(series),
        "first": series[0][0], "last": series[-1][0],
        "note": "disposable cache of an API fetch (addendum 132); "
                "ALL-IN-ONE plan purchased 2026-09-17; closes only, "
                "UTC stamps; non-US history from the vendor's "
                "October 2020 start",
        **_repeats.sidecar_fields()}
    # CL-83's Where cell names only the Binance branch. This one has the
    # same defect - 4 files measured 2026-10-05, small because the vendor's
    # own publication lag usually hides it, which is luck not a mechanism.
    sidecar.update(_completeness_sidecar(
        series, symbol=symbol, interval=interval, observed_at=observed_at,
        source="eodhd-intraday"))
    _publish(path, "date,value\n" + "\n".join(f"{d},{v}" for d, v in series),
             sidecar, indent=1)
    return _split_adjusted(symbol, series)

#: WHICH VENDOR SERVES THIS REQUEST — ONE DECLARATION, TWO READERS.
#:
#: `get_bars` below routes by these same three rules, and `HC-DQ-0`'s refusal
#: recorder needs the answer at the CATCH site, where the exception has
#: travelled out of the branch that chose the vendor. A second copy of the
#: rule in the loop would be R-002's shape and would drift the first time a
#: vendor moved, so there is one function and
#: `tests/test_vendor_refusal_record.py` asserts it agrees with the branch
#: `get_bars` actually takes rather than with a restatement of it.
VENDORS = ("eodhd", "binance")


def vendor_for(symbol: str, interval: str) -> str:
    """The vendor `get_bars` will use for this (symbol, interval).

    Crypto (`*.CC`) intraday is Binance, including the 4h and 8h intervals
    that are RESAMPLED from Binance's 1h and therefore refuse at Binance.
    Everything else is EODHD - daily for every asset, and intraday for
    everything that is not `.CC`.

    **DELEGATES to `routing.route_for` since CP-VENDOR-3 (2026-09-26).**
    It carried the rule as two conditionals, which was one copy too many
    the moment the routing table gained its reasons — and a second copy
    is R-002's shape. The behaviour is unchanged for every combination
    the table declares; an UNDECLARED one now raises instead of quietly
    returning eodhd, which is E02's pin.
    """
    from .routing import vendor_for_symbol
    return vendor_for_symbol(symbol, interval)


def get_bars(spec: dict, *, interval: str, fetched_on: str,
             refresh: bool = False,
             observed_at: Optional[str] = None) -> list:
    """Bars at any supported interval — the timeframe-agnostic entry
    point (operator directive 2026-09-01: the pipeline hunts all
    timeframes for all approved contracts).

    * ``1d`` — `get_daily`, unchanged (EODHD).
    * intraday, crypto (``*.CC``) — Binance PUBLIC klines, paginated
      full history, into the same disposable cache with provenance.
      RESEARCH DATA ONLY: the execution venue remains Kraken and every
      cost resolves against the registry's Kraken schedule; a Binance
      close is a price observation, never a fee assumption.
    * intraday, everything else — EODHD's intraday endpoint (the
      ALL-IN-ONE plan purchased 2026-09-17; the 403 of 2026-09-01,
      addendum 161, measured 200 on LSE 5m / US 1m / FOREX 1h the same
      day). This was the ONE place that changed when the plan landed:
      1h is native; 15m is resampled from native 5m; 4h/8h from 1h as
      before. Non-US intraday history starts October 2020 at the vendor.
    """
    if interval not in INTERVALS:
        raise MarketDataMisuse(
            f"interval {interval!r} not in {INTERVALS}")
    if interval == "1d":
        return get_daily(spec, fetched_on=fetched_on, refresh=refresh,
                         observed_at=observed_at)

    symbol = (spec.get("symbol") or "").strip()
    if not symbol.upper().endswith(".CC"):
        return _eodhd_intraday(symbol, interval, fetched_on=fetched_on,
                               refresh=refresh, observed_at=observed_at)

    if interval in _RESAMPLE_FROM_1H:
        hourly = get_bars(spec, interval="1h", fetched_on=fetched_on,
                          refresh=refresh, observed_at=observed_at)
        return _clock_cut_hours(symbol, hourly, interval)

    safe = symbol.replace("/", "-").replace(".", "_")
    path = CACHE / f"{safe}_{interval}.csv"
    if path.exists() and not refresh:
        try:
            return _read_cached(
                path, lambda rows: [(r["date"], float(r["value"])) for r in rows])
        except CachePairMismatch:          # CL-351: a mixed pair is a MISS
            pass

    import time as _time
    import urllib.request
    from datetime import datetime, timezone
    base = symbol.replace("-USD.CC", "USDT")
    # Index 6 is the vendor's own **"Close time"** (Binance Spot REST,
    # Klines/Candlestick Data). Index 0 is **"Open time"**. Before L04 this
    # loop read 0 and 4 and DISCARDED 6 - the vendor states when the bar
    # closed and the estate threw it away, which is why 452 of 538 cached
    # Binance files held a bar that had not closed when written.
    series, closes, start = [], [], 0
    ohlcv: list = []
    while True:
        url = ("https://api.binance.com/api/v3/klines?symbol="
               f"{base}&interval={_BINANCE_NATIVE[interval]}"
               f"&startTime={start}&limit=1000")
        req = urllib.request.Request(
            url, headers={"User-Agent": "apex-data-layer"})
        with urllib.request.urlopen(req, timeout=30) as r:
            batch = json.loads(r.read())
        if not isinstance(batch, list) or not batch:
            break
        for b in batch:
            ts = datetime.fromtimestamp(
                b[0] / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")
            series.append((ts, float(b[4])))
            closes.append(float(b[6]) / 1000.0 if len(b) > 6 else None)
            # F03 (CL-39, ruled 2026-10-12, "yes": keep the four fields we
            # threw away). Indices 1-3 and 5 are open, high, low and volume.
            ohlcv.append((ts, b[1], b[2], b[3], b[4], b[5]))
        if len(batch) < 1000:
            break
        start = batch[-1][0] + 1
        _time.sleep(0.12)
    if not series:
        raise IntradayUnavailable(
            f"{symbol}: no {interval} bars from the public source "
            f"(pair {base} may not be listed)")
    sidecar = {
        "symbol": symbol, "vendor": "binance-public-klines",
        "interval": interval, "fetched_on": fetched_on,
        "bars": len(series), "first": series[0][0],
        "last": series[-1][0],
        "note": "disposable cache of an API fetch (addendum 132); "
                "RESEARCH data only — execution venue and costs stay "
                "on the registry's Kraken schedule",
    }
    completeness = _completeness_sidecar(
        series, symbol=symbol, interval=interval, observed_at=observed_at,
        source="binance-public-klines", vendor_close_times=closes,
        data_venue="binance")              # F281 / CL-1154: the bars' origin
    sidecar.update(completeness)
    # F43 / CL-83: the companion holds the SAME klines from the SAME fetch,
    # so it carries the same declaration rather than none.
    _write_companion(symbol, interval, ohlcv, fetched_on=fetched_on,
                     completeness=completeness)
    _publish(path, "date,value\n" + "\n".join(f"{d},{v}" for d, v in series),
             sidecar)
    return series


def to_weekly(daily: list, *, drop_partial_week: bool = False) -> list:
    """Last close of each ISO week — a local resample, not a fetch.

    **THE FINAL WEEK MAY BE PARTIAL** (CL-62's mechanism at a third grain,
    named by neither fault row): a series whose newest bar is a Wednesday
    yields a "weekly close" built from three days. Measured 2026-10-05,
    **139 of 1,059** cached daily series would do so today.

    The default is UNCHANGED and deliberately so — this function has no
    caller outside its own module, so the defect is latent, and changing a
    default to fix a latent defect would move a verdict nobody asked to
    move. `drop_partial_week=True` is the honest resample; a caller that
    wants it asks for it, and `partial_final_week` below answers the
    question without committing to either.
    """
    out, current_week, last = [], None, None
    for d, v in daily:
        wk = date.fromisoformat(d).isocalendar()[:2]
        if current_week is not None and wk != current_week:
            out.append(last)
        current_week, last = wk, (d, v)
    if last and not (drop_partial_week and partial_final_week(daily)):
        out.append(last)
    return out


def partial_final_week(daily: list) -> bool:
    """Is the last ISO week of this series unfinished at its own last bar?

    True when the newest bar is not an ISO Sunday — the week it belongs to
    has days still to come. Asks the series alone and reads no clock.
    """
    if not daily:
        return False
    return date.fromisoformat(daily[-1][0]).isocalendar()[2] < 7
