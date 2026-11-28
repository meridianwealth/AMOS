r"""The relook of a cell parked on a cost abstain (`G23 CP-RELOOK`, CL-802).

**What this closes.** `research/cost_abstain.py` says of itself: *"Parking a
cell and re-judging it when the cost becomes measured is `G23 CP-RELOOK`,
which is a separate row with its own eight pins."* Until this module, a cell
whose edge sat INSIDE its own cost band (R6 NOT SURE) was marked done and
waited for its base's data to move `reask_min_new_bars` (21) bars, however
soon its cost was measured again. A park was final until the data moved.

**What it does.** The loop records each park's cost basis here (the cost
block's `measured_on`, the band and the edge). On a later sweep, a parked base
is re-asked ONCE, before the 21-bar floor, when its instrument's cost carries a
strictly LATER measurement than the one the park was judged on. That is the
whole mechanism; the cost door then runs again in full, so a measured RISE
fails the cell as readily as a fall passes it.

THE EIGHT PINS (ledger addendum 381, item 31; Hussain's ruling, addendum 379),
and where each one is held:

  1. once per RESOLVED re-judgement, never twice. A `looked` row SPENDS the
     park's one look the moment the relook cell RUNS; only an explicit
     `inconclusive` row (the relook parked NOT SURE again, on the same
     measurement) gives it back. A crash between the two therefore reads as
     spent: the failure mode is a relook too few, never one too many.
  2. an inconclusive look leaves the cell parked and the budget intact: the
     `inconclusive` row; the next strictly later measurement may look again.
  3. the trigger is a MEASUREMENT, not a revision: `relook_due` compares the
     venue block's `measured_on` dates only. The loop sets `cost_measured_on`
     only where the block supports a band (`band_from_block`, which needs a
     venue measurement with a width), so a `class_interim` figure or a
     re-derived estimator can never trigger a relook.
  4. it must UN-PASS on a measured cost INCREASE: the relook re-runs the
     whole cost door and the toll gate at the new cost, so a rise FAILS.
     Un-passing a cell that already PASSED the cost door is not a relook (it
     was never parked); that is `scripts/counterfactual_cost_rejudge.py`'s
     job, re-run at each row's own cost. Not duplicated here.
  5. parked means inside the band, not merely refused: only the
     `cost_verdict(...).not_sure` branch writes a `parked` row. A toll-gate
     refusal, and `_fold_select`'s abstain on a fold's training span, are not
     parks.
  6. a re-resolved prediction keeps its ORIGINAL sweep baseline, or leaves
     the skill measure: a relook cell registers NO prediction, so it leaves
     the skill measure.
  7. a relook pass increments a RELOOK counter, never the family's allocator
     arm: `hunt_allocation.fold_arms` counts a relook row under
     `relook_looks` / `relook_finds`, never `looks` / `finds`.
  8. the relook row carries a distinct outcome KIND: every progress row of a
     relook cell carries `"kind": "relook"`, and its cell key carries
     `|relook-` (`relook_cell_key`).

**The key keeps the data date LAST.** The continuous re-ask gate reads the
last `|` token of a done key as the date it was asked on. A relook key is
`<base>|relook-<park data date>~<measured_on>|<data date>`, so that token is
still a bar date and the relook counts as an ask at that date. (A suffix AFTER
the date is how CL-838 blocks a re-judged base forever; this key avoids it.)

**Trials.** A relook is a second look at a window and COUNTS as a trial
(White 2000; Harvey, Liu & Zhu 2016; `CostVerdict.counts_as_trial`). Group-
sequential designs (Pocock 1977; O'Brien & Fleming 1979) argue repeated looks
are legitimate when planned and bounded; their looks see NEW data, while a
relook re-prices the SAME window, which is why the budget is ONE resolved look
(addendum 380's arm 3: 1.44x inflation at one extra look). Research note:
`research/R-CL802-cost-relook.md`.

Pure: rows in, answers out. The store's path and every date are the caller's.
"""
from __future__ import annotations

from typing import Iterable, Mapping, Optional

#: The store, beside the loop's other state (`data/loop_state/`).
RELOOK_BASENAME = "bg_cost_relook.jsonl"

PARKED = "parked"
LOOKED = "looked"
INCONCLUSIVE = "inconclusive"

#: The progress-row KIND of every row a relook cell writes (pin 8).
PROGRESS_KIND = "relook"

#: The token that marks a relook cell key.
KEY_TOKEN = "relook-"

RULING = ("G23 CP-RELOOK: Hussain, ledger addendum 379; eight pins, addendum "
          "381 item 31; CL-802")


def park_id(instrument: str, interval: str, effect: str,
            park_data_date: str) -> str:
    """One park: an (instrument, interval, effect) parked at a data date."""
    return f"{instrument}|{interval}|{effect}|{park_data_date}"


def parked_row(*, instrument: str, interval: str, effect: str, family: str,
               cell: str, park_data_date: str, edge_bps: float, band,
               measured_on: str, source: str, parked_on: str) -> dict:
    """The row a FIRST park writes: the park's cost basis, so a relook can
    tell a later measurement from the one this park was judged on."""
    if not measured_on:
        raise ValueError(
            "a park needs the measurement it was judged on (measured_on): "
            "without it no later measurement can be told apart (pin 3)")
    return {
        "kind": PARKED,
        "park_id": park_id(instrument, interval, effect, park_data_date),
        "instrument": instrument, "interval": interval, "effect": effect,
        "family": family, "cell": cell, "park_data_date": park_data_date,
        "edge_bps": float(edge_bps),
        "band_lo_bps": float(band.best_case_bps),
        "band_hi_bps": float(band.bound_bps),
        "point_bps": float(band.point_bps),
        "width_bps": (None if getattr(band, "width_bps", None) is None
                      else float(band.width_bps)),
        "measured_on": str(measured_on), "source": source,
        "parked_on": parked_on, "ruling": RULING,
    }


def looked_row(*, entry: Mapping, cell: str, measured_on: str,
               looked_on: str) -> dict:
    """Written when the relook cell RUNS: it spends the park's one look
    until an `inconclusive` row on the same measurement gives it back."""
    return {"kind": LOOKED, "park_id": entry["park_id"], "cell": cell,
            "measured_on": str(measured_on), "looked_on": looked_on}


def inconclusive_row(*, entry: Mapping, cell: str, measured_on: str,
                     edge_bps: float, band) -> dict:
    """Written when the relook parks NOT SURE again: the look is given back
    (pin 2), and the next strictly later measurement may look again."""
    return {"kind": INCONCLUSIVE, "park_id": entry["park_id"], "cell": cell,
            "measured_on": str(measured_on), "edge_bps": float(edge_bps),
            "band_lo_bps": float(band.best_case_bps),
            "band_hi_bps": float(band.bound_bps)}


def open_relooks(rows: Iterable[Mapping]) -> dict:
    """{(instrument, interval, effect): entry} for every park whose one look
    is not yet spent. The NEWEST park per key governs (a base parked again
    on a later data date supersedes its older park, which is then closed).

    An entry is the parked row plus `last_measured_on`, the newest
    measurement the park was judged or looked at: a relook needs one strictly
    later than that (pin 3)."""
    parks: dict = {}
    looked: dict = {}
    given_back: dict = {}
    for r in rows:
        k = r.get("kind")
        pid = r.get("park_id")
        if not pid:
            continue
        if k == PARKED:
            key = (r.get("instrument"), r.get("interval") or "1d",
                   r.get("effect"))
            old = parks.get(key)
            if old is None or str(r.get("park_data_date", "")) >= str(
                    old.get("park_data_date", "")):
                parks[key] = dict(r)
        elif k == LOOKED:
            looked.setdefault(pid, []).append(str(r.get("measured_on", "")))
        elif k == INCONCLUSIVE:
            given_back.setdefault(pid, []).append(
                str(r.get("measured_on", "")))
    out: dict = {}
    for key, p in parks.items():
        pid = p["park_id"]
        backs = list(given_back.get(pid, ()))
        spent = False
        for m in looked.get(pid, ()):
            if m in backs:
                backs.remove(m)          # this look was inconclusive
            else:
                spent = True             # a look with no give-back: resolved
                break
        if spent:
            continue
        p["last_measured_on"] = max(
            [str(p.get("measured_on", ""))] + list(looked.get(pid, ())))
        out[key] = p
    return out


def relook_due(entry: Optional[Mapping], measured_on_now: Optional[str], *,
               last_asked_date: Optional[str] = None) -> bool:
    """Is this park's one look due now? Pure.

    Due iff ALL hold:
      * there is an open park (`entry`);
      * the instrument's cost NOW carries a band from a measurement
        (`measured_on_now`, set by the loop only for a venue measurement
        with a width), and it is strictly LATER than every measurement the
        park was judged or looked at (pin 3) — the same date is a re-read,
        not new information;
      * the base has not been asked since the park (`last_asked_date`, the
        newest date the continuous gate already holds for this base). A
        base re-asked on new data has had its answer at the then-current
        cost; looking again at the park's window would be a stale look.
    """
    if not entry or not measured_on_now:
        return False
    if str(measured_on_now) <= str(entry.get("last_measured_on")
                                   or entry.get("measured_on") or ""):
        return False
    if (last_asked_date is not None
            and str(last_asked_date) > str(entry.get("park_data_date", ""))):
        return False
    return True


def relook_cell_key(base: str, entry: Mapping, measured_on_now: str,
                    data_date: Optional[str] = None) -> str:
    """The relook's own cell key, the data date LAST (see the module note).

    `base` is `SYM|effect` or `SYM|effect|@iv`; `data_date` is given in
    continuous mode, where every asked key ends in its date."""
    tok = f"{KEY_TOKEN}{entry['park_data_date']}~{measured_on_now}"
    return f"{base}|{tok}" + (f"|{data_date}" if data_date else "")


def is_relook_cell(cell: str) -> bool:
    """A relook cell key: one of its `|` parts begins with `relook-`."""
    return any(p.startswith(KEY_TOKEN) for p in str(cell or "").split("|")[1:])


def is_relook_row(row: Mapping) -> bool:
    """A progress row a relook cell wrote (its KIND, or its key)."""
    return (row.get("kind") == PROGRESS_KIND
            or is_relook_cell(str(row.get("cell", ""))))
