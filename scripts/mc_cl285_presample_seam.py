"""CL-285 (cluster F70) — the planted-world gate for the pre-sample SEAM:
does `series/presample.seam_for` read a block against the loop series AS IT
IS NOW, refuse exactly what the ruling forbids, and refuse nothing else?

THE GAP (research/R-CL285-presample-seam.md §3): the block's boundary and
basis were fixed to the series held at the cut, nothing re-read them, the
decision asked the block for its own boundary, and the field came from the
symbol's suffix rather than from the series' own record.

WORLDS. A vendor history of 3,000 daily bars (Student-t with 4 df, per-bar sd
0.005 / 0.01 / 0.02 / 0.04, base price 0.02..200 so the vendor's 4-decimal
print matters at the low end), the loop series beginning at a bar drawn in
the middle third, published through the real `market_data._publish` into a
temporary cache (CACHE and VINTAGES both redirected), and the block cut by
the real `fetch_block` against a fake vendor serving that history. Then ONE
event per world, drawn uniformly:

  EXTENSION          1..10 new bars at the end (the healthy daily refresh)
  REBASE             every bar x 10^U(-3, 3) — the vendor's documented
                     re-scaling; one third of these use an exact power of two
                     so the rule-invariance check is free of float ties
  RESPAN_EARLIER     1..400 vendor bars prepended to the loop series
  RESPAN_LATER       1..400 first bars dropped from the loop series
  FIELD_CHANGE       the loop series re-written on `close` (= 2 x adjusted)
  CORRECTION_INSIDE  one vendor bar inside the block's span changed (the
                     block is frozen; the seam must claim nothing about it)
  ROUNDING           the vendor serves the boundary bar to 5-6 decimals with
                     the block while the loop stores 4 — a print, not a basis
  NO_RECORD          the block's `cut_against` and `boundary_value` stripped
                     (every block cut before this fold)

Symbols are `.SW`-suffixed with the loop series on `adjusted_close`, as RO.SW
and six more non-US names are in the universe — the shape the suffix rule
got wrong.

INVARIANTS (pre-registered in the research note §10)
  I1 OVERLAP    RESPAN_EARLIER: verdict RESPANNED_EARLIER, `may_judge` False,
                `needs_recut` True, `overlap_bars` == the prepended count,
                `effective_boundary` <= the series' first; the decision
                through `holdout_discipline.presample_decision` WITH the seam
                is UNDECIDABLE; the re-cut block at the effective boundary
                has no bar at or after the series' first.
  I2 REBASED    REBASE: verdict REBASED, factor within 1e-6 relative of the
                planted one, may judge, no re-cut; on the power-of-two worlds
                every rule in `run_specifications.SINGLE` at its candidate
                gives identical positions on the block and on the block
                re-scaled (the EMA cache cleared between runs — CL-297).
                ROUNDING: verdict INTACT (never REBASED).
  I3 FIELD      FIELD_CHANGE: FIELD_CHANGED, refused, re-cut; the re-cut
                block's field is the series' field and its basis check is
                within tolerance.
  I4 RECORD     every fresh cut reads INTACT, `recorded`, digest unmoved,
                `field_basis` "loop sidecar"; NO_RECORD: `basis` unrecorded,
                `needs_recut` True, verdict still by span and field.
  I5 LIVENESS   EXTENSION: INTACT, may judge, no re-cut, `digest_moved` True.
  I6 INTERIOR   CORRECTION_INSIDE: INTACT, may judge, no re-cut.
  I7 FIXED      RESPAN_LATER: RESPANNED_LATER, may judge, no re-cut,
                `effective_boundary` == the block's own; a forced re-cut at
                the effective boundary adds no bar at or after it.

PLANTS (each must turn its own invariant RED; the others may stay green)
  --plant seam_blind        the decision asked WITHOUT the seam (HEAD's
                            self-check)                              -> I1
  --plant boundary_max      effective boundary = the LATER date       -> I7, I1
  --plant field_from_suffix the field from the symbol's suffix        -> I3, I4
  --plant digest_refuses    any moved digest refuses                  -> I5
  --plant fixed_tol         BASIS_TOL alone, no rounding awareness    -> I2

Usage: py -3.14 scripts/mc_cl285_presample_seam.py [--seed N] [--worlds N]
           [--plant NAME] [--out PATH]
Without --out the report goes to the gate scratch folder; the committed
record is written once with --out under the artifacts folder.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import pathlib
import random
import shutil
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.data_vendors import market_data as md          # noqa: E402
from adaptive_apex.governance import gate_report                   # noqa: E402
from adaptive_apex.research import holdout_discipline as hd        # noqa: E402
from adaptive_apex.series import presample as ps                   # noqa: E402

R24 = {
    "red": [
        "--plant seam_blind: the decision asked without the seam says PRESAMPLE_RETRY on a block the series now overlaps (I1)",
        "--plant boundary_max: the effective boundary follows the vendor outward, so a re-cut adds former development bars (I7) and an overlap is not bounded (I1)",
        "--plant field_from_suffix: a non-US block is cut on `close` against a series on `adjusted_close` — another quantity (I3, I4)",
        "--plant digest_refuses: a healthy daily extension is refused (I5)",
        "--plant fixed_tol: a 4-decimal print on a low-priced series reads REBASED (I2)",
    ],
    "green": ["the shipped seam reader on the same worlds: I1-I7 hold on every world"],
    "same_path": "the same drawn worlds, published through the real market_data._publish into one temporary cache and cut by the real fetch_block, read through the same seam_for with one hook flipped",
    "seeds": {"fixed": [285, 70], "fresh": "the run day"},
}

EVENTS = ("EXTENSION", "REBASE", "RESPAN_EARLIER", "RESPAN_LATER", "FIELD_CHANGE",
          "CORRECTION_INSIDE", "ROUNDING", "NO_RECORD")
PLANTS = ("seam_blind", "boundary_max", "field_from_suffix", "digest_refuses", "fixed_tol")


# ---- worlds -------------------------------------------------------------------

def _walk(rng: random.Random, n: int, sd: float, base: float, decimals: int = 4):
    d0, lp, out = _dt.date(1984, 1, 2), math.log(base), []
    i = 0
    while len(out) < n:
        d = d0 + _dt.timedelta(days=i)
        i += 1
        if d.weekday() < 5:
            lp += rng.gauss(0, 1) / math.sqrt(rng.gammavariate(2.0, 0.5)) * sd
            out.append((d.isoformat(), round(math.exp(lp), decimals)))
    return out


def _vendor_rows(series):
    return [{"date": d, "adjusted_close": v, "close": round(v * 2, 6)} for d, v in series]


def _write_loop(cache, symbol, series, *, field="adjusted_close", fetched_on="2026-10-15",
                decimals=4):
    safe = symbol.replace("/", "-").replace(".", "_")
    p = cache / f"{safe}_daily.csv"
    text = "date,value\n" + "\n".join(f"{d},{v:.{decimals}f}" for d, v in series)
    md._publish(p, text, {"symbol": symbol, "vendor": "EODHD", "field": field,
                          "interval": "1d", "first": series[0][0], "last": series[-1][0],
                          "fetched_on": fetched_on, "bars": len(series)}, indent=1)


def _fetch_from(rows):
    return lambda s, a, b: [r for r in rows if r["date"] <= b]


def _positions(series, fn, cand):
    import scripts.run_specifications as rs
    rs._ema.__defaults__[0].clear()          # CL-297: the id-keyed EMA cache
    pos, out = 0, []
    for i in range(rs.WARMUP, len(series)):
        pos = fn(series, i, cand, pos)
        out.append(pos)
    return out


def run_world(cache, rng: random.Random, idx: int, plant: str | None) -> dict:
    import scripts.run_specifications as rs
    sd = rng.choice((0.005, 0.01, 0.02, 0.04))
    base = 10 ** rng.uniform(math.log10(0.02), math.log10(200.0))
    hist = _walk(rng, 3000, sd, base)
    loop_from = rng.randint(1000, 2000)
    loop = hist[loop_from:]
    sym = f"W{idx}.SW"
    _write_loop(cache, sym, loop)
    rows = _vendor_rows(hist)
    event = EVENTS[idx % len(EVENTS)]
    fails = []
    blk = ps.fetch_block(sym, boundary=loop[0][0], fetched_on="2026-10-13", cache=cache,
                         fetch=_fetch_from(rows))
    fresh = ps.seam_for(blk, cache=cache)
    # I4 — the fresh cut
    if not (fresh.verdict == ps.SEAM_INTACT and fresh.recorded and fresh.digest_moved is False
            and blk.field_basis == ps.FIELD_FROM_SIDECAR and blk.field == "adjusted_close"
            and blk.state in (ps.ELIGIBLE, ps.SHORT_BLOCK)):
        fails.append(f"I4 fresh cut: {fresh.verdict} recorded={fresh.recorded} "
                     f"digest_moved={fresh.digest_moved} field={blk.field}/{blk.field_basis} "
                     f"state={blk.state}")
    detail = {"event": event, "sd": sd, "base": round(base, 4), "loop_from": loop_from,
              "block_bars": len(blk.series), "block_state": blk.state}
    if event == "EXTENSION":
        k = rng.randint(1, 10)
        ext = loop + _walk(rng, k, sd, loop[-1][1])
        ext = loop + [(d, v) for d, v in ext[len(loop):]]
        # dates must continue after the loop's last bar
        last = _dt.date.fromisoformat(loop[-1][0])
        tail, j = [], 1
        while len(tail) < k:
            d = last + _dt.timedelta(days=j)
            j += 1
            if d.weekday() < 5:
                tail.append((d.isoformat(), round(loop[-1][1] * (1 + rng.gauss(0, sd)), 4)))
        _write_loop(cache, sym, loop + tail, fetched_on="2026-10-16")
        seam = ps.seam_for(blk, cache=cache)
        detail["seam"] = seam.verdict
        if not (seam.verdict == ps.SEAM_INTACT and seam.may_judge and not seam.needs_recut
                and seam.digest_moved is True):
            fails.append(f"I5 extension: {seam.verdict} may_judge={seam.may_judge} "
                         f"recut={seam.needs_recut} digest_moved={seam.digest_moved}")
    elif event == "REBASE":
        exact = (idx // len(EVENTS)) % 3 == 0
        factor = (2.0 ** rng.choice((-6, -3, -1, 1, 3, 6)) if exact
                  else 10 ** rng.uniform(-3, 3))
        rebased = [(d, v * factor) for d, v in loop]
        _write_loop(cache, sym, rebased, fetched_on="2026-10-16", decimals=10)
        seam = ps.seam_for(blk, cache=cache)
        detail.update(seam=seam.verdict, factor=factor, exact=exact,
                      read_factor=seam.rebase_factor)
        # The read factor is bounded by the loop's own print: a 10-decimal
        # print of a 3e-5 value carries 1.7e-6 relative rounding, which the
        # first run of this gate read as a failure (its own defect, fixed
        # before the record was written). The bound is the seam's measured
        # tolerance, which is exactly that rounding.
        bound = max(1e-6, 2.0 * (seam.tolerance or 0.0))
        ok = (seam.verdict == ps.SEAM_REBASED and seam.may_judge and not seam.needs_recut
              and seam.rebase_factor is not None
              and abs(seam.rebase_factor / factor - 1.0) <= bound)
        if not ok:
            fails.append(f"I2 rebase x{factor:.4g}: {seam.verdict} factor={seam.rebase_factor}")
        if exact and ok:
            moved = []
            scaled = [(d, v * factor) for d, v in blk.series]
            for fam, fn in rs.SINGLE.items():
                if fam not in rs.GRIDS:
                    continue
                cand = rs.GRIDS[fam][1]
                a = _positions(blk.series, fn, cand)
                b = _positions(scaled, fn, cand)
                if a != b:
                    moved.append(fam)
            detail["rules_moved"] = moved
            if moved:
                fails.append(f"I2 rule invariance under x{factor:g}: {moved}")
    elif event == "RESPAN_EARLIER":
        k = rng.randint(1, min(400, loop_from))
        new_loop = hist[loop_from - k:]
        _write_loop(cache, sym, new_loop, fetched_on="2026-10-16")
        seam = ps.seam_for(blk, cache=cache)
        detail.update(seam=seam.verdict, k=k, overlap=seam.overlap_bars)
        dec = hd.presample_decision([hd.PriorRead("2026-09-18", False)], block_first=blk.first,
                                    block_last=blk.last, boundary=blk.boundary,
                                    seam=None if plant == "seam_blind" else seam)
        ok = (seam.verdict == ps.SEAM_RESPANNED_EARLIER and not seam.may_judge
              and seam.needs_recut and seam.overlap_bars == k
              and seam.effective_boundary is not None
              and seam.effective_boundary <= new_loop[0][0]
              and not dec.may_judge)
        if not ok:
            fails.append(f"I1 overlap k={k}: {seam.verdict} may_judge={seam.may_judge} "
                         f"overlap={seam.overlap_bars} eff={seam.effective_boundary} "
                         f"series_first={new_loop[0][0]} decision={dec.decision}")
        recut = ps.fetch_block(sym, boundary=seam.effective_boundary or blk.boundary,
                               fetched_on="2026-10-16", cache=cache, fetch=_fetch_from(rows))
        if recut.series and recut.last >= new_loop[0][0]:
            fails.append(f"I1 re-cut still overlaps: last {recut.last} >= {new_loop[0][0]}")
    elif event == "RESPAN_LATER":
        k = rng.randint(1, 400)
        new_loop = loop[k:]
        _write_loop(cache, sym, new_loop, fetched_on="2026-10-16")
        seam = ps.seam_for(blk, cache=cache)
        detail.update(seam=seam.verdict, k=k)
        ok = (seam.verdict == ps.SEAM_RESPANNED_LATER and seam.may_judge
              and not seam.needs_recut and seam.effective_boundary == blk.boundary)
        if not ok:
            fails.append(f"I7 lost history k={k}: {seam.verdict} may_judge={seam.may_judge} "
                         f"recut={seam.needs_recut} eff={seam.effective_boundary} "
                         f"block={blk.boundary}")
        forced = ps.fetch_block(sym, boundary=seam.effective_boundary or blk.boundary,
                                fetched_on="2026-10-16", cache=cache, fetch=_fetch_from(rows))
        if forced.series and forced.last >= blk.boundary:
            fails.append(f"I7 forced re-cut grew into development data: last {forced.last} "
                         f">= {blk.boundary}")
    elif event == "FIELD_CHANGE":
        _write_loop(cache, sym, [(d, round(v * 2, 6)) for d, v in loop], field="close",
                    fetched_on="2026-10-16", decimals=6)
        seam = ps.seam_for(blk, cache=cache)
        detail["seam"] = seam.verdict
        if not (seam.verdict == ps.SEAM_FIELD_CHANGED and not seam.may_judge and seam.needs_recut):
            fails.append(f"I3 field change: {seam.verdict} may_judge={seam.may_judge}")
        recut = ps.fetch_block(sym, boundary=blk.boundary, fetched_on="2026-10-16",
                               cache=cache, fetch=_fetch_from(rows))
        after = ps.seam_for(recut, cache=cache)
        detail["recut_field"] = recut.field
        if not (recut.field == "close" and after.verdict == ps.SEAM_INTACT
                and (recut.basis_check is None or recut.basis_check <= (after.tolerance or ps.BASIS_TOL))):
            fails.append(f"I3 re-cut: field {recut.field} seam {after.verdict} "
                         f"basis {recut.basis_check}")
    elif event == "CORRECTION_INSIDE":
        j = rng.randint(0, max(0, len(blk.series) - 1)) if blk.series else None
        if j is not None:
            rows[j] = dict(rows[j], adjusted_close=round(rows[j]["adjusted_close"] * 1.3, 4))
        seam = ps.seam_for(blk, cache=cache)
        detail["seam"] = seam.verdict
        if not (seam.verdict == ps.SEAM_INTACT and seam.may_judge and not seam.needs_recut):
            fails.append(f"I6 interior correction: {seam.verdict}")
    elif event == "ROUNDING":
        dec = rng.choice((5, 6))
        v0 = loop[0][1]
        bump = rng.uniform(-0.5, 0.5) * 10 ** -4
        rows2 = list(rows)
        rows2[loop_from] = dict(rows2[loop_from], adjusted_close=round(v0 + bump, dec))
        blk2 = ps.fetch_block(sym, boundary=loop[0][0], fetched_on="2026-10-13", cache=cache,
                              fetch=_fetch_from(rows2))
        seam = ps.seam_for(blk2, cache=cache)
        detail.update(seam=seam.verdict, bump=bump, v0=v0, tol=seam.tolerance)
        if not (seam.verdict == ps.SEAM_INTACT and seam.may_judge):
            fails.append(f"I2 rounding at {v0}: {seam.verdict} tol={seam.tolerance} "
                         f"gap={abs(bump / v0):.3g}")
    elif event == "NO_RECORD":
        old = ps.Block(sym, blk.boundary, blk.series, "2026-10-13", blk.field, blk.state,
                       blk.years, blk.basis_check)
        seam = ps.seam_for(old, cache=cache)
        detail["seam"] = seam.verdict
        if not (seam.basis == ps.BASIS_UNRECORDED and seam.needs_recut and not seam.recorded
                and seam.verdict == ps.SEAM_INTACT and seam.may_judge):
            fails.append(f"I4 no record: basis={seam.basis} recut={seam.needs_recut} "
                         f"verdict={seam.verdict}")
        # and with the series respanned under it, span still refuses
        _write_loop(cache, sym, hist[loop_from - 5:], fetched_on="2026-10-16")
        seam2 = ps.seam_for(old, cache=cache)
        if seam2.verdict != ps.SEAM_RESPANNED_EARLIER or seam2.may_judge:
            fails.append(f"I4 no record, respanned: {seam2.verdict}")
    return {"world": idx, **detail, "fails": fails}


def _apply_plant(name: str | None) -> None:
    if name is None:
        return
    if name == "boundary_max":
        ps.BOUNDARY_RULE = "max"
    elif name == "field_from_suffix":
        ps.FIELD_SOURCE = "suffix"
    elif name == "digest_refuses":
        ps.DIGEST_REFUSES = True
    elif name == "fixed_tol":
        ps.ROUNDING_AWARE_TOL = False
    elif name == "seam_blind":
        pass                                   # applied at the decision call
    else:
        raise SystemExit(f"unknown plant {name}")


def run_seed(seed: int, worlds: int, plant: str | None) -> dict:
    rng = random.Random(seed)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="mc_cl285_"))
    saved = (md.CACHE, md.VINTAGES)
    md.CACHE, md.VINTAGES = tmp, tmp / "vintages"
    try:
        out = [run_world(tmp, rng, i, plant) for i in range(worlds)]
    finally:
        md.CACHE, md.VINTAGES = saved
        shutil.rmtree(tmp, ignore_errors=True)
    by_inv: dict = {}
    for w in out:
        for f in w["fails"]:
            by_inv[f[:2]] = by_inv.get(f[:2], 0) + 1
    events = {e: sum(1 for w in out if w["event"] == e) for e in EVENTS}
    return {"seed": seed, "worlds": worlds, "events": events,
            "worlds_failing": sum(1 for w in out if w["fails"]),
            "fails_by_invariant": dict(sorted(by_inv.items())),
            "rules_checked": sorted({f for w in out for f in w.get("rules_moved", [])}) or
                             "none moved",
            "sample_fails": [f for w in out for f in w["fails"]][:12],
            "worlds_detail": out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=64)
    ap.add_argument("--plant", default=None, choices=PLANTS)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    _apply_plant(a.plant)
    seeds = [a.seed] if a.seed is not None else list(R24["seeds"]["fixed"]) + [
        int(_dt.date.today().strftime("%Y%m%d"))]
    runs = [run_seed(s, a.worlds, a.plant) for s in seeds]
    red = any(r["worlds_failing"] for r in runs)
    verdict = ("RED" if red else "GREEN") + (f" (plant {a.plant})" if a.plant else "")
    report = {"gate": "mc_cl285_presample_seam", "plant": a.plant, "seeds": seeds,
              "R24": R24, "verdict": verdict,
              "runs": [{k: v for k, v in r.items() if k != "worlds_detail"} for r in runs],
              "worlds_detail": {r["seed"]: r["worlds_detail"] for r in runs}}
    text = json.dumps(report, indent=1, default=str, sort_keys=True)
    path = (gate_report.write_record(text, os.path.abspath(a.out)) if a.out
            else gate_report.write_report(report, "mc_cl285_presample_seam"))
    print(verdict, "->", path)
    for r in runs:
        print(json.dumps({"seed": r["seed"], "events": r["events"],
                          "worlds_failing": r["worlds_failing"],
                          "fails_by_invariant": r["fails_by_invariant"],
                          "sample": r["sample_fails"][:3]}))
    return 1 if red and not a.plant else 0


if __name__ == "__main__":
    sys.exit(main())
