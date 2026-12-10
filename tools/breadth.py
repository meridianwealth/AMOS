"""Breadth and theme coverage — the one command over F13's two modules.

    py -3.14 tools/breadth.py coverage                 # the theme map, live permissions
    py -3.14 tools/breadth.py check                    # EFFECTS against the admission register
    py -3.14 tools/breadth.py admit FAMILY             # R2's two conjuncts for one family
    py -3.14 tools/breadth.py record --as-of 2026-10-13 [--write]
                                                       # R5's yearly record + never-fall
    py -3.14 tools/breadth.py record --as-of D --write --scheduled
                                                       # the nightly's take (F77): only when due
    py -3.14 tools/breadth.py record --as-of D --write --off-schedule
                                                       # an extra record, never a baseline

`record` measures the book the loop actually HUNTS — the `EFFECTS` families the
theme plan lets run — on CL-18's five reference series at the ruled 3,300 bars,
gross of cost, with each figure's block-bootstrap sd; and reads R5's never-fall
on the act between the previous record's membership and today's, PAIRED on
today's window (`breadth_admission.never_fall`, reading R-F13-2 with D8's
floor). `--write` adds a dated, write-once record under `artifacts/breadth/`;
an existing record for the date is never overwritten. `due` says whether a
record exists within the 365 days before `--as-of` — the date is a parameter,
never the clock.

LIMITS, STATED: a family that is not price-computable on a reference series
(the F04 families read auxiliary feeds or rank a cross-section) is listed as
UNMEASURED there, never dropped silently.

F77 / CL-248 (2026-10-14) — the record is now taken ON SCHEDULE by the nightly
(`adaptive_apex/health/breadth_schedule.py`, the one definition of "due":
yearly, anchored to the first record), and four things it lacked:

  * POINT IN TIME. A record reads only bars dated BEFORE its `as_of`, and says
    where each series ended (`data_through`). Measured 2026-10-14: the first
    record, taken at 12:17 on 2026-10-13, did NOT reproduce a day later on
    three of five series (EURUSD effective rank 4.0588 against 4.0587, XAUUSD
    3.8302 against 3.8282), because a 2026-10-13 bar landed in the cache after
    it was taken; cut strictly before its date, the re-run reproduces it
    EXACTLY on all five. The record's own day is not yet a settled vintage
    (Croushore & Stark, J. Econometrics 2001: a result depends on the data
    vintage it was computed on).
  * WRITE-ONCE, EXCLUSIVELY, NEVER BACKWARDS. Created with an exclusive open,
    so a manual run and the nightly on one day make one record; refused when a
    record dated after `as_of` exists.
  * DUE OR SAID SO. `--write` refuses a record when none is due; `--off-schedule`
    writes one anyway, marked `scheduled: false`. An off-schedule record is
    NEVER the next record's `previous`: never-fall compares scheduled records
    only, a year apart. Measured in `scripts/mc_f77_breadth_schedule.py`: with
    a record a month as the baseline, a decline of 0.30 a year — three times
    R5's 0.10 floor — reads FALL on a small share of comparisons, because each
    step sits inside the floor.
  * MISSED PERIODS. A record taken after a period passed with none names the
    lapsed periods (`missed_periods`).
  * STALE SERIES. Every record names the reference series that end more than
    STALE_DAYS before it (`stale_series`), and a SCHEDULED take refuses to
    write when any does — the nightly then reads ERROR, then RED, naming them.
    Which file the reader prefers is R-A1's and F24's, not this tool's.

CL-259 (2026-10-15) — WHICH FILE, and it is now the resolver's. The reader
preferred each series' one-off `_ohlcv` file whenever it existed, a file no
loop refreshes, so the first record read AMD six weeks stale with nothing
saying which file it stood on. The reader (`scripts/mc_family_collinearity.
_cached_series`) now goes through `adaptive_apex/series/adjusted_source.py`:
the NEWEST source whose own record says it is adjusted, never a raw one while
an adjusted one exists, and the record carries `series_source` per label —
the file chosen, the files superseded, each file's last bar and the vintage
it was fetched on — so a record is reproducible from the file it names rather
than from whichever file wins on the day it is re-read.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import breadth_admission as ba  # noqa: E402
from adaptive_apex.research import theme_coverage as tc  # noqa: E402

RECORD_DIR = os.path.join(REPO, "artifacts", "breadth")
#: CL-18's reference series — the ones its own figures were measured on, read
#: from F24's gate so the two never diverge.
SEED = 20261013


def _effects():
    from scripts.loop_background import EFFECTS
    return [f for _e, f in EFFECTS]


def _plan():
    from adaptive_apex.research import theme_variants as tv
    return tv.load(REPO)


def paused_as_of(as_of: str) -> dict:
    """The families the hunt pauses on data day `as_of`, with the hunt's reason (CL-662), read from the pause's one
    owner through `rule_programme.hunt_holds` (the pause only: the theme map and the admission book read EFFECTS,
    not the programme's wiring). Never the clock: the day is passed in."""
    from adaptive_apex.research import rule_programme as rp
    return rp.hunt_holds(rp.load(REPO), as_of, root=REPO, wiring=False)


def _parked(as_of: str) -> dict:
    """F142 / CL-1345: the families that have only parked since they last progressed, as of data day `as_of`, each
    with that day. Replaces `parked_families` here, which saw AUX_FEED alone and only on the store's newest day."""
    return tc.history_parked(REPO, as_of=as_of)


def cmd_coverage(a) -> int:
    perm = tc.permissions_from(REPO)
    cov = tc.coverage(perm, _effects(), _plan(), _parked(a.as_of), paused=paused_as_of(a.as_of))
    print(f"THEME COVERAGE ({tc.COVERAGE_VERSION}, vocabulary "
          f"{tc.sfm.THEME_VOCABULARY_VERSION}; hunt pause read as of {a.as_of})")
    print(f"  permitted instruments {sorted(perm.instruments)}; signed "
          f"{list(perm.signed_classes)}; gate refuses {list(perm.gate_prohibited)}")
    print(f"  data held {sorted(perm.data)}; cross-section "
          f"{perm.cross_section_width}; {tc.FLOOR_BASIS}")
    for line in tc.summary_lines(cov):
        print("  " + line)
    return 0


def cmd_check(_a) -> int:
    gap = ba.unadmitted(_effects(), ba.load_admissions(REPO))
    print(json.dumps(gap, indent=1))
    return 0 if not (gap["unadmitted"] or gap["stale"]) else 1


def _scope_bound():
    from adaptive_apex.research import family_scope as fs
    return frozenset(fs.F04_FAMILIES)


def _reference_streams(families, before=None, through=None, source=None):
    """Each reference series' streams. `before`: keep only bars dated strictly
    before this ISO date (a record's point in time); `through`, when a dict,
    receives each series' last kept bar date; `source`, when a dict, receives
    each series' source record — which cached file it stood on, which it
    superseded, and each file's last bar and vintage (CL-259), so the record
    can be reproduced from the file it NAMES."""
    import scripts.run_specifications as rs
    import scripts.mc_family_collinearity as mfc
    from adaptive_apex.research import family_scope as fs
    out = {}
    for label, stem in sorted(mfc.CL18_STEMS.items()):
        cache = os.path.join(REPO, "data", "cache")
        series = mfc._cached_series(stem, cache)
        if source is not None:
            source[label] = mfc._cached_source(stem, cache).as_record()
        if before is not None:
            series = [r for r in series if str(r[0])[:10] < before]
        if through is not None:
            through[label] = str(series[-1][0])[:10] if series else None
        st, unmeasured = {}, {}
        for f in families:
            # CL-473 (2026-11-02): the swing families are scope-bound by class
            # and interval only and read closes, so their scope is ASKED per
            # reference series instead of being refused on all of them; every
            # other scope-bound family keeps the blanket (it reads a feed the
            # reference run does not register).
            if f in fs.SWING_FAMILIES:
                sym = stem.replace("_", ".", 1) if stem.count("_") == 1 else stem
                sc = fs.ScopeContext(root=str(REPO), pass_equities=(), aux={},
                                     vix={}).decide(f, sym, "1d", "")
                if not sc.applies:
                    unmeasured[f] = f"out of scope (research/family_scope): {sc.reason}"
                    continue
            elif f in _scope_bound():
                unmeasured[f] = ("scope-bound (research/family_scope): run only "
                                 "where its mechanism and data apply, never on a "
                                 "reference series it is out of scope for")
                continue
            try:
                _g, cand = rs.GRIDS[f]
                st[f] = rs.single_returns({stem: series}, f, cand, 0.0)
            except Exception as exc:                    # noqa: BLE001
                unmeasured[f] = f"{type(exc).__name__}: {exc}"[:160]
        out[label] = (st, unmeasured)
    return out


def _hunted_book(paused=None):
    """EFFECTS the theme plan runs, less any family the hunt pauses (CL-662) when `paused` is given. R5's yearly
    record (`measure_record`) calls it with no pause, so its population stays exactly as ruled (addendum 533 R5;
    route (a), 2026-11-11): a paused family leaving the record could read as a never-fall FALL."""
    plan = _plan()
    return [f for f in _effects() if plan.allowed(f).allowed and f not in (paused or {})]


def cmd_admit(a) -> int:
    from adaptive_apex.research import trial_registry as tr
    fam = a.family
    book = [f for f in _hunted_book(paused=paused_as_of(a.as_of)) if f != fam]
    deltas, notes = [], {}
    for label, (st, um) in _reference_streams(book + [fam]).items():
        if fam not in st:
            notes[label] = um.get(fam, "not computable")
            continue
        try:
            deltas.append(ba.instrument_delta(
                label, {k: v for k, v in st.items() if k != fam}, fam, st[fam]))
        except ba.BreadthMisuse as exc:
            notes[label] = str(exc)
    looks = ba.family_looks(tr.read(os.path.join(REPO, "data", "trials", "kc4_pool.jsonl")), fam)
    # CL-246: read weekly — the leg reads only looks dated before `as_of`'s weekly mark
    verdict = ba.assess(fam, deltas, ba.screen_leg(looks, family=fam, as_of=a.as_of))
    out = verdict.as_dict()
    out["unmeasured_instruments"] = notes
    print(json.dumps(out, indent=1))
    return 0


def _newest_before(as_of):
    """The newest SCHEDULED record dated before `as_of` — the never-fall
    baseline. An off-schedule record (`scheduled: false`) is never one: a
    baseline a month old turns a yearly decline into steps inside the floor
    (F77). A record without the field predates it and was scheduled (the
    first record, 2026-10-13). R-F77-3, RATIFIED (addendum 715) with the
    wording its break test forced: an off-schedule record is read against
    the newest SCHEDULED record, and its AMBER is an INTERIM reading; the
    year's reading is the next scheduled record's."""
    try:
        names = sorted(n for n in os.listdir(RECORD_DIR)
                       if n.startswith("breadth_") and n.endswith(".json"))
    except OSError:
        return None
    for n in reversed([n for n in names if n[8:18] < as_of]):
        with open(os.path.join(RECORD_DIR, n), encoding="utf-8") as fh:
            rec = json.load(fh)
        if rec.get("scheduled", True):
            return rec
    return None


#: The families the loop hunted before R3's cap was read (F04, 2026-10-13):
#: the pre-F04 EFFECTS. The FIRST record measures the cap's act against them
#: and records it as R3's price (reading R-F13-7: R3 and R5 were ratified in
#: one act, so R5's baseline is the post-cap book and the cap cannot breach it).
PRE_CAP = ("ts_momentum", "stretch_reversion", "seasonality", "rsi_reversion",
           "breakout", "ma_cross", "ma_crossover", "stoch_rsi",
           "bollinger_squeeze", "macd", "hull_ma", "log_corridor", "vcp",
           "divergence", "dead_cat", "martingale_dca")


def measure_record(as_of: str, previous=None, draws: int = ba.BOOT_DRAWS) -> dict:
    hunted = _hunted_book()
    prev_members = list((previous or {}).get("membership") or [])
    base = prev_members or list(PRE_CAP)
    rows, acts, through, source = {}, [], {}, {}
    for label, (st, um) in _reference_streams(sorted(set(hunted) | set(base)),
                                              before=as_of, through=through,
                                              source=source).items():
        prep = ba.prepare(st)
        now = [f for f in hunted if f in prep.streams]
        boot = ba.paired(prep.streams, now, now, ba.effective_rank, seed=SEED, draws=draws)
        sds = []
        import random
        rng = random.Random(SEED)
        n = prep.bars
        for _ in range(draws):
            idx = ba._block_indices(n, rng, ba.BOOT_BLOCK)
            try:
                sds.append(ba.effective_rank({k: [prep.streams[k][i] for i in idx] for k in now}))
            except ba.BreadthMisuse:
                continue
        row = {"bars": prep.bars, "families": now,
               "effective_rank": round(boot.new, 4),
               "effective_rank_sd": round(statistics.stdev(sds), 4) if len(sds) > 1 else None,
               "representative_rank": round(ba.representative_rank({k: prep.streams[k] for k in now}), 4),
               "clusters": [list(c) for c in ba.clusters({k: prep.streams[k] for k in now})],
               "excluded": dict(prep.excluded),
               "unmeasured": {k: v for k, v in um.items() if k in hunted}}
        old = [f for f in base if f in prep.streams]
        if prev_members:
            act = ba.never_fall(prep.streams, old, now, label=f"{label}: since previous",
                                seed=SEED, draws=draws)
            row["never_fall"] = act.as_dict()
            acts.append(act.state)
        else:
            act = ba.never_fall(prep.streams, old, now,
                                label=f"{label}: R3's cap, recorded as R3's price "
                                      "(R-F13-7), never an R5 breach",
                                seed=SEED, draws=draws)
            row["r3_cap_price"] = act.as_dict()
            cap = set(sum((list(c) for c in row["clusters"]), []))
            row["r3_cap_clusters_lost"] = [
                {f: round(prep.exposure[f], 3) for f in c}
                for c in ba.clusters({k: prep.streams[k] for k in old})
                if not cap & set(c)]
        rows[label] = row
    falls = sum(1 for s in acts if s == ba.FALL)
    return {"as_of": as_of, "version": "breadth-record-2",
            "statistic": "effective rank: exp-entropy of correlation eigenvalue "
                         "shares (addendum 533 R2/R5)",
            "window": ba.RULED_WINDOW, "cost": 0.0,
            "point_in_time": "bars dated strictly before as_of (F77: the record's "
                             "own day is a provisional vintage)",
            "data_through": through,
            "series_source": source,
            "membership": hunted,
            "previous": (previous or {}).get("as_of"),
            "baseline": (None if previous else
                         "FIRST record: R5's baseline is this post-cap book; the "
                         "cap's act is recorded per instrument as r3_cap_price "
                         "(R-F13-7, PROVISIONAL)"),
            "never_fall": (None if not acts else
                           ("FALL" if falls * 2 > len(acts) else "HOLDS")),
            "never_fall_rule": ("per instrument: representative delta < "
                                f"-max({ba.FALL_Z} x paired sd, {ba.FALL_FLOOR}); "
                                "the record FALLs when more than half the "
                                "reference instruments do (chosen a priori: the "
                                "estate-level reading, as the admission median)"),
            "rows": rows}


#: A reference series whose last bar is more than this many days before the
#: record's date is STALE (chosen a priori: covers weekends and holiday runs
#: on the equity series; FX and crypto trade daily). Found 2026-10-14: the
#: first record read AMD and BTC through 2026-09-01 / 09-02, because the
#: reader prefers each series' one-off adjusted file, which stopped there.
#: R-F77-4, RATIFIED (addendum 715) with the wording its break test forced:
#: the limit DETECTS A FROZEN FEED and does NOT bound the record's error (the
#: admitted error at 7 days' lag is at most 0.0041, measured in
#: `artifacts/breaktest_provisionals_2026-10-14/f77/`). It is re-read before any
#: series from an exchange with multi-day closures joins the reference set
#: (KRX Chuseok gaps run 8 to 11 days, and 7 would refuse a healthy series).
STALE_DAYS = 7


def _stale(through, as_of):
    day = _dt.date.fromisoformat(as_of)
    return {k: v for k, v in through.items()
            if v is None or (day - _dt.date.fromisoformat(v)).days > STALE_DAYS}


def _schedule(as_of):
    from adaptive_apex.health import breadth_schedule as bs
    return bs, bs.status(bs.record_dates(REPO), as_of)


def cmd_record(a) -> int:
    bs, st = _schedule(a.as_of)
    due = st.state in (bs.DUE, bs.NO_RECORD)
    if a.scheduled and not due:
        print(f"NOT DUE: {st.state} on {a.as_of}; next due {st.next_due}")
        return 3
    if a.write and st.state == bs.BACKDATED:
        print(f"REFUSED: a record dated {st.newest} exists after {a.as_of}; a record's date "
              f"never goes backwards")
        return 1
    if a.write and not due and not a.off_schedule:
        print(f"REFUSED: no record is due on {a.as_of} (period {st.period} is recorded; next due "
              f"{st.next_due}); pass --off-schedule for an extra record that is never a baseline")
        return 1
    prev = _newest_before(a.as_of)
    rec = measure_record(a.as_of, prev)
    stale = _stale(rec.get("data_through") or {}, a.as_of)
    rec["stale_series"] = stale
    if a.scheduled and stale:
        print("REFUSED STALE: a yearly record on a frozen series measures last year again - "
              + "; ".join(f"{k} ends {v}" for k, v in sorted(stale.items()))
              + f" (more than {STALE_DAYS} days before {a.as_of}); refresh the cache")
        return 4
    rec["due"] = due
    rec["scheduled"] = due
    rec["schedule"] = {k: v for k, v in st.as_dict().items()
                       if k in ("anchor", "period", "period_opens", "missed_periods")}
    rec["schedule"]["version"] = bs.SCHEDULE_VERSION
    rec["missed_periods"] = list(st.missed_periods)
    rec["taken_by"] = "nightly (breadth_schedule)" if a.scheduled else "by hand"
    if not a.scheduled:
        print(json.dumps({k: v for k, v in rec.items() if k != "rows"}, indent=1))
        for label, row in rec["rows"].items():
            nf = row.get("never_fall", {}).get("state", "-")
            print(f"  {label:7s} ER {row['effective_rank']:.3f} (sd {row['effective_rank_sd']}) "
                  f"representative {row['representative_rank']:.3f} "
                  f"clusters {len(row['clusters'])} never-fall {nf}")
    if a.write:
        os.makedirs(RECORD_DIR, exist_ok=True)
        path = os.path.join(RECORD_DIR, f"breadth_{a.as_of}.json")
        try:
            with open(path, "x", encoding="utf-8") as fh:     # exclusive: write-once
                json.dump(rec, fh, indent=1)
        except FileExistsError:
            print(f"REFUSED: {path} exists; a record is write-once")
            return 1
        print(f"TAKEN {os.path.relpath(path, REPO)} period {st.period} never-fall "
              f"{rec.get('never_fall') or 'first record'}")
    return 0


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("coverage")
    p.add_argument("--as-of", default=_dt.date.today().isoformat(),
                   help="the data day the hunt pause is read for (default today, read here and passed in)")
    sub.add_parser("check")
    p = sub.add_parser("admit")
    p.add_argument("family")
    p.add_argument("--as-of", default=_dt.date.today().isoformat(),
                   help="the data day the hunt pause is read for; a paused family leaves the reference book; "
                        "the screen leg reads looks dated before this day's weekly mark (CL-246)")
    p = sub.add_parser("record")
    p.add_argument("--as-of", required=True)
    p.add_argument("--write", action="store_true")
    p.add_argument("--scheduled", action="store_true",
                   help="the nightly's take: measure and write only when due")
    p.add_argument("--off-schedule", action="store_true",
                   help="write a record when none is due; it is never a baseline")
    a = ap.parse_args()
    return {"coverage": cmd_coverage, "check": cmd_check, "admit": cmd_admit,
            "record": cmd_record}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
