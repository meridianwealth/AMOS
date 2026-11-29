"""MC gate for F14 (charter build order addendum 45, 2026-10-01): the sub-day
write stamp and the gate that keeps a DATA date out of an activity series.

Random worlds — windows of 1 to 12 days, per-day act counts from 0 to 400,
stamps at any coverage from none to double, stamps belonging to other crews,
both datetime separators, days outside the window, and declared decoy fields
at any sub-day share — against seven invariants:

  I1  PARTITION: placed + unplaceable = rows, and placed <= rows always;
  I2  THRESHOLD: a series is drawn iff rows > 0 and share >= MIN_COVERAGE;
  I3  CREW ISOLATION: another crew's stamps never fill this crew's coverage;
  I4  NO OVER-COUNT: more stamps than acts cannot push share above 1.0 — and
      the day is NAMED in over_stamped rather than hidden by the cap;
  I5  DECOY REFUSAL: a declared data-date field is refused at EVERY sub-day
      share, including 99% (the share that makes it look usable);
  I6  BUCKETING: a space and a T separator land in the same hour, and every
      drawn bucket lies inside the window;
  I7  NO BARE DATE: a date is never accepted as a stamp, so no act is ever
      drawn at midnight by default;
  I8  PER STORE: when a store is named, only that store's stamps count and only
      they are drawn. A crew may stamp more than one store, and the first LO
      wiring stamped the WRONG one (one row per loop cycle against a day series
      that counts fabric-ledger rows: 0.2% coverage, unable to reach the
      threshold however long it ran), so the superseded stamps are still on the
      live store and must not inflate the population they do not belong to.

Plants, each of which must make the gate go RED:
  --plant-decoy       every field reads as an activity stamp         (I5)
  --plant-threshold   a series is drawn at any coverage              (I2)
  --plant-crew        coverage ignores which crew stamped            (I3)
  --plant-overcount   coverage does not cap at the population        (I4)
  --plant-date        a bare date is accepted and bucketed           (I7)
  --plant-store       the store filter is ignored                      (I8)

Usage:
  python scripts/mc_activity_stamps.py [--worlds 400] [--seed 20261001]
  python scripts/mc_activity_stamps.py --plant-decoy
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import activity_stamps as a   # noqa: E402

CREWS = list(a.CREWS)


def world(rng: random.Random):
    n_days = rng.randint(1, 12)
    start = _dt.date(2026, 9, 1) + _dt.timedelta(days=rng.randint(0, 20))
    days = [(start + _dt.timedelta(days=i)).isoformat() for i in range(n_days)]
    crew = rng.choice(CREWS)
    counts = {d: rng.choice([0, 0, 1, 5, 40, 400]) for d in days}

    stamps = []
    # this crew's stamps, at a coverage the world chooses
    for d in days:
        want = counts[d]
        if want == 0:
            continue
        frac = rng.choice([0.0, 0.01, 0.5, 0.95, 1.0, 1.0, 2.0])
        n = int(round(want * frac))
        for i in range(n):
            sep = rng.choice([" ", "T"])
            hh = rng.randint(0, 23)
            stamps.append(a.ActivityStamp(
                crew, "s", f"{crew}-{d}-{i}", f"{d}{sep}{hh:02d}:{i % 60:02d}"))
    # another crew's stamps, which must not count
    other = rng.choice([c for c in CREWS if c != crew])
    for d in days:
        for i in range(rng.randint(0, 20)):
            stamps.append(a.ActivityStamp(
                other, "s", f"{other}-{d}-{i}", f"{d}T0{rng.randint(0,9)}:00"))
    # stamps OUTSIDE the window, which must not count either
    outside = (start - _dt.timedelta(days=5)).isoformat()
    for i in range(rng.randint(0, 10)):
        stamps.append(a.ActivityStamp(crew, "s", f"out-{i}", f"{outside}T06:00"))
    # the same crew stamping a DIFFERENT store — these must never count
    other_store = "data/other/elsewhere.jsonl"
    for d in days:
        for i in range(rng.randint(0, 25)):
            stamps.append(a.ActivityStamp(
                crew, other_store, f"{crew}-other-{d}-{i}",
                f"{d}T1{rng.randint(0, 9)}:00"))
    rng.shuffle(stamps)
    return crew, counts, days, stamps, other


STORE = "s"          # the crew's own store in these worlds


def check(res, crew, counts, days, stamps, other):
    bad = []
    rows = sum(counts.values())
    # I1 partition
    if res["placed"] + res["unplaceable"] != res["rows"]:
        bad.append("I1 placed+unplaceable != rows")
    if res["rows"] != rows:
        bad.append(f"I1 rows {res['rows']} != population {rows}")
    if res["placed"] > res["rows"]:
        bad.append("I1 placed exceeds rows")
    # the truth, recomputed here
    mine = [s for s in stamps if s.crew == crew and s.store == STORE
            and s.recorded_on in set(days)]
    per = {d: 0 for d in days}
    for s in mine:
        per[s.recorded_on] += 1
    placed = sum(min(per[d], counts[d]) for d in days)
    share = (placed / rows) if rows else None
    # I3 crew isolation + I4 cap
    if res["placed"] != placed:
        bad.append(f"I3/I4 placed {res['placed']} != {placed}")
    if share is not None and res["share"] is not None and abs(res["share"] - share) > 1e-9:
        bad.append("I3/I4 share mismatch")
    if share is not None and res["share"] is not None and res["share"] > 1.0 + 1e-9:
        bad.append("I4 share above 1.0")
    # I4 the over-stamped days are NAMED
    over = sorted(d for d in days if per[d] > counts[d])
    if res.get("over_stamped") != over:
        bad.append(f"I4 over_stamped {res.get('over_stamped')} != {over}")
    # I2 threshold
    drawn = res["series"] is not None
    should = bool(rows) and share is not None and share >= a.MIN_COVERAGE
    if drawn != should:
        bad.append(f"I2 drawn={drawn} but share={share} vs {a.MIN_COVERAGE}")
    # I6 bucketing inside the window
    if drawn:
        for k in res["series"]:
            if k[:10] not in set(days):
                bad.append(f"I6 bucket {k} outside the window")
            if len(k) != 13 or k[10] != "T":
                bad.append(f"I6 bucket {k} is not YYYY-MM-DDTHH")
        if sum(res["series"].values()) != len(mine):
            bad.append("I8 the drawn series does not total this crew's "
                       "stamps FOR THE NAMED STORE")
    return bad


def check_decoy():
    """I5 and I7, which do not depend on a window."""
    bad = []
    for (store, field) in a.DATA_DATE_FIELDS:
        if a.is_activity_stamp_field(store, field):
            bad.append(f"I5 {store}:{field} reads as an activity stamp")
        for share in (0.0, 0.5, 0.99, 1.0):
            n = 100
            k = int(n * share)
            rows = ([{field: "2022-10-14 02:00"}] * k
                    + [{field: "2026-09-30"}] * (n - k))
            g = a.granularity_of(rows, store, field)
            if g["usable_as_activity_stamp"]:
                bad.append(f"I5 {store}:{field} usable at share {share}")
            if not g["refused_because"]:
                bad.append(f"I5 {store}:{field} refused with no reason")
    # I7 a bare date is never a stamp
    try:
        a.ActivityStamp("LO", "s", "k", "2026-10-01")
        bad.append("I7 a bare DATE was accepted as a stamp")
    except a.ActivityStampMisuse:
        pass
    return bad


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    p = argparse.ArgumentParser()
    p.add_argument("--worlds", type=int, default=400)
    p.add_argument("--seed", type=int, default=20261001)
    for f in ("decoy", "threshold", "crew", "overcount", "date", "store"):
        p.add_argument("--plant-" + f, action="store_true")
    args = p.parse_args()
    planted = [f for f in ("decoy", "threshold", "crew", "overcount", "date",
                           "store")
               if getattr(args, "plant_" + f)]

    orig_cov, orig_field, orig_series = a.coverage, a.is_activity_stamp_field, a.subday_series

    if args.plant_decoy:
        a.is_activity_stamp_field = lambda store, field: True
        a.why_not_a_stamp = lambda store, field: None
    if args.plant_threshold:
        def always(stamps, crew, day_counts, days, store=None):
            out = orig_series(stamps, crew, day_counts, days, store=store)
            if out["series"] is None:
                b = {}
                for s in stamps:
                    if s.crew == crew and s.recorded_on in set(days):
                        b[s.hour] = b.get(s.hour, 0) + 1
                out["series"] = b
            return out
        a.subday_series = always
    if args.plant_crew:
        def blind(stamps, crew, day_counts, days, store=None):
            return orig_cov([a.ActivityStamp(crew, s.store, s.row_key,
                                             s.recorded_at) for s in stamps],
                            crew, day_counts, days, store=store)
        a.coverage = blind
    if args.plant_overcount:
        def uncapped(stamps, crew, day_counts, days, store=None):
            out = orig_cov(stamps, crew, day_counts, days, store=store)
            have = {d: 0 for d in days}
            for s in stamps:
                if s.crew == crew and s.recorded_on in have:
                    have[s.recorded_on] += 1
            out["placed"] = sum(have.values())
            out["unplaceable"] = out["rows"] - out["placed"]
            out["share"] = (out["placed"] / out["rows"]) if out["rows"] else None
            return out
        a.coverage = uncapped
    if args.plant_store:
        # the store filter dropped: every store of the crew counts, so the
        # second store's stamps inflate a population they do not belong to
        def blind_store(stamps, crew, day_counts, days, store=None):
            return orig_cov(stamps, crew, day_counts, days, store=None)
        a.coverage = blind_store
    if args.plant_date:
        # BOTH guards, because the module has defence in depth and disabling
        # one is a NO-OP: with `_DATE` blinded, `_DATETIME` still rejects a
        # bare date on the next line. The first spelling of this plant moved
        # nothing and the gate correctly reported that it had not been caught
        # rather than passing — which is how the no-op was found. The plant
        # has to model the guard being REMOVED, not merely weakened.
        _re = __import__("re")
        a._DATE = _re.compile(r"^(?!x)x")                   # matches nothing
        a._DATETIME = _re.compile(r"^\d{4}-\d{2}-\d{2}")    # accepts a date

    # the plants that change `coverage` must be visible THROUGH subday_series
    if args.plant_crew or args.plant_overcount or args.plant_store:
        _cov = a.coverage

        def via(stamps, crew, day_counts, days, store=None):
            cov = _cov(stamps, crew, day_counts, days, store=store)
            out = dict(cov)
            out["unit"] = "hour"
            out["min_coverage"] = a.MIN_COVERAGE
            out["store"] = store
            if cov["rows"] == 0 or cov["share"] is None or cov["share"] < a.MIN_COVERAGE:
                out["series"] = None
                out["note"] = "NOT DRAWN (planted path)"
                return out
            b = {}
            for st in stamps:
                if st.crew == crew and st.recorded_on in set(days) and (
                        store is None or st.store == store):
                    b[st.hour] = b.get(st.hour, 0) + 1
            out["series"] = {k: b[k] for k in sorted(b)}
            out["note"] = "planted path"
            return out
        a.subday_series = via

    rng = random.Random(args.seed)
    red, first, drawn_n = 0, None, 0
    bad = check_decoy()
    if bad:
        red += 1
        first = first or ("decoy/date checks", bad[:2])
    for i in range(args.worlds):
        crew, counts, days, stamps, other = world(rng)
        try:
            res = a.subday_series(stamps, crew, counts, days, store=STORE)
        except a.ActivityStampMisuse:
            continue
        if res["series"] is not None:
            drawn_n += 1
        b = check(res, crew, counts, days, stamps, other)
        if b:
            red += 1
            first = first or (i, b[:2])

    a.coverage, a.is_activity_stamp_field, a.subday_series = orig_cov, orig_field, orig_series
    tag = ("PLANTED[" + ",".join(planted) + "] ") if planted else ""
    if red:
        print("MC %sRED — %d of %d worlds broke an invariant; first: %s"
              % (tag, red, args.worlds, first))
        return 1
    if planted:
        print("MC %sGREEN — the plant was NOT caught in %d worlds. The gate is "
              "not proving what it claims." % (tag, args.worlds))
        return 1
    print("MC GREEN — seed %d, %d worlds (%d drew a series): I1 partition, "
          "I2 threshold, I3 crew isolation, I4 no over-count with the day "
          "named, I5 decoy refusal at every share, I6 bucketing, I7 no bare "
          "date, I8 per store" % (args.seed, args.worlds, drawn_n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
