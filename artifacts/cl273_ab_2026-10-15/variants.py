"""CL-273 variants: wrappers around the shipped split_adjust.read_record,
patched IN-PROCESS only (`install(name)`). See preregistration.md."""
import math
import statistics
from dataclasses import replace

from adaptive_apex.series import split_adjust as sa

ORIG = sa.read_record
NAMES = ("A", "B", "Bs", "H1", "H2", "HB")


def own_says(px, dates, bj, e):
    """The series' own jump at the matched bar: 'raw', 'adjusted', or None
    (inside K of its robust sd - it says nothing)."""
    if bj is None or bj < 1 or not (px[bj] > 0 and px[bj - 1] > 0):
        return None
    sig = sa.robust_sigma(px, bj, dates=dates)
    if not sig or abs(e) < sa.WITNESS_PLACE_K * sig:
        return None
    j = math.log(px[bj] / px[bj - 1])
    return "raw" if abs(j - e) < abs(j) else "adjusted"


def seam_after_stale(px, dates, witness, bj):
    """(after-side bars the seam reading pools, how many are stale repeats of
    a raw price in the two sessions before the bar's day)."""
    seam_day = dates[bj][:10]
    pre_days = sorted({d[:10] for d in dates[:bj] if d[:10] < seam_day})[-2:]
    pre = sorted(math.log(px[k]) for k in range(bj) if dates[k][:10] in pre_days and px[k] > 0)
    n = s = 0
    days = []
    for k in range(bj, len(dates)):
        day = dates[k][:10]
        if (witness.get(day) or 0) <= 0 or px[k] <= 0:
            continue
        if day not in days:
            if len(days) >= sa.WITNESS_DAYS:
                break
            days.append(day)
        n += 1
        lk = math.log(px[k])
        if any(abs(lk - q) <= 1e-9 for q in pre):
            s += 1
    return n, s


def decide(name, verdict, px, dates, witness, bj, e):
    if name == "A":
        return False
    own = own_says(px, dates, bj, e)
    agree = "raw" if verdict == sa.APPLIED else "adjusted"
    contra = own is not None and own != agree
    n, s = seam_after_stale(px, dates, witness, bj)
    h1 = n > 0 and s * 3 >= n and s > 0
    h2 = (n - s) < sa.SEAM_MIN_BARS
    return {"B": contra, "Bs": own != agree, "H1": h1, "H2": h2,
            "HB": contra or h1}[name]


def make(name):
    def read_record(px, dates, rec, witness=None):
        reading, k = ORIG(px, dates, rec, witness)
        if (name == "A" or reading.by != sa.BY_WITNESS_SEAM
                or reading.verdict not in (sa.APPLIED, sa.ALREADY_ADJUSTED)
                or not witness
                or not sa._primary_waits(dates, px, witness, rec.effective_date)):
            return reading, k
        bj = dates.index(reading.bar)
        if decide(name, reading.verdict, px, dates, witness, bj, math.log(rec.factor)):
            return replace(reading, verdict=sa.PENDING), None
        return reading, k
    return read_record


def install(name):
    sa.read_record = make(name)
