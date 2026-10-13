"""Breadth and theme coverage — the one command over F13's two modules.

    py -3.14 tools/breadth.py coverage                 # the theme map, live permissions
    py -3.14 tools/breadth.py check                    # EFFECTS against the admission register
    py -3.14 tools/breadth.py admit FAMILY             # R2's two conjuncts for one family
    py -3.14 tools/breadth.py record --as-of 2026-10-13 [--write]
                                                       # R5's yearly record + never-fall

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


def cmd_coverage(_a) -> int:
    perm = tc.permissions_from(REPO)
    cov = tc.coverage(perm, _effects(), _plan(), tc.parked_families(REPO))
    print(f"THEME COVERAGE ({tc.COVERAGE_VERSION}, vocabulary "
          f"{tc.sfm.THEME_VOCABULARY_VERSION})")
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


def _reference_streams(families):
    import scripts.run_specifications as rs
    from scripts.mc_family_collinearity import _cached_series, CL18_STEMS
    out = {}
    for label, stem in sorted(CL18_STEMS.items()):
        series = _cached_series(stem, os.path.join(REPO, "data", "cache"))
        st, unmeasured = {}, {}
        for f in families:
            if f in _scope_bound():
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


def _hunted_book():
    plan = _plan()
    return [f for f in _effects() if plan.allowed(f).allowed]


def cmd_admit(a) -> int:
    from adaptive_apex.research import trial_registry as tr
    fam = a.family
    book = [f for f in _hunted_book() if f != fam]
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
    verdict = ba.assess(fam, deltas, ba.screen_leg(looks, family=fam))
    out = verdict.as_dict()
    out["unmeasured_instruments"] = notes
    print(json.dumps(out, indent=1))
    return 0


def _newest_before(as_of):
    try:
        names = sorted(n for n in os.listdir(RECORD_DIR)
                       if n.startswith("breadth_") and n.endswith(".json"))
    except OSError:
        return None
    prior = [n for n in names if n[8:18] < as_of]
    if not prior:
        return None
    with open(os.path.join(RECORD_DIR, prior[-1]), encoding="utf-8") as fh:
        return json.load(fh)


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
    rows, acts = {}, []
    for label, (st, um) in _reference_streams(sorted(set(hunted) | set(base))).items():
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
    return {"as_of": as_of, "version": "breadth-record-1",
            "statistic": "effective rank: exp-entropy of correlation eigenvalue "
                         "shares (addendum 533 R2/R5)",
            "window": ba.RULED_WINDOW, "cost": 0.0,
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


def cmd_record(a) -> int:
    prev = _newest_before(a.as_of)
    due = prev is None or (
        _dt.date.fromisoformat(a.as_of) - _dt.date.fromisoformat(prev["as_of"])).days >= 365
    rec = measure_record(a.as_of, prev)
    rec["due"] = due
    print(json.dumps({k: v for k, v in rec.items() if k != "rows"}, indent=1))
    for label, row in rec["rows"].items():
        nf = row.get("never_fall", {}).get("state", "-")
        print(f"  {label:7s} ER {row['effective_rank']:.3f} (sd {row['effective_rank_sd']}) "
              f"representative {row['representative_rank']:.3f} "
              f"clusters {len(row['clusters'])} never-fall {nf}")
    if a.write:
        os.makedirs(RECORD_DIR, exist_ok=True)
        path = os.path.join(RECORD_DIR, f"breadth_{a.as_of}.json")
        if os.path.exists(path):
            print(f"REFUSED: {path} exists; a record is write-once")
            return 1
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=1)
        print(f"wrote {path}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("coverage")
    sub.add_parser("check")
    p = sub.add_parser("admit")
    p.add_argument("family")
    p = sub.add_parser("record")
    p.add_argument("--as-of", required=True)
    p.add_argument("--write", action="store_true")
    a = ap.parse_args()
    return {"coverage": cmd_coverage, "check": cmd_check, "admit": cmd_admit,
            "record": cmd_record}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
