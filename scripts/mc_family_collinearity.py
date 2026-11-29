r"""MC gate for `adaptive_apex/research/family_collinearity.py` — CL-60's first
unreproduced figure, reproduced, with the controls the figure never had.

    py -3.14 scripts/mc_family_collinearity.py --all-plants   # clean GREEN + every plant RED
    py -3.14 scripts/mc_family_collinearity.py --real         # also re-measure CL-18 on the cache
    py -3.14 scripts/mc_family_collinearity.py --plant-covariance
    py -3.14 scripts/mc_family_collinearity.py --plant-pad-short-streams
    py -3.14 scripts/mc_family_collinearity.py --plant-ceiling-at-n

WHAT THIS GATE IS FOR. Fault row CL-60: *"A measurement that cannot be re-run
is a recollection with digits. Each of the four should become a
`scripts/mc_*.py` with a seed, an artifact, and a planted control (an
edge-free world), so the figures on CL-18, CL-45, CL-51 and CL-57 can go
stale VISIBLY."* This is CL-18's.

THE SIX INVARIANTS, each on a world whose TRUE breadth is known
================================================================
  I1  SIXTEEN BETS READ AS SIXTEEN. On the independent world PR >= 15.0 of 16.
  I2  ONE BET READS AS ONE. On the one-factor world PR <= 1.1.
  I3  THE CLUSTERED SAMPLE LANDS ON ITS OWN ARITHMETIC. |sample PR - the
      closed-form PR of the TRUE matrix| <= 0.35. The comparison is against
      arithmetic, not against a second simulation.
  I4  SCALE INVARIANCE, EXACTLY. Multiplying one stream by 1000 moves PR by
      less than 1e-9. This is the property that separates a correlation
      measurement from a covariance one and it is exact, not approximate —
      so it is an invariant and not a tolerance.
  I5  THE FIGURE IS COMPUTED ON THE OVERLAP. On a ragged world the reported
      bar count equals the SHORTEST stream's length. Padding the short
      streams instead dilutes every correlation they enter and reads as
      diversification; measured on this gate's own worlds the dilution is
      worth up to +0.56 bets, which is why the check is the structural one
      (the bar count) and not the magnitude — a magnitude bar at this size
      would miss mild raggedness, and a plant with an undeclared domain is
      the L09 `persistence_guard` lesson.
  I6  THE NOISE CEILING IS MEASURED, NOT ASSUMED TO BE N. On a SHORT window
      (T=24, N=16) an independent set must read INDISTINGUISHABLE. Measured
      here: pure noise at that shape produces PR 9.70 +/- 0.27, so a reader
      comparing against N=16 would call an independent set 6.6 bets of
      collinearity. At T=3300 the ceiling is 15.93 and the distinction looks
      pedantic; at T=24 it is the whole answer.

WHAT THE REAL MEASUREMENT DOES AND DOES NOT ASSERT (`--real`)
==============================================================
`--real` re-measures CL-18 on the cached series and prints the drift against
the row's figures. **The real table is REPORTED and never asserted.** The
cache grows daily, so an invariant on its level would fail for the one reason
that is not a defect — the figure going stale is the thing CL-60 asks to be
made visible, not a condition to alarm on. The pit_replay I2 precedent is the
rule here: assert what is checkable, report what is not, and never write an
invariant that is false by construction.

R1 — PROVENANCE OF EVERY FIGURE IN THIS FILE: derived from data, on this
machine, by this gate; the planted worlds' truth is arithmetic
(`analytic_clustered_pr`), the ceilings are simulated at a declared seed, and
the real table comes from `data/cache/`. The statistic's sources are in the
module's own docstring.

DETERMINISM: one seed, threaded; no clock; nothing seeded from a string hash.
Run it twice and diff the artifact — the L09 lesson, and `--twice` does it.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import pathlib
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import family_collinearity as fc  # noqa: E402

R24 = {
    "red": [
        "--plant-covariance: the spectrum is taken from the COVARIANCE "
        "matrix instead of the correlation matrix. I4 RED exactly (scale "
        "invariance is lost), and I1/I3 RED by magnitude — the independent "
        "world reads 3.38 of 16 because the high-variance streams become "
        "the whole book.",
        "--plant-pad-short-streams: ragged streams are zero-padded to the "
        "longest length instead of truncated to the overlap. I5 RED on "
        "every ragged world (the reported bar count becomes the longest).",
        "--plant-ceiling-at-n: the noise ceiling is asserted to be N "
        "rather than measured at the same (N, T). I6 RED on the "
        "short-window world, which then reads COLLINEAR.",
    ],
    "green": [
        "the same worlds, the same seed, no flag: I1-I6 OK and exit 0.",
    ],
    "same_path": (
        "`family_collinearity.correlation_matrix` / `noise_ceiling` / "
        "`verdict` are the shipped functions; a plant rebinds exactly one of "
        "them at the module and restores it in a finally block, and plant "
        "and twin consume the identical planted worlds at the identical seed."
    ),
    "seeds": {"fixed": [20261008], "fresh": "--seed, run on the day"},
}

N_STREAMS = 16
LONG_BARS = 3300
SHORT_BARS = 24
CLUSTERS = (4, 3, 3, 2, 2, 2)
WITHIN, ACROSS = 0.85, 0.35
CEILING_DRAWS = 24

#: CL-18's figures, quoted from the register row of 2026-09-26, so the drift
#: is against the record and not against a recollection of it.
CL18_CITED = {"AMD": 4.48, "BTC": 4.04, "EURUSD": 4.74, "SPY": 4.40,
              "XAUUSD": 4.45}
#: The cache stems behind each label CL-18 names.
CL18_STEMS = {"AMD": "AMD_US", "BTC": "BTC-USD_CC", "EURUSD": "EURUSD_FOREX",
              "SPY": "SPY_US", "XAUUSD": "XAUUSD_FOREX"}

_ORIG_CORR = fc.correlation_matrix
_ORIG_CEILING = fc.noise_ceiling


# ---- the plants ----------------------------------------------------------
def _covariance_matrix(streams):
    """The plant: the covariance spectrum, which is not scale free."""
    names = sorted(streams)
    length = min(len(streams[k]) for k in names)
    cols = [list(streams[k])[:length] for k in names]
    n = len(names)
    out = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            x, y = cols[i], cols[j]
            mx = sum(x) / length
            my = sum(y) / length
            out[i][j] = sum((x[t] - mx) * (y[t] - my)
                            for t in range(length)) / (length - 1)
    return names, out, length


def _padded_matrix(streams):
    """The plant: zero-pad the short streams instead of truncating."""
    names = sorted(streams)
    longest = max(len(streams[k]) for k in names)
    padded = {k: list(streams[k]) + [0.0] * (longest - len(streams[k]))
              for k in names}
    return _ORIG_CORR(padded)


def _ceiling_at_n(n_streams, n_bars, seed, draws=CEILING_DRAWS):
    """The plant: assume pure noise reads exactly N at every window length."""
    return fc.NoiseCeiling(n_streams=n_streams, n_bars=n_bars, draws=draws,
                           mean_pr=float(n_streams), sd_pr=0.0,
                           min_pr=float(n_streams), seed=seed)


# ---- the worlds and the invariants ---------------------------------------
def run_invariants(seed: int) -> dict:
    """Every invariant on its own world. Returns the record; asserts nothing."""
    notes: dict = {}
    failed: list = []

    ind = fc.planted_streams("independent", N_STREAMS, LONG_BARS, seed=seed)
    b_ind = fc.measure("independent", ind)
    notes["I1"] = (f"independent, T={b_ind.n_bars}: PR="
                   f"{b_ind.participation_ratio:.3f} of {N_STREAMS}")
    if not b_ind.participation_ratio >= 15.0:
        failed.append("I1")

    one = fc.planted_streams("one_factor", N_STREAMS, LONG_BARS, seed=seed + 1)
    b_one = fc.measure("one_factor", one)
    notes["I2"] = (f"one factor, T={b_one.n_bars}: PR="
                   f"{b_one.participation_ratio:.3f}")
    if not b_one.participation_ratio <= 1.1:
        failed.append("I2")

    clu = fc.planted_streams("clustered", N_STREAMS, LONG_BARS, seed=seed + 2,
                             clusters=CLUSTERS, within=WITHIN, across=ACROSS)
    b_clu = fc.measure("clustered", clu)
    analytic = fc.analytic_clustered_pr(CLUSTERS, WITHIN, ACROSS)
    gap = abs(b_clu.participation_ratio - analytic)
    notes["I3"] = (f"clustered {CLUSTERS} within {WITHIN} across {ACROSS}: "
                   f"sample PR={b_clu.participation_ratio:.3f} against the "
                   f"closed form {analytic:.3f}, gap {gap:.3f}")
    if not gap <= 0.35:
        failed.append("I3")

    breaches = {k: fc.scale_invariance_breach(v)
                for k, v in (("independent", ind), ("one_factor", one),
                             ("clustered", clu))}
    worst = max(breaches.values())
    notes["I4"] = (f"rescaling one stream by 1000x moves PR by at most "
                   f"{worst:.2e} across the three worlds")
    if not worst < 1e-9:
        failed.append("I4")

    rag = fc.planted_streams("clustered", N_STREAMS, LONG_BARS, seed=seed + 3,
                             clusters=CLUSTERS, ragged=True)
    b_rag = fc.measure("clustered/ragged", rag)
    shortest = min(len(v) for v in rag.values())
    longest = max(len(v) for v in rag.values())
    notes["I5"] = (f"ragged world: streams span {shortest}..{longest} bars; "
                   f"the figure reports {b_rag.n_bars}")
    if b_rag.n_bars != shortest:
        failed.append("I5")

    short = fc.planted_streams("independent", N_STREAMS, SHORT_BARS,
                               seed=seed + 4)
    b_short = fc.measure("independent/short", short)
    ceil_short = fc.noise_ceiling(N_STREAMS, b_short.n_bars, seed=seed + 5,
                                  draws=CEILING_DRAWS)
    v_short = fc.verdict(b_short, ceil_short)
    notes["I6"] = (f"independent at T={SHORT_BARS}: PR="
                   f"{b_short.participation_ratio:.3f}, measured noise "
                   f"ceiling {ceil_short.mean_pr:.3f} +/- "
                   f"{ceil_short.sd_pr:.3f} (min {ceil_short.min_pr:.3f}) -> "
                   f"{v_short.state}")
    if v_short.state != "INDISTINGUISHABLE":
        failed.append("I6")

    # reported, never asserted: the clustered world at the same short window
    # must still read COLLINEAR, so I6 is not satisfied by a ceiling that
    # declares everything indistinguishable.
    clu_short = fc.measure(
        "clustered/short",
        fc.planted_streams("clustered", N_STREAMS, SHORT_BARS, seed=seed + 6,
                           clusters=CLUSTERS))
    v_clu_short = fc.verdict(clu_short, ceil_short)
    notes["I6b"] = (f"the same ceiling still calls the clustered world "
                    f"{v_clu_short.state} at T={SHORT_BARS} "
                    f"(PR={clu_short.participation_ratio:.3f}) — I6 is not "
                    f"met by a ceiling that calls everything quiet")
    if v_clu_short.state != "COLLINEAR":
        failed.append("I6b")

    bound_breaches = []
    for b in (b_ind, b_one, b_clu, b_rag, b_short, clu_short):
        bound_breaches += [f"{b.label}: {w}" for w in fc.bounds_hold(b)]
    notes["bounds"] = (f"PR and ENB inside (0, {N_STREAMS}] on all six "
                       f"worlds" if not bound_breaches
                       else "; ".join(bound_breaches))
    if bound_breaches:
        failed.append("bounds")

    return {
        "ok": not failed,
        "failed": failed,
        "notes": notes,
        "worlds": {
            "independent": b_ind.as_dict(),
            "one_factor": b_one.as_dict(),
            "clustered": b_clu.as_dict(),
            "clustered_ragged": b_rag.as_dict(),
            "independent_short": b_short.as_dict(),
            "clustered_short": clu_short.as_dict(),
        },
        "analytic_clustered_pr": round(analytic, 4),
        "scale_breaches": {k: f"{v:.3e}" for k, v in breaches.items()},
        "short_window_verdicts": [v_short.as_dict(), v_clu_short.as_dict()],
    }


# ---- the real measurement, reported ---------------------------------------
def _cached_source(stem: str, cache_dir: str):
    """The NEWEST ADJUSTED cached source for `stem`, with what it passed over
    (`series/adjusted_source.resolve`). CL-259 (2026-10-15): this function
    used to prefer `<stem>_ohlcv.csv` whenever it existed — the order
    `research/held_book.load_adjusted_series` applies under R-A1 — and that
    file is a one-off fetch nothing refreshes, so AMD read through 2026-09-01
    and BTC through 2026-09-02 while their daily files were current. The
    resolver reads adjustedness from each file's own record and takes the
    newest adjusted one; a raw file is never chosen while an adjusted one
    exists. `held_book` and `measure_strategy_metrics` keep the old order on
    the money path, logged as their own fault."""
    from adaptive_apex.series import adjusted_source
    return adjusted_source.resolve(stem, cache_dir)


def _cached_series(stem: str, cache_dir: str):
    """(date, close) rows from the newest adjusted source — `_cached_source`'s
    rows, kept as the one-line reader the gates and `tools/breadth.py` call
    (and tests monkeypatch)."""
    return _cached_source(stem, cache_dir).rows


def real_measurement(seed: int, cache_dir: str = "data/cache") -> dict:
    """CL-18 re-measured: the 16 EFFECTS rules at their fixed candidates, on
    the cached adjusted-close series, gross of cost.

    THE METHOD IS RECOVERED, NOT GUESSED: it reproduces four of the row's five
    figures to 0.01 and both of its named pairs to three decimals, which is
    the evidence that this is the measurement the row describes. The fifth is
    the drift and is printed as such.
    """
    import scripts.run_specifications as rs
    from scripts.loop_background import EFFECTS

    rows = []
    for label, stem in sorted(CL18_STEMS.items()):
        series = _cached_series(stem, cache_dir)
        if len(series) < rs.WARMUP + 100:
            rows.append({"label": label, "stem": stem, "state": "SERIES ABSENT",
                         "bars": len(series)})
            continue
        streams = {}
        refused = {}
        for _family, rule in EFFECTS:
            _grid, candidate = rs.GRIDS[rule]
            try:
                streams[rule] = rs.single_returns({stem: series}, rule,
                                                  candidate, 0.0)
            except Exception as exc:                      # noqa: BLE001
                refused[rule] = f"{type(exc).__name__}: {exc}"
        # F13 (2026-10-13, CL-220): a stream with NO EXPOSURE is not a
        # bet. `_pearson` reads a constant stream as correlation 0 — right for
        # a mean pairwise correlation (`sim_calibration`), wrong for a count of
        # independent directions: `dead_cat` is flat on EURUSD, SPY and XAUUSD
        # and added ~0.8 to the rank as a "perfectly independent" family. It
        # is excluded and named here, as `breadth_admission.prepare` does.
        length = min(len(v) for v in streams.values()) if streams else 0
        excluded = sorted(k for k, v in streams.items()
                          if len(set(list(v)[:length])) <= 1)
        streams = {k: v for k, v in streams.items() if k not in excluded}
        if len(streams) < 2:
            rows.append({"label": label, "stem": stem, "state": "NO STREAMS",
                         "refused": refused, "excluded_no_exposure": excluded})
            continue
        b = fc.measure(label, streams, cost=0.0)
        ceiling = fc.noise_ceiling(b.n_streams, b.n_bars, seed=seed,
                                   draws=CEILING_DRAWS)
        v = fc.verdict(b, ceiling)
        cited = CL18_CITED.get(label)
        rows.append({
            "label": label, "stem": stem, "state": "MEASURED",
            "refused": refused, "excluded_no_exposure": excluded,
            "breadth": b.as_dict(),
            "verdict": v.as_dict(),
            "cl18_cited_pr": cited,
            "drift_vs_cl18": (None if cited is None
                              else round(b.participation_ratio - cited, 4)),
        })
    return {"run": "real", "seed": seed, "cache_dir": cache_dir, "rows": rows}


def print_real(rec: dict) -> None:
    print("\nCL-18 RE-MEASURED (reported, never asserted — the cache grows "
          "daily and the figure going stale VISIBLY is the point)")
    print(f"  {'label':8s}{'bars':>7s}{'PR':>8s}{'cited':>8s}{'drift':>8s}"
          f"{'ENB':>8s}{'top%':>7s}{'rho_eq':>8s}  verdict / strongest pair")
    for row in rec["rows"]:
        if row["state"] != "MEASURED":
            print(f"  {row['label']:8s}  {row['state']}")
            continue
        b, v = row["breadth"], row["verdict"]
        pair = (b["strongest_pairs"][0] if b["strongest_pairs"] else ["", "", 0])
        rho = b["equicorrelated_rho"]
        print(f"  {row['label']:8s}{b['n_bars']:7d}"
              f"{b['participation_ratio']:8.2f}{row['cl18_cited_pr']:8.2f}"
              f"{row['drift_vs_cl18']:+8.2f}"
              f"{b['effective_number_of_bets']:8.2f}"
              f"{100 * b['top_eigenvalue_share']:6.1f}%"
              f"{(rho if rho is not None else float('nan')):8.3f}"
              f"  {v['state']} ({v['sd_below_ceiling']:.0f} sd below the "
              f"noise ceiling); {pair[0]}/{pair[1]} {pair[2]:+.3f}")


# ---- the artifact: a proof run may not remove a measurement (CL-898) -------
class ArtifactUnreadable(ValueError):
    """The artifact at the path exists and cannot be parsed.

    A torn artifact cannot say whether it held a measured block, so it is not
    read as "nothing measured" and it is not overwritten. The caller removes
    it or names another path.
    """


def keep_measured(path: str, payload: dict) -> dict:
    """`payload`, carrying the artifact's measured block when this run has none.

    The `real` block is written only by a run that passes `--real`. Before
    CL-898 every other run wrote the artifact without it, over one that had
    it: measured 2026-11-20 on bacf89ae, one plant proof removed the block
    from four tracked artifacts. A run that measures replaces the block. A run
    that does not measure keeps the block it found and says so in
    `real_carried`, which names the seed of the run that measured it, so a
    carried figure is never read as one this run produced.
    """
    if "real" in payload or not os.path.exists(path):
        return payload
    try:
        with open(path, encoding="utf-8") as fh:
            before = json.load(fh)
    except (OSError, ValueError) as exc:
        raise ArtifactUnreadable(
            f"{path}: exists and does not parse ({type(exc).__name__}: {exc}); "
            "it may hold a measured block, so it is not overwritten. Remove "
            "it, or pass another --artifact.") from exc
    if not isinstance(before, dict) or "real" not in before:
        return payload
    earlier = before.get("real_carried") or {}
    kept = dict(payload)
    kept["real"] = before["real"]
    kept["real_carried"] = {
        "from_seed": earlier.get("from_seed", before.get("seed")),
        "why": "this run did not pass --real, so it did not re-measure; the "
               "block is the one the artifact already held (CL-898)",
    }
    return kept


def plant_proof_argv(script: str, options: list) -> list:
    """The child command of `--all-plants`: this script with the caller's options.

    `options` is every option the caller gave except `--all-plants` itself, so
    a child writes where the caller said and at the caller's seed. Before
    CL-898 the children were rebuilt from the seed alone and wrote to the
    default, tracked artifact whatever `--artifact` was passed.
    """
    return [sys.executable, os.path.abspath(script)] + [
        o for o in options if o != "--all-plants"]


# ---- main -----------------------------------------------------------------
def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261008)
    ap.add_argument("--real", action="store_true",
                    help="also re-measure CL-18 on data/cache")
    ap.add_argument("--twice", action="store_true",
                    help="run the invariants twice and diff — determinism")
    ap.add_argument("--artifact", default="artifacts/mc_family_collinearity.json")
    ap.add_argument("--plant-covariance", action="store_true")
    ap.add_argument("--plant-pad-short-streams", action="store_true")
    ap.add_argument("--plant-ceiling-at-n", action="store_true")
    ap.add_argument("--all-plants", action="store_true",
                    help="clean run then every plant in turn; non-zero unless "
                         "the clean run is GREEN and every plant is RED")
    a = ap.parse_args()

    if a.all_plants:
        import subprocess
        # CL-898: the children carry every option the caller gave. The seed is
        # stated last so a child's seed is the parsed one either way.
        here = plant_proof_argv(__file__, sys.argv[1:]) + ["--seed", str(a.seed)]
        clean = subprocess.run(here + ["--twice"], cwd=REPO).returncode
        results = {"clean": clean}
        for flag in ("--plant-covariance", "--plant-pad-short-streams",
                     "--plant-ceiling-at-n"):
            results[flag] = subprocess.run(here + [flag], cwd=REPO).returncode
        bad = [k for k, v in results.items()
               if (v != 0 if k == "clean" else v == 0)]
        print(f"\nALL PLANTS — clean exit {results['clean']} (want 0); "
              + "; ".join(f"{k} exit {v} (want non-zero)"
                          for k, v in results.items() if k != "clean"))
        if bad:
            print(f"  NOT PROVED: {bad}")
            return 1
        print("  the clean run is GREEN and all 3 plants are RED")
        return 0

    planted = []
    try:
        if a.plant_covariance:
            fc.correlation_matrix = _covariance_matrix
            planted.append("covariance")
        if a.plant_pad_short_streams:
            fc.correlation_matrix = _padded_matrix
            planted.append("pad-short-streams")
        if a.plant_ceiling_at_n:
            fc.noise_ceiling = _ceiling_at_n
            planted.append("ceiling-at-n")

        rec = run_invariants(a.seed)
        again = run_invariants(a.seed) if a.twice else None
    finally:
        fc.correlation_matrix = _ORIG_CORR
        fc.noise_ceiling = _ORIG_CEILING

    deterministic = None
    if again is not None:
        deterministic = (json.dumps(rec, sort_keys=True)
                         == json.dumps(again, sort_keys=True))

    payload = {"seed": a.seed, "planted": planted, "invariants": rec,
               "deterministic_on_a_repeat": deterministic, "R24": R24}
    if a.real:
        payload["real"] = real_measurement(a.seed)

    os.makedirs(os.path.join(REPO, os.path.dirname(a.artifact)), exist_ok=True)
    name = a.artifact
    if planted:
        name = a.artifact.replace(".json", f".planted-{'-'.join(planted)}.json")
    payload = keep_measured(os.path.join(REPO, name), payload)   # CL-898
    with open(os.path.join(REPO, name), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1, sort_keys=True)

    tag = "PLANTED " if planted else ""
    print(f"MC {tag}collinearity — seed {a.seed}, {len(rec['worlds'])} worlds, "
          f"artifact {name}")
    for key in sorted(rec["notes"]):
        mark = "RED " if key in rec["failed"] else "ok  "
        print(f"  {mark}{key}: {rec['notes'][key]}")
    if a.real:
        print_real(payload["real"])
    if deterministic is False:
        print("  RED determinism: two runs at one seed differ")
    if rec["failed"] or deterministic is False:
        print(f"MC {tag}RED — {rec['failed'] + ([] if deterministic is not False else ['determinism'])}")
        return 1
    print(f"MC {tag}GREEN — I1 sixteen read as sixteen, I2 one as one, "
          f"I3 the sample on its own arithmetic, I4 scale invariance exact, "
          f"I5 the overlap, I6 the ceiling measured not assumed"
          + ("; identical on a repeat" if deterministic else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
