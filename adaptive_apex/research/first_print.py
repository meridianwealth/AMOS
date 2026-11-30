"""The strict as-of leg of the point-in-time replay: which window bars the
estate saw as FIRST printed, and the series as published when the window's
last bar first printed, where that series can be rebuilt.

F199 / CL-972, RULED as R-CL972-1 by Hussain, *"yes to each"* (ledger
addendum 1445, 277796f9): (i) the leg is built as (a′), RECORD-ONLY, gating
nothing; (ii) ledger note 905f4bc5 decision 3's expectation is corrected:
the verdict-change share is measurable only for daily bars published after
`series.kept_blocks` reaches the running release. The design, its graded
sources and the gate this code reproduces are
`research/R-CL972-1-strict-asof-ask.md` (steps 1 to 4) and
`scripts/mc_cl972_first_print_leg_r2.py` (GREEN 20 of 20 on both seeds,
3038b726). The build note is `research/R-F199-pit-replay-proofs.md` Part 9.

THE GAP (R3). The replay reads TODAY's file, and the vendor overwrites
history (corrections, dividend back-adjustment, respans), so nothing said
whether a replayed bar's value is the one first published, and no replay on
a first-printed series existed.

WHAT THIS DOES. `classify` reads each window bar against the cache file's
vintage ledger, up to the vintage the judge was served:

* PRE_LEDGER  the bar was in the ledger's first row and seen more than
              `LAG_DAYS` after its own date: its first print was never seen;
* SEEN_LATE   the bar first reached a later row more than `LAG_DAYS` after
              its own date (a backfill): it is NOT a first print (the run-1
              defect of the note's section 1);
* FIRST_PRINT seen within `LAG_DAYS` and its year never restated since;
* RESTATED_KEPT  its year restated since, and every restatement kept it
              (`kept_blocks`), so its first print can be rebuilt;
* RESTATED_LOST  its year restated since and NOT kept: the value is gone.

Where every window bar is FIRST_PRINT or RESTATED_KEPT, `rebuild` puts the
kept years back into the served text, walking back over each later row and
truncating to that row's own `old_first`..`old_last` (the rule the gate
found `kept_blocks` does not state, pinned by its P3), and `reading` returns
the ratio of each consumed bar's as-of value to its served value. Otherwise
the leg is UNKNOWN and carries the counts and never a figure.

THE AS-OF VINTAGE, STATED. The rebuilt series is the file as published when
the window's LAST bar first printed: the series a decision at the window's
end could have read. It is not "each bar as known on its own date" (the
note's reading (B)): a bar restated between its own print and that vintage
carries the vintage's value. Development bars are part of that vintage, so a
later restatement of a development year that kept nothing also makes the leg
UNKNOWN.

WHAT IT DOES NOT CLAIM. `LAG_DAYS` = 7 is CHOSEN A PRIORI (R-CL972-1 step 1,
run 2; sensitivity 3 and 14 recorded there) and shapes a record field only.
The as-of series reuses the reader's own per-bar transform (the on-read split
or seam adjustment) by ratio, so a transform the as-of data would have
decided differently is not re-decided. Only a file with one `value` column
is read; any other is UNKNOWN with its reason.

Never raises: a failure is the reading's state.
"""
from __future__ import annotations

import datetime as _dt
import pathlib
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence

#: Chosen a priori, R-CL972-1 step 1 (run 2): a bar seen more than this many
#: calendar days after its own date is not a first print we witnessed.
LAG_DAYS = 7
LAG_BASIS = ("chosen a priori, research/R-CL972-1-strict-asof-ask.md step 1 run 2 "
             "(sensitivity 3 and 14 days recorded there); shapes a record field only")
RESTATING = ("CORRECTED", "BACK_ADJUSTED", "RESPANNED")
CLASSES = ("FIRST_PRINT", "RESTATED_KEPT", "RESTATED_LOST", "SEEN_LATE", "PRE_LEDGER")
REBUILDABLE = ("FIRST_PRINT", "RESTATED_KEPT")
COMPLETE, UNKNOWN = "COMPLETE", "UNKNOWN"
VALUE_COLUMN = "value"
AS_OF = ("the file as published when the window's last bar first printed; development bars "
         "as in that vintage; not each bar as known on its own date")


def _day(s) -> Optional[_dt.date]:
    try:
        return _dt.date.fromisoformat(str(s)[:10])
    except (TypeError, ValueError):
        return None


def _seen(row: Mapping) -> Optional[_dt.date]:
    return _day(row.get("observed_at") or row.get("fetched_on"))


def classify(window_dates: Sequence[str], rows: Sequence[Mapping],
             lag_days: int = LAG_DAYS) -> List[str]:
    """One class per window bar, against vintage rows oldest first (the
    served vintage last). The gate's reference `classify`, read on the date
    part of each stamp and on the row's observation time."""
    out = []
    for stamp in window_dates:
        d = str(stamp)[:10]
        i = next((k for k, r in enumerate(rows)
                  if str(r.get("first") or "")[:10] <= d <= str(r.get("last") or "")[:10]), None)
        seen, bar = (_seen(rows[i]) if i is not None else None), _day(d)
        if i is None or seen is None or bar is None:
            out.append("SEEN_LATE")
            continue
        if (seen - bar).days > lag_days:
            out.append("PRE_LEDGER" if i == 0 else "SEEN_LATE")
            continue
        y, cls = d[:4], "FIRST_PRINT"
        for r in rows[i + 1:]:
            ch = r.get("change") or {}
            if ch.get("kind") not in RESTATING:
                continue
            if ch.get("kind") == "RESPANNED" or y in (ch.get("changed_years") or []):
                if y in ((r.get("kept") or {}).get("years") or []):
                    cls = "RESTATED_KEPT"
                else:
                    cls = "RESTATED_LOST"
                    break
        out.append(cls)
    return out


def rebuild(current_text: str, rows: Sequence[Mapping], k: int, folder) -> Optional[List[str]]:
    """The body lines as published at row `k`, from the text of the LAST row:
    walking back over each later row, its kept years put back and the body
    truncated to that row's own old span. None where a restating row kept
    nothing (that vintage cannot be rebuilt). The gate's reference `rebuild`."""
    from adaptive_apex.series import fingerprint as _fp
    body = _fp.csv_body_lines(current_text)
    for r in reversed(list(rows[k + 1:])):
        ch = r.get("change") or {}
        old_last, old_first = ch.get("old_last"), ch.get("old_first")
        if ch.get("kind") in RESTATING:
            kept = r.get("kept") or {}
            if not kept.get("file"):
                return None
            years = set(kept.get("years") or [])
            lines = _fp.csv_body_lines(
                (pathlib.Path(folder) / kept["file"]).read_text(encoding="utf-8"))
            body = [ln for ln in body if ln[:4] not in years] + lines
            body.sort(key=lambda ln: ln[:10])
        body = [ln for ln in body if (old_last is None or ln[:10] <= old_last)
                and (old_first is None or ln[:10] >= old_first)]
    return body


def served_rows(rows: Sequence[Mapping], digest: Optional[str]) -> Optional[list]:
    """The ledger up to and including the LAST row carrying the served
    digest: later publishes are not what the judge read. None where no row
    carries it."""
    if not digest:
        return None
    last = None
    for i, r in enumerate(rows):
        if r.get("digest") == digest:
            last = i
    return None if last is None else list(rows[:last + 1])


@dataclass
class Reading:
    """`record` goes onto the replay block; `ratios` (date -> as-of value /
    served value, for every consumed bar through the window's end) is for the
    as-of replay only and is never recorded."""
    record: dict
    ratios: Optional[Dict[str, float]] = field(default=None, repr=False)


def _unknown(rec: dict, reason: str) -> Reading:
    rec.update(state=UNKNOWN, reason=reason)
    return Reading(rec)


def _values(lines: Sequence[str]) -> Dict[str, float]:
    out = {}
    for ln in lines:
        parts = ln.split(",")
        if len(parts) >= 2:
            try:
                out[parts[0]] = float(parts[1])
            except ValueError:
                continue
    return out


def reading(path, *, served_digest: Optional[str], window_dates: Sequence[str],
            consumed_dates: Sequence[str], lag_days: int = LAG_DAYS) -> Reading:
    """The first-print reading of one replayed window.

    `path` is the cache file the judge was served (its vintage ledger and
    kept files sit beside it, `market_data.vintage_path`); `served_digest`
    the digest of the vintage served (the judged row's `data.source`);
    `window_dates` the replayed window's bar stamps; `consumed_dates` every
    stamp of the consumed series through the window's end."""
    rec = {"decides": False, "lag_days": lag_days, "lag_basis": LAG_BASIS,
           "vintage_meaning": AS_OF, "counts": {c: 0 for c in CLASSES}, "window_bars": len(window_dates)}
    try:
        from adaptive_apex.data_vendors import market_data as _md
        from adaptive_apex.series import fingerprint as _fp
        p = pathlib.Path(path) if path else None
        if p is None:
            return _unknown(rec, "the data layer served no cache file for this series, so it has "
                                 "no vintage ledger to read")
        rec["file"] = p.name
        all_rows = _md.read_vintages(p)
        rec["kept_rows"] = sum(1 for r in all_rows if (r.get("kept") or {}).get("file"))
        firsts = [str(r.get("observed_at") or "")[:10] for r in all_rows
                  if (r.get("kept") or {}).get("file")]
        rec["first_kept_on"] = min(firsts) if firsts else None
        if not all_rows:
            rec["counts"]["PRE_LEDGER"] = len(window_dates)
            return _unknown(rec, "the file has no vintage ledger: no bar's first print was recorded")
        rows = served_rows(all_rows, served_digest)
        if rows is None:
            return _unknown(rec, f"the served vintage {served_digest!r} is not on the file's ledger, "
                                 "so the history before it cannot be placed")
        classes = classify(window_dates, rows, lag_days)
        for c in classes:
            rec["counts"][c] += 1
        if not window_dates:
            return _unknown(rec, "the window has no bars")
        if any(c not in REBUILDABLE for c in classes):
            gone = {c: n for c, n in rec["counts"].items() if c not in REBUILDABLE and n}
            return _unknown(rec, f"{sum(gone.values())} of {len(classes)} window bars have no "
                                 f"first print on record ({gone}); no as-of figure is made")
        text = p.read_text(encoding="utf-8")
        header = [h.strip().lower() for h in text.replace("\r\n", "\n").split("\n", 1)[0].split(",")]
        if len(header) != 2 or header[1] != VALUE_COLUMN:
            return _unknown(rec, f"the file's columns {header} are not date,{VALUE_COLUMN}: which "
                                 "field the series read is not known here")
        if _fp.fingerprint_text(text).digest != served_digest:
            return _unknown(rec, "the file has been republished since the judge was served it; the "
                                 "served text is not on disk to rebuild from")
        last_d = str(window_dates[-1])[:10]
        k = next(i for i, r in enumerate(rows) if str(r.get("last") or "")[:10] >= last_d)
        rec["as_of_vintage"] = rows[k].get("digest")
        rec["as_of_observed"] = str(rows[k].get("observed_at") or "")[:10] or None
        body = rebuild(text, rows, k, _md.vintage_path(p).parent)
        if body is None:
            return _unknown(rec, "a later publish restated history and kept nothing, so the vintage "
                                 "the window's decisions read cannot be rebuilt")
        then, now = _values(body), _values(_fp.csv_body_lines(text))
        ratios, missing = {}, 0
        for d in consumed_dates:
            a, b = then.get(str(d)), now.get(str(d))
            if a is None or b is None or b == 0:
                missing += 1
                continue
            ratios[str(d)] = a / b
        if missing:
            return _unknown(rec, f"{missing} consumed bars are not in the rebuilt vintage or the "
                                 "served file, so the as-of series cannot be formed")
        rec["bars_differing"] = sum(1 for v in ratios.values() if v != 1.0)
        rec.update(state=COMPLETE, reason=None)
        return Reading(rec, ratios)
    except Exception as exc:                            # noqa: BLE001 - a record never stops a judgement
        rec.update(state="error", reason=f"{type(exc).__name__}: {exc}"[:400])
        return Reading(rec)


def as_of_series(series: Sequence, ratios: Mapping[str, float]) -> list:
    """The consumed series through the window's end with each value scaled by
    its as-of ratio (the reader's own per-bar transform kept, as stated)."""
    out = []
    for bar in series:
        d = str(bar[0])
        if d not in ratios:
            raise KeyError(f"no as-of ratio for {d}")
        out.append((bar[0], bar[1] * ratios[d]) + tuple(bar[2:]))
    return out
