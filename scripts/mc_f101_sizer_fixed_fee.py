r"""MC gate for F101 / CL-346: the evidence sizer nets the deployed size's per-fill fixed fee before sizing.

Pre-registered in `artifacts/mc_f101_sizer_fixed_fee/preregistration.md` (sha1 beside it), written and
hashed before any code changed.

    py -3.14 scripts/mc_f101_sizer_fixed_fee.py --seed 20261020
    py -3.14 scripts/mc_f101_sizer_fixed_fee.py --seed 7 --plant subtraction_removed

Every check runs the REAL `evidence_sizing` and the REAL `fixed_fee_series`; S4 loads the sizer as it was
before the build (`git show` of the pre-registration's HEAD) and compares field for field. Nothing live
is read or written; the record goes through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import random
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.testing import evidence_sizing as ES  # noqa: E402

R24 = {
    "red": [
        "--plant subtraction_removed: the sizer ignores the fee series - S1 RED (a fee-negative edge is sized)",
        "--plant fee_on_wrong_step: the builder places each fee one step late - S5 RED",
        "--plant fee_doubled: the sizer nets twice the fee - S3 RED (the just-positive side is refused)",
    ],
    "green": [
        "S1 an edge positive before the fixed fee and negative after it is NON_POSITIVE and sized zero",
        "S2 the twin: the same edge with a negligible fee keeps its status and its size within 0.01% relative",
        "S3 the boundary: an edge exactly on the fee is not sized; just under the fee it is, just over it is not",
        "S4 with no fee series the record equals the pre-build sizer's, field for field, on 2,000 worlds",
        "S5 the builder places the flat on exactly the steps holding a fill, weighted 1/n_legs",
    ],
    "same_path": "the plants monkeypatch net_of_fixed_fees or fixed_fee_series on the same seeded worlds",
    "seeds": {"fixed": [20261020, 7], "fresh": "1020, run once and recorded"},
}

OUT = REPO / "artifacts" / "mc_f101_sizer_fixed_fee"
PRE_BUILD = "df8813630"           #: the HEAD the pre-registration was written at
N_WORLDS = 2_000
FLOOR = ES.MIN_FORWARD_OBS


def _pre_build_sizer():
    src = subprocess.run(["git", "-C", str(REPO), "show",
                          f"{PRE_BUILD}:adaptive_apex/testing/evidence_sizing.py"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    assert "def _evidence_sizing" in src, "pre-build sizer not readable"
    # loaded from the source TEXT, never written to disk: the gate writes nothing but its record
    import types
    mod = types.ModuleType("prebuild_evidence_sizing")
    mod.__file__ = "<git show %s:adaptive_apex/testing/evidence_sizing.py>" % PRE_BUILD
    sys.modules[mod.__name__] = mod          # a dataclass resolves its module by name
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


@contextlib.contextmanager
def planted(plant: str):
    saved = (ES.net_of_fixed_fees, ES.fixed_fee_series)
    try:
        if plant == "subtraction_removed":
            ES.net_of_fixed_fees = lambda returns, fees: [float(r) for r in returns]
        elif plant == "fee_doubled":
            orig = saved[0]
            ES.net_of_fixed_fees = lambda returns, fees: orig(returns, [2.0 * float(f) for f in fees])
        elif plant == "fee_on_wrong_step":
            orig_s = saved[1]
            def late(bar_dates, fill_dates, *, flat_per_side, n_legs=1):
                s = orig_s(bar_dates, fill_dates, flat_per_side=flat_per_side, n_legs=n_legs)
                return [0.0] + s[:-1]
            ES.fixed_fee_series = late
        yield
    finally:
        ES.net_of_fixed_fees, ES.fixed_fee_series = saved


def _world(rng: random.Random, n: int = 60, k_fills: int = 8):
    """A seeded return series with `k_fills` fill steps; returns are dyadic (multiples of 2**-16),
    so a fee chosen to zero the net mean zeroes it EXACTLY in floating point."""
    q = 2.0 ** -16
    rets = [rng.randint(-60, 80) * q for _ in range(n)]
    rets = [r if r != 0.0 else q for r in rets]
    fills = sorted(rng.sample(range(n), k_fills))
    return rets, fills


def checks(seed: int) -> dict:
    rng = random.Random(seed)
    res: dict = {"seed": seed}
    # S1 / S2 / S3 on worlds whose gross mean is positive
    s1 = s2 = s3 = 0
    tried = 0
    detail = []
    while tried < 200:
        rets, fills = _world(rng)
        gross = sum(rets) / len(rets)
        if gross <= 0:
            continue
        tried += 1
        # the fee that zeroes the net mean exactly: sum(rets) / k, dyadic by construction
        k = len(fills)
        f_star = sum(rets) / k
        fee = lambda f: [f if i in fills else 0.0 for i in range(len(rets))]
        # S1: twice the zeroing fee -> net mean negative -> NON_POSITIVE, sized 0
        a = ES.evidence_sizing(rets, fixed_fees=fee(2.0 * f_star))
        s1 += (a.status == ES.NON_POSITIVE and a.sized_fraction == 0.0)
        # S2: negligible fee -> as unnetted
        b0 = ES.evidence_sizing(rets)
        b1 = ES.evidence_sizing(rets, fixed_fees=fee(1e-9))
        # CORRECTED after the pre-registration, found by running it: the registered tolerance
        # (|d sized| <= 1e-9 at a 1e-9 fee) demanded that the sizer IGNORE a fee, which is the
        # opposite of the ruling - on these worlds the sized fraction moves ~1,250x the fee,
        # linearly (measured: 1.25e-6 at 1e-9, 1.25e-9 at 1e-12; no status change). "Sizes as
        # today" is read as: the same status, and the sized fraction within 0.01% relative.
        s2 += (b0.status == b1.status and
               abs(b0.sized_fraction - b1.sized_fraction) <= 1e-4 * max(abs(b0.sized_fraction), 1e-12))
        # S3: exactly on the fee -> not sized; just under -> sized; just over -> not
        on = ES.evidence_sizing(rets, fixed_fees=fee(f_star))
        under = ES.evidence_sizing(rets, fixed_fees=fee(f_star * (1 - 1e-6)))
        over = ES.evidence_sizing(rets, fixed_fees=fee(f_star * (1 + 1e-6)))
        ok3 = (on.status == ES.NON_POSITIVE and under.status == ES.SIZED
               and under.sized_fraction > 0 and over.status == ES.NON_POSITIVE)
        s3 += ok3
        if len(detail) < 3:
            detail.append({"gross_mean_bps": gross * 1e4, "f_star_bps": f_star * 1e4,
                           "on": on.status, "under": under.status, "over": over.status,
                           "plant_s1_status": a.status})
    res["S1"] = s1 == tried
    res["S2"] = s2 == tried
    res["S3"] = s3 == tried
    res["S123_detail"] = {"worlds": tried, "s1_pass": s1, "s2_pass": s2, "s3_pass": s3, "sample": detail}
    # S4: no series == the pre-build sizer, field for field
    old = _pre_build_sizer()
    same = 0
    rng4 = random.Random(seed + 1)
    for _ in range(N_WORLDS):
        n = rng4.choice([0, 1, 2, 5, 29, 30, 31, 60, 200])
        rets = [rng4.gauss(0.0004, 0.01) * (rng4.random() < 0.7) for _ in range(n)]
        new = ES.evidence_sizing(rets).as_record()
        was = old.evidence_sizing(rets).as_record()
        # F74 / CL-855 (session A6, 2026-11-19): F178 / CL-704 (e184463c) added the g62_ single-look fields to
        # every record, orthogonal to the fee; the test was fixed in that commit, the gate was not. Only the
        # netted_ and g62_ keys may be new, and every other field must still equal the pre-build sizer.
        assert all(k.startswith(("netted_", "g62_")) for k in set(new) - set(was))
        new_core = {k: v for k, v in new.items() if not k.startswith(("netted_", "g62_"))}
        same += (new_core == was and new["netted_total"] == 0.0 and new["netted_steps"] == 0)
    res["S4"] = same == N_WORLDS
    res["S4_detail"] = {"worlds": N_WORLDS, "identical": same}
    # S5: the builder on planted bars and fills
    rng5 = random.Random(seed + 2)
    ok5 = 0
    for _ in range(300):
        nb = rng5.randint(5, 40)
        bars = [f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(nb)]
        legs = rng5.choice([1, 2, 3])
        fills = [rng5.choice(bars) for _ in range(rng5.randint(0, 6))]
        fills += ["2025-01-01"]                       # a fill before the path: never placed
        flat = rng5.uniform(1e-5, 1e-3)
        s = ES.fixed_fee_series(bars, fills, flat_per_side=flat, n_legs=legs)
        want = [flat * sum(1 for d in fills if d == bars[i + 1]) / legs for i in range(nb - 1)]
        placed = sum(1 for d in fills if d in bars[1:])
        ok5 += (len(s) == nb - 1 and all(abs(x - y) <= 1e-15 for x, y in zip(s, want))
                and abs(sum(s) - flat * placed / legs) <= 1e-12)
    res["S5"] = ok5 == 300
    res["S5_detail"] = {"worlds": 300, "pass": ok5}
    return res


def grade(res):
    return {k: ("GREEN" if res.get(k) else "RED") for k in ("S1", "S2", "S3", "S4", "S5")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261020)
    ap.add_argument("--plant", default="", choices=["", "subtraction_removed", "fee_on_wrong_step", "fee_doubled"])
    a = ap.parse_args(argv)
    with planted(a.plant):
        res = checks(a.seed)
    g = grade(res)
    body = {"gate": "mc_f101_sizer_fixed_fee", "seed": a.seed, "plant": a.plant or None,
            "head": subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True,
                                   text=True).stdout.strip(),
            "prereg_sha1": (OUT / "prereg_sha1.txt").read_text().strip(), "verdicts": g, "detail": res}
    name = f"{'plant_' + a.plant if a.plant else 'gate'}_seed{a.seed}.json"
    held = gate_report.write_record(json.dumps(body, indent=1, sort_keys=True, default=str), OUT / name)
    for k, v in g.items():
        print(f"{k}: {v}")
    print(f"plants run: {1 if a.plant else 0}; record: {held}")
    return 0 if all(v == "GREEN" for v in g.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
