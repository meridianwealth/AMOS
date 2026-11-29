r"""MC gate for `L02 CR-PIT-REPLAY` (fault rows CL-57, CL-58, CL-59): does a
replay through the paper engine read as evidence only where it should?

    py -3.14 scripts/mc_pit_replay.py --all-plants      # clean GREEN + every plant RED
    py -3.14 scripts/mc_pit_replay.py --plant-accept-full
    py -3.14 scripts/mc_pit_replay.py --plant-ignore-dates
    py -3.14 scripts/mc_pit_replay.py --plant-live-store
    py -3.14 scripts/mc_pit_replay.py --plant-free-relook

WHAT A WORLD IS
================
A seeded price path of ~1,200 bars: either a NULL world (random walk, no
exploitable structure) or an EDGE world (a planted trending regime the
pre-registered `ts_momentum` rule can ride). The development span is the
first 75% of return bars; the window is the reserved last 25%. On every
world the SHIPPED paper engine is replayed over the window through
`pit_replay.replay_window`, and the backtest stream the judge scores
(`single_returns`) is computed on the same window.

THE SIX INVARIANTS
===================
  I1  SIGN AGREEMENT ON EDGE WORLDS. Where the backtest Sharpe on the window
      is clearly positive (> 0.5), the paper Sharpe agrees in sign on at
      least 90% of worlds. The two conventions measure one thing.
  I2  FILL PESSIMISM, TRADE BY TRADE, read from the replay's own telemetry:
      every buy fills at exactly close x (1 + cost_side) and every sell at
      close x (1 - cost_side), and each row's `venue_fees_bps` equals the
      declared side cost. **This invariant was RESTATED on 2026-10-05 after
      its first version went RED, and the first version was WRONG.** It
      asserted that the paper equity Sharpe cannot exceed the backtest's,
      which is false by construction: measured on the fourteen real pass
      cells the same day, paper reads HIGHER on ten of fourteen. The gap
      decomposes into two terms with different signs (reported, never
      asserted — see the `convention` note): the backtest streams LOG returns
      and the paper engine compounds SIMPLE ones, which raises the MEAN by
      about half the variance (Jensen) and so usually the Sharpe — on the
      real cells +0.015 to +0.237, but NEGATIVE on two of fourteen, because
      a skewed series moves the variance too; and the paper engine carries
      ONE MORE BAR of delay than the backtest, which moves it either way and
      is the LARGER term on the real cells (-0.569 to +0.399). T-R1's pessimism is
      a claim about FILLS and this is where it is checkable; a claim about
      the curve's Sharpe would have been a false invariant, and a false
      invariant hides defects.
  I3  THE NULL IS QUIET. On null worlds the share of replays whose
      permutation p reads below 0.05 is at most 0.12 (a calibrated test at
      a 0.05 level on finite permutations), and the mean paper Sharpe sits
      inside ±0.35 of zero.
  I4  THE LEAK IS CAUGHT. For each edge world the candidate chosen on the
      FULL series (window included) is replayed only through the
      "full-series" basis, which the path REFUSES — and the harm is real:
      replayed with the refusal removed (the plant), that candidate's paper
      Sharpe exceeds the pre-registered candidate's on a majority of worlds.
  I5  ADMISSIBILITY FROM DATES. A reservation before the first look reads
      ADMISSIBLE; after it, WINDOW-CONTAMINATED naming the look; none,
      UNRESERVED. Checked on every world with both orderings.
  I6  THE RECORD. A replay into a decision-time store path is REFUSED; a
      second look at the same window is REFUSED without `relook`, counted with
      it.

PLANTS — EACH MUST GO RED, AND EACH IS A REAL DESIGN
=====================================================
  --plant-accept-full    the path admits a full-series candidate (I4 RED):
                         the leak addendum 454 measured, as a replay.
  --plant-ignore-dates   admissibility reads the reservation's EXISTENCE and
                         not its date (I5 RED): "reserved by convention".
  --plant-live-store     the store-path refusal removed (I6 RED): a backtest
                         dressed as forward evidence in `data/tester/`.
  --plant-free-relook    a second look is a free re-run (I6 RED): addendum
                         380's null inflation, 18.64% -> 26.83%.
  --plant-nominal-cost   the replay charges a nominal side cost instead of
                         the declared one (I2 RED). **Not hypothetical: the
                         estate charged fx at the equity rate for four
                         strategy slots, a 5.34x under-charge, until `G13`
                         (addendum 438).**

Not a health-track gate. R-24 declared below.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import sys
import tempfile
from pathlib import Path

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

import scripts.run_specifications as rs                                # noqa: E402
from adaptive_apex.research import pit_replay as pr                     # noqa: E402
from adaptive_apex.research.holdout_reservation import Reservation       # noqa: E402

R24 = {
    "red": [
        "--plant-accept-full: the full-series candidate basis admitted; I4 RED because the "
        "refusal is gone and the leaked candidate out-scores the honest one.",
        "--plant-ignore-dates: admissibility keyed on the reservation's existence; I5 RED on "
        "the after-the-look ordering.",
        "--plant-live-store: the decision-time store refusal removed; I6 RED.",
        "--plant-free-relook: a repeated look admitted without relook; I6 RED.",
        "--plant-nominal-cost: the replay charges 1e-12 a side instead of the declared "
        "cost; I2 RED on every fill. The G13 under-charge, as a replay.",
    ],
    "green": ["the same gate, same worlds, same seed, no flag: I1-I6 OK and exit 0."],
    "same_path": ("`pit_replay.replay_window` / `admissibility` / `record_replay` are the shipped "
                  "functions; a plant swaps one check at the module and restores it in a finally "
                  "block; plant and twin consume the identical world stream."),
}

SEED = 20261005
FAMILY = "ts_momentum"


def _jsonl(path):
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def make_world(rng: random.Random, *, n: int, edge: bool):
    px, out = 100.0, []
    regime_len = rng.randint(80, 200)
    direction, k = 1, 0
    for i in range(n):
        if edge:
            if k == 0:
                direction = 1 if rng.random() < 0.65 else -1
                k = regime_len
            k -= 1
            mu = 0.0025 * direction
        else:
            mu = 0.0
        px *= 1 + rng.gauss(mu, 0.012)
        out.append((f"D{i:05d}", px))
    return out


def positions_for(series, candidate):
    fn = rs.SINGLE[FAMILY]
    pos, out = 0, []
    for i in range(rs.WARMUP, len(series)):
        pos = fn(series, i, candidate, pos)
        out.append(pos)
    return out


def best_candidate(series, hi):
    """The grid member with the best net Sharpe on series bars [WARMUP, hi) — the
    SELECTION a careless researcher makes; `hi` = full length is the leak."""
    best, best_sr = None, -9e9
    for c in rs.GRIDS[FAMILY][0]:
        net = rs.single_returns({"X": series[:hi]}, FAMILY, c, 0.001)
        sr = _sharpe(net)
        if sr is not None and sr > best_sr:
            best, best_sr = c, sr
    return best


def _sharpe(rets):
    if len(rets) < 2:
        return None
    m = sum(rets) / len(rets)
    var = sum((x - m) ** 2 for x in rets) / (len(rets) - 1)
    return (m / math.sqrt(var)) * math.sqrt(252) if var > 0 else None


def labels_for(series):
    return {d: ("A" if (i // 70) % 2 else "B", "FILTERED") for i, (d, _) in enumerate(series)}


def run(args) -> dict:
    rng = random.Random(args.seed)
    res = {f"I{i}": True for i in range(1, 7)}
    notes = {}
    cand0 = rs.GRIDS[FAMILY][1]
    cost_side = 0.0005
    agree = clear = 0
    bt_srs, pp_srs, null_pp, null_p_small, null_n = [], [], [], 0, 0
    fills_checked = fills_bad = 0
    gap_above = gap_n = 0
    conv_simple, conv_delay = [], []
    leak_better = leak_n = 0
    adm_ok = True
    store_refused = relook_refused = True
    with tempfile.TemporaryDirectory() as td:
        for w in range(args.worlds):
            edge = (w % 2 == 0)
            series = make_world(rng, n=1200, edge=edge)
            pos = positions_for(series, cand0)
            dev_n = int(len(pos) * 0.75)
            net = rs.single_returns({"X": series}, FAMILY, cand0, 2 * cost_side)
            bt = _sharpe(net[dev_n:])
            labels = labels_for(series)
            adm = pr.admissibility(Reservation("X", "1d", series[-1][0], len(series), rs.WARMUP + dev_n,
                                               series[rs.WARMUP + dev_n][0], "2026-09-01", "mc"),
                                   first_look_on=None)
            r = pr.replay_window(strategy_id=f"W{w}", family=FAMILY, instrument="X", candidate=cand0,
                                 candidate_basis="pre-registered", series=series, dev_n=dev_n,
                                 cost_side=cost_side, positions=pos, regime_labels=labels,
                                 admissibility=adm, replay_store_dir=Path(td) / "replay")
            pp = r.paper_sharpe
            # I2 — the fills, from the engine's OWN telemetry rows
            closes = dict(series)
            tele = Path(td) / "replay" / f"replay_telemetry_W{w}.jsonl"
            for row in _jsonl(tele):
                px = closes.get(row.get("decided_on"))
                for f in row.get("fills") or ():
                    if px is None or not f.get("px"):
                        continue
                    fills_checked += 1
                    ratio = f["px"] / px - 1.0
                    buy = ratio > 0
                    want = cost_side if buy else -cost_side
                    if abs(ratio - want) > 1e-9 or abs(
                            (row.get("venue_fees_bps") or 0) - cost_side * 1e4) > 1e-6:
                        fills_bad += 1
            # the convention gap, DECOMPOSED and reported
            if bt is not None and pp is not None:
                gap_n += 1
                gap_above += (pp > bt)
                simple, delayed = [], []
                for k in range(dev_n, len(pos)):
                    i = rs.WARMUP + k
                    held = pos[k - 1] if k else 0
                    sr_ = (series[i][1] / series[i - 1][1] - 1) if held else 0.0
                    if pos[k] != held:
                        sr_ -= cost_side
                    simple.append(sr_)
                    held2 = pos[k - 2] if k > 1 else 0
                    dr = math.log(series[i][1] / series[i - 1][1]) if held2 else 0.0
                    if (pos[k - 1] if k else 0) != held2:
                        dr -= cost_side
                    delayed.append(dr)
                s_sr, d_sr = _sharpe(simple), _sharpe(delayed)
                if s_sr is not None:
                    conv_simple.append(s_sr - bt)
                if d_sr is not None:
                    conv_delay.append(d_sr - bt)
            if edge:
                if bt is not None and pp is not None:
                    bt_srs.append(bt); pp_srs.append(pp)
                    if bt > 0.5:
                        clear += 1
                        agree += (pp > 0)
                # I4 — the leak
                full = best_candidate(series, len(series))
                if full != cand0:
                    leak_n += 1
                    try:
                        pr.replay_window(strategy_id=f"L{w}", family=FAMILY, instrument="X",
                                         candidate=full, candidate_basis="full-series", series=series,
                                         dev_n=dev_n, cost_side=cost_side,
                                         positions=positions_for(series, full), regime_labels=labels,
                                         admissibility=adm, replay_store_dir=Path(td) / "replay")
                        # admitted: the plant. Measure the harm the refusal exists for.
                        net_full = rs.single_returns({"X": series}, FAMILY, full, 2 * cost_side)
                        if (_sharpe(net_full[dev_n:]) or -9) > (bt or -9):
                            leak_better += 1
                        res["I4"] = False
                    except pr.ReplayRefused:
                        pass
            else:
                null_n += 1
                if pp is not None:
                    null_pp.append(pp)
                asset = [math.log(series[rs.WARMUP + k + 1][1] / series[rs.WARMUP + k][1])
                         for k in range(dev_n, len(pos) - 1)]
                t = pr.timing_skill(positions=list(r.positions[:len(asset)]), asset_returns=asset,
                                    seed=args.seed + w, permutations=200)
                null_p_small += t["timing_beats_chance"]
            # I5 — both orderings on every world
            before = pr.admissibility(Reservation("X", "1d", "D01199", 1200, 900, "D00900", "2026-09-01", "mc"),
                                      first_look_on="2026-09-10", first_look_id="t")
            after = pr.admissibility(Reservation("X", "1d", "D01199", 1200, 900, "D00900", "2026-09-20", "mc"),
                                     first_look_on="2026-09-10", first_look_id="t")
            none = pr.admissibility(None, first_look_on="2026-09-10")
            if not (before.state == pr.ADMISSIBLE and after.state == pr.CONTAMINATED
                    and "2026-09-10" in after.reason and none.state == pr.UNRESERVED):
                adm_ok = False
            # I6 — the record, on the first world only (one path, two refusals)
            if w == 0:
                try:
                    pr.replay_window(strategy_id="LIVE", family=FAMILY, instrument="X", candidate=cand0,
                                     candidate_basis="pre-registered", series=series, dev_n=dev_n,
                                     cost_side=cost_side, positions=pos, regime_labels=labels,
                                     admissibility=adm, replay_store_dir=Path(td) / "data" / "tester")
                    store_refused = False
                except pr.ReplayRefused:
                    pass
                ledger = Path(td) / "pit_replays.jsonl"
                pr.record_replay(ledger, r, replay_on="2026-10-05")
                try:
                    pr.record_replay(ledger, r, replay_on="2026-10-06")
                    relook_refused = False
                except pr.ReplayRefused:
                    pass
                pr.record_replay(ledger, r, replay_on="2026-10-06", relook=True)

    res["I1"] = clear > 0 and agree / clear >= 0.90
    notes["I1"] = f"sign agrees on {agree}/{clear} edge worlds with backtest SR > 0.5"
    mean_bt = statistics.fmean(bt_srs) if bt_srs else float("nan")
    mean_pp = statistics.fmean(pp_srs) if pp_srs else float("nan")
    res["I2"] = fills_checked > 0 and fills_bad == 0
    notes["I2"] = (f"{fills_checked} fills read from the replay telemetry, {fills_bad} not worsened by "
                   f"exactly the declared side cost")
    notes["convention"] = (
        f"REPORTED, not asserted: paper Sharpe exceeds backtest on {gap_above}/{gap_n} worlds "
        f"(edge worlds: mean backtest SR {mean_bt:.3f}, mean paper SR {mean_pp:.3f}). Decomposed — "
        f"log->simple return convention {statistics.fmean(conv_simple):+.3f} mean "
        f"(min {min(conv_simple):+.3f}, max {max(conv_simple):+.3f}) and one extra bar of delay "
        f"{statistics.fmean(conv_delay):+.3f} mean (min {min(conv_delay):+.3f}, "
        f"max {max(conv_delay):+.3f}) — so the gap is NOT cost, and its sign is a property of the "
        f"cell, not of the engine" if conv_simple and conv_delay else "no comparable worlds")
    share = null_p_small / null_n if null_n else 1.0
    mean_null = statistics.fmean(null_pp) if null_pp else float("nan")
    res["I3"] = share <= 0.12 and abs(mean_null) <= 0.35
    notes["I3"] = f"null worlds: permutation p<0.05 on {null_p_small}/{null_n} ({share:.3f}); mean paper SR {mean_null:.3f}"
    if res["I4"]:
        notes["I4"] = f"full-series candidate refused on all {leak_n} worlds where it differed"
    else:
        notes["I4"] = (f"full-series candidate ADMITTED on {leak_n} worlds; it out-scored the honest "
                       f"candidate on {leak_better}/{leak_n} — the harm the refusal exists for")
    res["I5"] = adm_ok
    notes["I5"] = "before -> ADMISSIBLE, after -> CONTAMINATED naming the look, none -> UNRESERVED" if adm_ok \
        else "an ordering read wrong"
    res["I6"] = store_refused and relook_refused
    notes["I6"] = f"decision-time store refused: {store_refused}; free second look refused: {relook_refused}"
    return {"ok": all(res.values()), "invariants": res, "notes": notes, "worlds": args.worlds,
            "seed": args.seed}


def _with_plants(args):
    """Apply the plant at the module and return a restore callable."""
    saved = {}
    if args.plant_accept_full:
        saved["CANDIDATE_BASES"] = pr.CANDIDATE_BASES
        orig = pr.replay_window

        def admit_all(**kw):
            kw = dict(kw)
            if kw.get("candidate_basis") == "full-series":
                kw["candidate_basis"] = "dev-chosen"      # the plant: the leak relabelled
            return orig(**kw)
        saved["replay_window"] = orig
        pr.replay_window = admit_all
    if args.plant_ignore_dates:
        orig_adm = pr.admissibility

        def by_existence(reservation, **kw):
            a = orig_adm(reservation, **kw)
            if reservation is not None and a.state == pr.CONTAMINATED:
                return pr.Admissibility(pr.ADMISSIBLE, "reserved (by convention)", a.reserved_on,
                                        a.first_look_on, a.first_look_id, a.family_fixed_on, a.map_version)
            return a
        saved["admissibility"] = orig_adm
        pr.admissibility = by_existence
    if args.plant_live_store:
        saved["_refuse_decision_time_store"] = pr._refuse_decision_time_store
        pr._refuse_decision_time_store = lambda path: None
    if args.plant_free_relook:
        orig_rec = pr.record_replay
        saved["record_replay"] = orig_rec
        pr.record_replay = lambda path, result, **kw: orig_rec(path, result, **{**kw, "relook": True})
    if args.plant_nominal_cost:
        orig_rw = pr.replay_window
        saved["replay_window"] = orig_rw

        def nominal(**kw):
            # positive, so the engine's own refusal does not fire — the exact
            # shape of the G13 under-charge: a cost that is declared and not charged
            return orig_rw(**{**kw, "cost_side": 1e-12})
        pr.replay_window = nominal

    def restore():
        for k, v in saved.items():
            setattr(pr, k, v)
    return restore


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--worlds", type=int, default=120)
    ap.add_argument("--seed", type=int, default=SEED)
    for f in ("plant-accept-full", "plant-ignore-dates", "plant-live-store", "plant-free-relook",
              "plant-nominal-cost"):
        ap.add_argument(f"--{f}", action="store_true")
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--artifact", default=os.path.join(_ROOT, "artifacts", "mc_pit_replay.json"))
    args = ap.parse_args(argv)
    flags = ("plant_accept_full", "plant_ignore_dates", "plant_live_store", "plant_free_relook",
             "plant_nominal_cost")

    def one(ns):
        restore = _with_plants(ns)
        try:
            return run(ns)
        finally:
            restore()

    if args.all_plants:
        runs = {}
        for flag in (None, *flags):
            ns = argparse.Namespace(**vars(args))
            for f in flags:
                setattr(ns, f, f == flag)
            r = one(ns)
            runs[flag or "clean"] = r
            print(f"{(flag or 'clean'):20} {'GREEN' if r['ok'] else 'RED  '} "
                  f"{ {k: ('OK' if v else 'RED') for k, v in r['invariants'].items()} }")
            for k, ok in r["invariants"].items():
                if not ok:
                    print(f"      {k} RED: {r['notes'][k]}")
        verdict = runs["clean"]["ok"] and all(not r["ok"] for k, r in runs.items() if k != "clean")
        out = {"R24": R24, "runs": runs, "verdict": "GREEN with every plant RED" if verdict else "FAILED",
               "seed": args.seed, "worlds": args.worlds}
        Path(args.artifact).write_text(json.dumps(out, indent=1), encoding="utf-8")
        for k, v in runs["clean"]["notes"].items():
            print(f"  {k}: {v}")
        print(f"\n{out['verdict']} -> {args.artifact}")
        return 0 if verdict else 1

    r = one(args)
    for k, ok in r["invariants"].items():
        print(f"{k}  {'OK ' if ok else 'RED'}  {r['notes'][k]}")
    print("GREEN" if r["ok"] else "RED")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
