"""O2'''' (round 4, R-CL1114-1 section 19): the O2''' candidate with the step's instrument changed -
q_d reads the MEDIAN of the session's last `SEAM_MIN_BARS` bars, not its one last bar, so one stale
last print (VWDRY.US 2021-05-07 19:30; section 18, S7a) cannot move q_D. HEAD's own constant.
usage: make_o4.py O3_CANDIDATE > O4_CANDIDATE (UTF-8, CRLF as the checkout)"""
import sys
src = open(sys.argv[1], encoding="utf-8").read()
a = """    last: Dict[str, float] = {}
    for d, p in zip(dates, px):
        last[d[:10]] = p
    days = sorted(x for x in last if (witness.get(x) or 0) > 0 and last[x] > 0)
    i = next((k for k, d in enumerate(days) if d >= effective_date), None)"""
b = """    by_day: Dict[str, List[float]] = {}
    for d, p in zip(dates, px):
        by_day.setdefault(d[:10], []).append(p)
    # round 4: the session's close read as the median of its last SEAM_MIN_BARS bars - one stale
    # last print beside a split cannot move it (breakdown floor((k-1)/2) of k)
    last = {d: statistics.median(v[-SEAM_MIN_BARS:]) for d, v in by_day.items()}
    days = sorted(x for x in last if (witness.get(x) or 0) > 0 and last[x] > 0)
    i = next((k for k, d in enumerate(days) if d >= effective_date), None)"""
assert src.count(a) == 1
src = src.replace(a, b)


def sub(a, b):
    global src
    assert src.count(a) == 1, a[:60]
    src = src.replace(a, b)


# (2) placement: the split's jump lies between D-1's last print and D's first; an early post-split
# print (SMERY.US 2026-06-22 20:00) puts it one bar sooner. Take whichever of the two bar moves is
# nearer the record's log factor.
sub("""        return "RAW", next(k for k, d in enumerate(dates) if d[:10] == days[i])""",
    """        j0 = next(k for k, d in enumerate(dates) if d[:10] == days[i])
        if j0 >= 2 and px[j0 - 1] > 0 and px[j0 - 2] > 0 and px[j0] > 0:
            if (abs(math.log(px[j0 - 1] / px[j0 - 2]) - e)
                    < abs(math.log(px[j0] / px[j0 - 1]) - e)):
                j0 -= 1
        return "RAW", j0""")
# (3) a YOUNG record the seam reading decided ALREADY_ADJUSTED is consulted too (CL-1437): the
# primary cannot read yet, so the seam's verdict is the only one, and it is the one found wrong.
sub("""def _consulted(r) -> bool:""", """def _young_seam(r, dates, px, witness) -> bool:
    return (r.verdict == ALREADY_ADJUSTED and r.by == BY_WITNESS_SEAM
            and _primary_waits(dates, px, witness, r.effective_date))


def _consulted(r) -> bool:""")
sub("""    if not witness or not any(_consulted(r) for r in first.readings):""",
    """    _d = [d for d, _ in dated]
    _p = [float(p) for _, p in dated]
    if not witness or not any(_consulted(r) or _young_seam(r, _d, _p, witness)
                              for r in first.readings):""")
sub("""        if step and bj is None and _consulted(reading):""",
    """        if step and bj is None and (_consulted(reading)
                                    or _young_seam(reading, dates, px, witness)):""")
sys.stdout.buffer.write(src.replace("\n", "\r\n").encode("utf-8"))
