import sys
src = open(sys.argv[1], encoding="utf-8").read()
def sub(a, b):
    global src
    assert src.count(a) == 1, a[:60]
    src = src.replace(a, b)
# guard: only MATURE records (primary not waiting) count as evidence the series is adjusted
sub("""    return any(abs(math.log(r.factor)) >= WITNESS_MIN_LOG
               and witness_step(""", """    return any(abs(math.log(r.factor)) >= WITNESS_MIN_LOG
               and not _primary_waits(dates, px, witness, r.effective_date)
               and witness_step(""")
# consult: PENDING and ALREADY_ADJUSTED-by-noise too
sub("""    if not witness or not any(r.verdict in _SERVED_RAW for r in first.readings):""",
    """    if not witness or not any(_consulted(r) for r in first.readings):""")
sub("""        if step and bj is None and reading.verdict in _SERVED_RAW:
            v, j = witness_step(dates, px, witness, rec.effective_date,
                                math.log(rec.factor))
            if v == "RAW":
                reading, bj = replace(reading, verdict=APPLIED, bar=dates[j],
                                      by=BY_WITNESS_STEP), j
            elif v == "ADJUSTED":
                reading = replace(reading, verdict=ALREADY_ADJUSTED,
                                  by=BY_WITNESS_STEP)
""", """        if step and bj is None and _consulted(reading):
            v, j = witness_step(dates, px, witness, rec.effective_date,
                                math.log(rec.factor))
            if v == "RAW":
                reading, bj = replace(reading, verdict=APPLIED, bar=dates[j],
                                      by=BY_WITNESS_STEP), j
            else:
                d0 = next((k for k, d in enumerate(dates)
                           if d[:10] >= rec.effective_date), None)
                young = _primary_waits(dates, px, witness, rec.effective_date)
                if d0 is not None and (reading.verdict == PENDING or (
                        young)):
                    # held: cut before the record's OWN date, never after it
                    cur = dates.index(reading.bar) if reading.bar in dates else d0
                    reading = replace(reading, verdict=PENDING,
                                      bar=dates[min(cur, d0)],
                                      by=reading.by if reading.verdict == PENDING
                                      else BY_WITNESS_STEP)
""")
sub("""def _series_adjusted(""", """def _consulted(r) -> bool:
    return r.verdict in _SERVED_RAW + (PENDING,) or (
        r.verdict == ALREADY_ADJUSTED and r.by == BY_NOISE)


def _series_adjusted(""")
# usage: make_o3.py O2_DRAFT_SPLIT_ADJUST > CANDIDATE (UTF-8, CRLF as the checkout)
sys.stdout.buffer.write(src.replace("\n", "\r\n").encode("utf-8"))
