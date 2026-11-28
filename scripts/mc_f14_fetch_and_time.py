r"""MC: F14 VENDOR-FETCH-AND-TIME — the fetch memory, the session-aware floor,
the ruled session calendars, origin time, and the aux producers.

    python scripts/mc_f14_fetch_and_time.py                  # GREEN expected
    python scripts/mc_f14_fetch_and_time.py --plant NAME     # each must go RED
    python scripts/mc_f14_fetch_and_time.py --out artifacts/mc_f14_fetch_and_time.json

PRE-REGISTERED (written before the first run, 2026-10-19)
==========================================================
I1  CL-66 REPLAY. The creation loop's own record (`data/loop_state/
    bg_progress.jsonl`, its dated window) replayed through the REAL
    `fetch_memory` at each row's own time: the policy must save >= 50% of the
    estate's repeated failed asks, and defer <= 1% of the asks that in fact
    succeeded. (Amended after the plants' run: the saved share is of ALL
    failed asks, see i1_replay; the decision is unchanged.) A historical EODHD row stored as "non-JSON" is replayed as
    the 404 the fixed client records (10 of 10 sampled symbols probed
    2026-10-19 answer 404 'Ticker Not Found.'); found by the first run, which
    read them as FAULTs, opened the EODHD breaker and deferred 11% of the
    successes - the defect the client fix closes, not a property of the
    policy.
I2  CL-66 ARENA. A seeded world (300 keys, 60 sweeps, 15% permanently
    absent, outages p=0.05 for 1-3 sweeps, a throttle above 250 asks a sweep;
    the rates of `scripts/mc_exception_handling.py` arena 1, a priori): the
    REAL module against ask-always must spend fewer requests, take fewer
    throttles, lose no useful fetch beyond 5%, and park no healthy key forever
    (false_permanent == 0). Amended BEFORE the first complete run, same day:
    and lose no more than 20% of the estate's useful fetches in ANY one
    sweep - a whole-run total hides a policy that blacks out single sweeps.
I3  CL-16 FLOOR. On the live intraday cache: no series admitted by the new
    floor holds fewer than 504 trading days; no series admitted before is
    refused now; every continuous (`.CC`) series reads exactly its old floor;
    and at least one session-venue series with >= 504 trading days that the
    old floor refused is admitted.
I4  CL-72 CALENDARS. On every cached `.FOREX/.HK/.AU/.TO` daily series, read
    at its own recorded `observed_at`: no series loses a trusted bar, and
    every bar newly trusted closed (by the registered calendar) at or before
    the observation — for FX, at or before EVERY measured candidate close
    (16:00 NY, 17:00 NY, 00:00 UTC next day).
I5  CL-72 ORIGIN. A polled feed whose content repeats with the probability
    measured on Kraken (20 of 330, runs <= 2), through the REAL
    `DataIntegrityGate`: healthy false-stale rate <= 1%; a feed frozen at a
    random poll is refused within the ladder's limit plus one poll, in every
    world.
I6  CL-10/CL-214 FILE DISCIPLINE. Every aux producer writes under data/aux,
    never artifacts; the frozen originals are byte-identical before and after
    a producer run in a scratch root; the hunt and the library resolve the
    live copy.
I7  CLASSIFICATION. Every measured refusal shape on the replayed record
    (Binance 400/-1121, EODHD 404 'Ticker Not Found', 'served no ... bars')
    classifies REFUSAL; no 429 classifies REFUSAL.

PLANTS (each must turn the named invariant RED)
================================================
--plant throttle_as_refusal   a 429 parked like a 404           -> I2 (false_permanent)
--plant breaker_counts_refusals  refusals feed the breaker      -> I1 (successes deferred)
--plant floor_24h             the old 96-bars-a-day floor       -> I3
--plant floor_none            no floor at all                   -> I3
--plant fx_close_early        FX bar closes 12:00 New York      -> I4
--plant origin_is_observed    `ts` stamped with our poll clock  -> I5
--plant producer_to_artifacts the producer writes the original  -> I6
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import glob
import hashlib
import importlib.util
import json
import os
import pathlib
import random
import sys
from collections import Counter

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors import fetch_memory as fm          # noqa: E402
from adaptive_apex.data_vendors import response_taxonomy as T      # noqa: E402
from adaptive_apex.governance import gate_report                   # noqa: E402

PLANTS = ("throttle_as_refusal", "breaker_counts_refusals", "floor_24h",
          "floor_none", "fx_close_early", "origin_is_observed",
          "producer_to_artifacts")

R24 = {
    "red": [
        "--plant throttle_as_refusal: a 429 is parked like a 404, so healthy keys behind a throttle are parked for weeks (I2 false_permanent > 0)",
        "--plant breaker_counts_refusals: per-symbol refusals open the vendor breaker and real successes on the loop's own record are deferred (I1 deferred share > 1%); the arena does NOT catch it, because its absent keys are scattered and the real universe's are clustered",
        "--plant floor_24h: the 96-bars-a-day floor refuses every session-venue series with 504 trading days (I3)",
        "--plant floor_none: a series with fewer than 504 trading days is admitted (I3)",
        "--plant fx_close_early: an FX bar is trusted before a measured candidate close (I4)",
        "--plant origin_is_observed: a frozen polled feed is never refused (I5)",
        "--plant producer_to_artifacts: a frozen artifacts original changes under a producer run (I6)",
    ],
    "green": [
        "the real fetch_memory, floor, calendars, origin stamp and producers on the same paths: I1-I7 hold",
    ],
    "same_path": "every plant swaps ONE function of the real module on the same replay, arena, cache and gate; the twin is the unswapped module",
    "seeds": {"fixed": [20261019, 14], "fresh": "the run day"},
}

SP_REL = os.path.join("data", "loop_state", "bg_progress.jsonl")
#: The replay reads the loop's record up to this instant and no further. The
#: store is LIVE and the loop appends to it, so two runs without a cut read
#: different rows (found by running the gate twice on 2026-10-19: I1 alone
#: differed, by 17 rows). Fixed at the moment of that finding.
REPLAY_CUT = "2026-10-19T10:30:00"


def _loop():
    spec = importlib.util.spec_from_file_location(
        "loop_background_f14gate", REPO / "scripts" / "loop_background.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# -- plants as swaps of one function -------------------------------------------
class _Swap:
    def __init__(self, plant):
        self.plant = plant
        self._undo = []

    def __enter__(self):
        if self.plant == "throttle_as_refusal":
            real = fm.bucket_for

            def planted(*a, **k):
                c = real(*a, **k)
                return (T.Classification(T.REFUSAL, "planted") if
                        c.bucket == T.THROTTLE else c)
            self._set(fm, "bucket_for", planted)
        if self.plant == "breaker_counts_refusals":
            real_rec = fm.FetchMemory.record_failure

            def planted_rec(self_, key, **kw):
                ks = real_rec(self_, key, **kw)
                if ks.bucket == T.REFUSAL:
                    vs = self_.vendors[kw["vendor"]]
                    vs.consecutive_faults += 1
                    if vs.consecutive_faults >= fm.BREAKER_K:
                        vs.open_until = fm._iso(kw["now"] + dt.timedelta(
                            seconds=vs.cool_s))
                return ks
            self._set(fm.FetchMemory, "record_failure", planted_rec)
        return self

    def _set(self, obj, name, val):
        self._undo.append((obj, name, getattr(obj, name)))
        setattr(obj, name, val)

    def __exit__(self, *exc):
        for obj, name, val in reversed(self._undo):
            setattr(obj, name, val)


# -- I1 + I7: replay the loop's own record --------------------------------------
def i1_replay(plant):
    rows = []
    p = REPO / SP_REL
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            if '"t":' not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            c = r.get("cell", "")
            if "|" in c or not r.get("t"):
                continue                       # instrument-level fetch rows only
            if r["t"][:19] > REPLAY_CUT:
                continue                       # the fixed cut: one input per gate
            rows.append(r)
    mem = fm.FetchMemory(None)
    asked_fail = saved = asked_ok = deferred_ok = 0
    shapes = Counter()
    for r in rows:
        key = r["cell"]
        vendor = key.split("@")[-1] if key.count("@") >= 2 else "eodhd"
        now = dt.datetime.fromisoformat(r["t"].replace("Z", "+00:00"))
        mem.asks = mem.retries = 0           # the budget is per run, not per replay
        out = r.get("outcome") or ""
        failed = out.startswith(("no data", "vendor-blocked"))
        d = mem.decide(key, vendor=vendor, now=now)
        if failed:
            asked_fail += 1
            if not d.ask:
                saved += 1
                continue
            ref = dict(r.get("refusal") or {"vendor": vendor})
            if (ref.get("http_status") is None
                    and "non-JSON response from https://eodhd.com" in out):
                # The FIXED client's record of the same answer. Before F14 an
                # EODHD 404 reached `.json()` and was stored as a malformed
                # response with no status; probed 2026-10-19, 10 of 10 such
                # symbols sampled across the frequency range answer 404
                # 'Ticker Not Found.' The replay asks what the new client
                # would have recorded, so it records the status.
                ref["http_status"] = 404
            import re as _re
            m = _re.search(r"refused with HTTP (\d{3})", out)
            if ref.get("http_status") is None and m:
                # the status the FIXED intraday path now carries on the
                # exception (`market_data._eodhd_intraday`, F14); before, it
                # was in the sentence only.
                ref["http_status"] = int(m.group(1))
            c = fm.bucket_for(ref, detail=out)
            st = ref.get("http_status")
            if st == 400 and str(ref.get("body_code")) == "-1121":
                shapes[("binance-1121", c.bucket)] += 1
            elif "served no" in out:
                shapes[("served-no", c.bucket)] += 1
            elif "non-JSON" in out:
                shapes[("eodhd-nonjson-404", c.bucket)] += 1
            elif st == 429:
                shapes[("429", c.bucket)] += 1
            mem.record_failure(key, vendor=vendor, now=now, refusal=ref,
                               detail=out)
        else:
            asked_ok += 1
            if not d.ask:
                deferred_ok += 1
            else:
                mem.record_success(key, vendor=vendor, now=now)
    repeats = asked_fail - len({r["cell"] for r in rows if (r.get("outcome") or "")
                                .startswith(("no data", "vendor-blocked"))})
    # Amended after the plants' run (2026-10-19): the share is of ALL failed
    # asks. A deferral can save a key's FIRST failing ask too (a paused or
    # broken vendor), so "saved / repeated failures" read 1.03 under the
    # breaker plant - a ratio that cannot exceed 1 if it means what it says.
    # The twin passes on either denominator (0.996 and 0.927).
    saved_share = saved / asked_fail if asked_fail else 0.0
    deferred_share = deferred_ok / asked_ok if asked_ok else 0.0
    i7 = all(b == T.REFUSAL for (s, b) in shapes if s != "429") and \
        not any(b == T.REFUSAL for (s, b) in shapes if s == "429")
    return {
        "I1": {"rows": len(rows), "failed_asks": asked_fail,
               "repeated_failed_asks": repeats, "saved": saved,
               "saved_share_of_failed_asks": round(saved_share, 4),
               "succeeded_asks": asked_ok, "deferred_successes": deferred_ok,
               "deferred_share": round(deferred_share, 4),
               "holds": saved_share >= 0.5 and deferred_share <= 0.01},
        "I7": {"shapes": {f"{s}->{b}": n for (s, b), n in shapes.items()},
               "holds": bool(shapes) and i7},
    }


# -- I2: the arena -----------------------------------------------------------------
def i2_arena(seed, plant, worlds=40):
    tot = Counter()
    for w in range(worlds):
        rng = random.Random(seed * 1000 + w)
        keys = [f"K{i}" for i in range(300)]
        absent = {k for k in keys if rng.random() < 0.15}
        mem_policy = fm.FetchMemory(None)
        t0 = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
        outage = 0
        for sweep in range(60):
            now = t0 + dt.timedelta(hours=6 * sweep)
            if outage == 0 and rng.random() < 0.05:
                outage = rng.randint(1, 3)
            sweep_useful = Counter()
            for policy in ("estate", "policy"):
                asked = 0
                if policy == "policy":
                    mem_policy.asks = mem_policy.retries = 0   # a run per sweep
                for k in keys:
                    if policy == "policy":
                        if not mem_policy.decide(k, vendor="v", now=now).ask:
                            continue
                    asked += 1
                    tot[f"{policy}_requests"] += 1
                    if asked > 250:
                        tot[f"{policy}_throttled"] += 1
                        if policy == "policy":
                            mem_policy.record_failure(
                                k, vendor="v", now=now, refusal={
                                    "vendor": "binance", "http_status": 429,
                                    "retry_after": "600"})
                        continue
                    if outage:
                        tot[f"{policy}_outage_waste"] += 1
                        if policy == "policy":
                            mem_policy.record_failure(
                                k, vendor="v", now=now, refusal={
                                    "vendor": "eodhd", "http_status": 503})
                        continue
                    if k in absent:
                        tot[f"{policy}_absent_waste"] += 1
                        if policy == "policy":
                            mem_policy.record_failure(
                                k, vendor="v", now=now, refusal={
                                    "vendor": "eodhd", "http_status": 404})
                        continue
                    tot[f"{policy}_useful"] += 1
                    sweep_useful[policy] += 1
                    if policy == "policy":
                        mem_policy.record_success(k, vendor="v", now=now)
            if sweep_useful["estate"]:
                loss = 1 - sweep_useful["policy"] / sweep_useful["estate"]
                tot["worst_sweep_loss_x1000"] = max(
                    tot["worst_sweep_loss_x1000"], int(round(1000 * loss)))
            if outage:
                outage -= 1
        end = t0 + dt.timedelta(hours=6 * 60)
        for k in keys:
            ks = mem_policy.keys.get(k)
            if k not in absent and ks is not None and ks.bucket == T.REFUSAL:
                tot["false_permanent"] += 1
    # useful is compared on keys that EXIST: the estate's useful is the ceiling
    lost = 1 - tot["policy_useful"] / max(1, tot["estate_useful"])
    holds = (tot["policy_requests"] < tot["estate_requests"]
             and tot["policy_throttled"] <= tot["estate_throttled"]
             and lost <= 0.05 and tot["false_permanent"] == 0
             and tot["worst_sweep_loss_x1000"] <= 200)
    return {"worlds": worlds, **{k: tot[k] for k in sorted(tot)},
            "useful_lost_share": round(lost, 4), "holds": holds}


# -- I3: the floor on the live cache -----------------------------------------------
def i3_floor(plant):
    m = _loop()
    floor_fn = m.session_floor_bars
    if plant == "floor_24h":
        floor_fn = lambda s, iv: m.hunt_floor_bars(iv)               # noqa: E731
    if plant == "floor_none":
        floor_fn = lambda s, iv: 0                                    # noqa: E731
    stats = Counter()
    bad = []
    for iv in ("15m", "1h"):
        for f in sorted(glob.glob(str(REPO / "data" / "cache" / f"*_{iv}.csv"))):
            try:
                with open(f, encoding="utf-8") as fh:
                    s = [(r["date"], 1.0) for r in csv.DictReader(fh)]
            except Exception:                              # noqa: BLE001
                continue
            if not s:
                continue
            days = len({d[:10] for d, _ in s})
            old = len(s) >= m.hunt_floor_bars(iv)
            new = len(s) >= floor_fn(s, iv)
            cc = os.path.basename(f).rsplit("_", 2)[-2] == "CC"
            stats["series"] += 1
            if new and days < m.HUNT_FLOOR_DAILY_BARS:
                bad.append(("admitted_short", os.path.basename(f), days))
            if old and not new:
                bad.append(("lost", os.path.basename(f), days))
            if cc and floor_fn(s, iv) != m.hunt_floor_bars(iv):
                bad.append(("crypto_moved", os.path.basename(f), days))
            if new and not old and not cc:
                stats["newly_admitted_session"] += 1
    holds = not bad and stats["newly_admitted_session"] > 0
    return {"series": stats["series"],
            "newly_admitted_session": stats["newly_admitted_session"],
            "violations": len(bad), "violation_sample": bad[:5], "holds": holds}


# -- I4: calendars, before and after ---------------------------------------------------
def i4_calendars(plant):
    from zoneinfo import ZoneInfo
    from adaptive_apex.data_vendors import bar_completeness as bc
    from adaptive_apex.runtime import session_calendar as sc
    cal = sc.build_default_session_calendar()
    if plant == "fx_close_early":
        fx = cal.for_venue("fx")
        import dataclasses
        cal._by_venue["fx"] = dataclasses.replace(
            fx, daily_bar_close=("America/New_York", dt.time(12, 0), 0))
    ny = ZoneInfo("America/New_York")
    stats, bad = Counter(), []
    for suf, ss in (("FOREX", ".FOREX"), ("HK", ".HK"), ("AU", ".AU"), ("TO", ".TO")):
        for f in sorted(glob.glob(str(REPO / "data" / "cache" / f"*_{suf}_daily.csv"))):
            try:
                side = json.load(open(f.replace(".csv", ".provenance.json"),
                                      encoding="utf-8"))
                with open(f, encoding="utf-8") as fh:
                    bars = [(r["date"], 1.0) for r in csv.DictReader(fh)]
            except Exception:                              # noqa: BLE001
                continue
            obs = side.get("observed_at")
            if not obs or not bars:
                continue
            sym = os.path.basename(f)[:-len("_daily.csv")].replace("_" + suf, ss)
            r = bc.completeness(bars, observed_at=obs, symbol=sym,
                                interval="1d", calendar=cal)
            before = len(bars) - 1
            stats["series"] += 1
            if r.trusted_bars < before:
                bad.append(("lost", sym))
            if r.trusted_bars > before:
                stats["gained"] += 1
                day = dt.date.fromisoformat(bars[-1][0][:10])
                moment = dt.datetime.fromisoformat(obs)
                if suf == "FOREX":
                    cands = [dt.datetime.combine(day, dt.time(16), tzinfo=ny),
                             dt.datetime.combine(day, dt.time(17), tzinfo=ny),
                             dt.datetime.combine(day + dt.timedelta(days=1),
                                                 dt.time(0), tzinfo=dt.timezone.utc)]
                    if any(moment < c for c in cands):
                        bad.append(("trusted_before_a_candidate", sym))
    return {**dict(stats), "violations": len(bad), "violation_sample": bad[:5],
            "holds": not bad and stats["series"] > 0}


# -- I5: origin time through the real gate ---------------------------------------------
def i5_origin(seed, plant, worlds=200):
    from adaptive_apex.contracts import origin_time as ot
    from adaptive_apex.runtime.data_integrity import (
        ORIGIN_STALE_FLOOR_S, ORIGIN_STALE_POLLS, DataIntegrityGate)
    p_repeat = 20 / 330.0                       # measured on Kraken 2026-10-19
    healthy_polls = healthy_false = 0
    detected = 0
    limit = max(ORIGIN_STALE_FLOOR_S, ORIGIN_STALE_POLLS * 5.0)
    for w in range(worlds):
        rng = random.Random(seed * 7919 + w)
        g = DataIntegrityGate()
        tracker = ot.UnchangedSince()
        content, run = 0, 0
        obs = 1_000_000.0
        freeze_at = rng.randint(50, 150)
        caught = False
        for i in range(220):
            obs += 5.0
            frozen = i >= freeze_at
            if not frozen:
                if run < 2 and rng.random() < p_repeat:
                    run += 1
                else:
                    content += 1
                    run = 0
            ev = {"symbol": "X", "price": 100.0}
            if plant == "origin_is_observed":
                ev.update({"ts": obs, "observed_at": obs})
            else:
                ot.stamp(ev, observed_at=obs, content=content, tracker=tracker,
                         key="X")
            v = g.evaluate(ev)
            stale = (not v.ok) and v.event_kind == "STALENESS_DETECTED"
            if not frozen:
                healthy_polls += 1
                healthy_false += stale
            elif stale and not caught:
                caught = True
                if (i - freeze_at) * 5.0 <= limit + 5.0:
                    detected += 1
    fp = healthy_false / max(1, healthy_polls)
    return {"worlds": worlds, "healthy_false_stale_rate": round(fp, 5),
            "frozen_detected_in_time": detected,
            "holds": fp <= 0.01 and detected == worlds}


# -- I6: producer file discipline ----------------------------------------------------
def i6_files(plant, scratch):
    from adaptive_apex.data_vendors import aux_feeds as AF
    root = pathlib.Path(scratch)
    (root / "artifacts").mkdir(parents=True, exist_ok=True)
    frozen = root / AF.FILES["onchain"][1]
    frozen.write_text(",hash-rate\n2026-08-24,1.0\n", encoding="utf-8")
    before = hashlib.sha256(frozen.read_bytes()).hexdigest()
    target = AF.FILES["onchain"][1 if plant == "producer_to_artifacts" else 0]

    def stub(r, now):
        cols, rows = AF._read_wide(AF.resolve(r, "onchain"))
        rows["2026-10-18"] = {"hash-rate": 2.0}
        AF._write_wide(os.path.join(r, target), cols, rows)
        return {}
    feed = AF.Feed("onchain", AF.FILES["onchain"][0], stub)
    is_due, _ = AF.due(feed, str(root), dt.datetime(2026, 10, 19,
                                                     tzinfo=dt.timezone.utc))
    if is_due:
        stub(str(root), None)
    after = hashlib.sha256(frozen.read_bytes()).hexdigest()
    from adaptive_apex.research import family_scope as fs
    paths_ok = all(v[0].replace("\\", "/").startswith("data/aux/")
                   for v in AF.FILES.values())
    scope_ok = all(fs.FEEDS[f][1].startswith("data/aux/")
                   for f in ("aux_trend", "aux_extreme"))
    resolves_live = AF.resolve(str(root), "onchain").endswith(AF.FILES["onchain"][0])
    holds = before == after and paths_ok and scope_ok and \
        (resolves_live or plant == "producer_to_artifacts")
    return {"frozen_unchanged": before == after, "paths_live": paths_ok,
            "hunt_names_live": scope_ok, "resolves_live": resolves_live,
            "holds": holds}


def run(seed, plant, scratch):
    with _Swap(plant):
        out = i1_replay(plant)
        out["I2"] = i2_arena(seed, plant)
    out["I3"] = i3_floor(plant)
    out["I4"] = i4_calendars(plant)
    out["I5"] = i5_origin(seed, plant)
    out["I6"] = i6_files(plant, scratch)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plant", default=None, choices=PLANTS)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    fresh = int(dt.date.today().strftime("%Y%m%d")) + 1   # the run day, never a fixed seed
    seeds = [a.seed] if a.seed is not None else list(R24["seeds"]["fixed"]) + [fresh]
    import tempfile
    runs = {}
    for s in seeds:
        with tempfile.TemporaryDirectory(prefix="f14gate_") as tmp:
            runs[str(s)] = run(s, a.plant, tmp)
    inv = ("I1", "I2", "I3", "I4", "I5", "I6", "I7")
    holds = {k: all(r[k]["holds"] for r in runs.values()) for k in inv}
    verdict = "GREEN" if all(holds.values()) else "RED"
    report = {"gate": "mc_f14_fetch_and_time", "plant": a.plant,
              "seeds": seeds, "verdict": verdict, "holds": holds,
              "runs": runs,
              "note": f"{len(seeds)} seed(s); plant {a.plant or 'none'}; "
                      f"{sum(holds.values())} of {len(inv)} invariants hold"}
    text = json.dumps(report, indent=1, default=str)
    if a.out:
        path = gate_report.write_record(text, os.path.abspath(a.out))
        print(f"record: {path}")
    print(json.dumps({"verdict": verdict, "holds": holds, "plant": a.plant},
                     indent=1))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
