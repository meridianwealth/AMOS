"""Round 5d (R-CL1114-1 section 22; the step is not read across a session whose close is a stale repeat (S7a, seed 20261219); round 4's nearer-e placement DROPPED - S7 clean worlds at sigma 0.04): the O2''' candidate with the step's instrument changed - q_d
reads the session's last bar, SKIPPING trailing prints that are a bit-identical repeat (to 1e-9) of
a price printed in the previous session: HEAD's own stale-repeat identity (`misplaced_prints`,
VWDRY.US 2021-05-07 19:30), no new constant. Round 4's (2) placement, with an identical-print rule
(5b), and (3) young-seam consult (make_o4.py).
usage: make_o5.py O3_CANDIDATE > O5_CANDIDATE (UTF-8, CRLF as the checkout)"""
import sys
src = open(sys.argv[1], encoding="utf-8").read()


def sub(a, b):
    global src
    assert src.count(a) == 1, a[:60]
    src = src.replace(a, b)


sub("""    last: Dict[str, float] = {}
    for d, p in zip(dates, px):
        last[d[:10]] = p
    days = sorted(x for x in last if (witness.get(x) or 0) > 0 and last[x] > 0)
    i = next((k for k, d in enumerate(days) if d >= effective_date), None)""",
    """    by_day: Dict[str, List[float]] = {}
    for d, p in zip(dates, px):
        by_day.setdefault(d[:10], []).append(p)
    # round 5: the session's last print, skipping trailing prints that repeat (to 1e-9) a price of
    # the session before - HEAD's stale-repeat identity (misplaced_prints)
    last: Dict[str, float] = {}
    stale_close: set = set()
    prev: List[float] = []
    for d in sorted(by_day):
        v = by_day[d]
        k = len(v) - 1
        while k > 0 and any(abs(v[k] - x) <= 1e-9 * abs(x) for x in prev):
            k -= 1
        if k < len(v) - 1:
            # round 5d: the session's close is not observed (its last print is stale), and the
            # bar before it is not the close - the step is not read across this session
            stale_close.add(d)
        last[d] = v[k]
        prev = v
    days = sorted(x for x in last if (witness.get(x) or 0) > 0 and last[x] > 0)
    i = next((k for k, d in enumerate(days) if d >= effective_date), None)
    if i is not None and i >= 1 and (days[i] in stale_close or days[i - 1] in stale_close):
        return None, None""")
sub("""        return "RAW", next(k for k, d in enumerate(dates) if d[:10] == days[i])""",
    """        j0 = next(k for k, d in enumerate(dates) if d[:10] == days[i])
        if j0 >= 2 and px[j0 - 1] > 0 and px[j0 - 2] > 0 and px[j0] > 0:
            # a print bit-identical to D's first (to 1e-9) is already post-split (round 5b,
            # R-CL1114-1 section 22: gate 1 W5 at 1.02, seen seed 20261213)
            if abs(px[j0] - px[j0 - 1]) <= 1e-9 * abs(px[j0]):
                j0 -= 1
        return "RAW", j0""")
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
sys.stdout.buffer.write(src.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))
