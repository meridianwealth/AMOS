"""F03 / CL-1026 (session A1, 2026-12-02), four-step step 1: each candidate
rule broken alone on the live cache, over the SERVED daily series
(`{stem}_daily.csv`, what the creation loop judges) with the vendor's own
volume taken by date from `{stem}_ohlcv.csv`.

  O1  zero volume AND |log| > FAR from the previous bar AND from the next bar
      with volume -> previous close
  O2  every zero-volume bar whose value differs from the previous bar ->
      previous close
  O3  print_repair's own gate (the outlier policy's neighbour flag, one-bar
      shape >= SHAPE), with ZERO VOLUME as the refutation in place of the 1h
      file -> previous close (no new figure)
  O4  watch only (today): nothing altered
  O5  a FLANKED zero-volume run: at most RUN_MAX consecutive zero-volume
      bars with a bar that reports volume immediately before AND after (the
      vendor reports volume in that era, and reports none on these days), whose
      value differs from the close before the run -> that close
  O6  O5 AND the bar is |log| > FAR from the close before the run and from
      the bar after it (O5 restricted to the far bars)

For each altered bar it records whether the instrument's cached 1h file
covers the day and SHOWS the move (print_repair.REFUTE's reading inverted):
an altered bar the 1h record confirms is a real move the rule erased.

Read-only. No clock, no randomness.
Usage: py -3.14 research/measure_cl1026_options.py <root> [--json OUT]"""
import collections
import csv
import glob
import json
import math
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from adaptive_apex.research.outlier_policy import load_policy, scan_with_policy  # noqa: E402
from adaptive_apex.series import print_repair as pr  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

root = sys.argv[1]
out = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
cache = os.path.join(root, "data", "cache")
RUN_MAX = 5        # chosen a priori: one trading week, longer than any exchange holiday run
FAR = 0.3          # the CL-97 side finding's own line (measure_cl97_zero_volume_bars.py)
policy = load_policy(root)


def read_csv(path, cols):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                rows.append(tuple(r[c] if i == 0 else float(r[c]) for i, c in enumerate(cols)))
            except Exception:
                pass
    return rows


def h1_returns(stem):
    p = os.path.join(cache, stem + "_1h.csv")
    if not os.path.exists(p):
        return {}
    return pr.day_returns(read_csv(p, ("date", "value")))


tot = collections.Counter()
by_series = {k: collections.Counter() for k in ("O1", "O2", "O3", "O5", "O6")}
confirmed = {k: [] for k in ("O1", "O2", "O3", "O5", "O6")}
examples = {k: [] for k in ("O1", "O3", "O5", "O6")}
for op in sorted(glob.glob(os.path.join(cache, "*_ohlcv.csv"))):
    stem = os.path.basename(op)[:-len("_ohlcv.csv")]
    dp = os.path.join(cache, stem + "_daily.csv")
    if not os.path.exists(dp):
        continue
    vol = {r[0][:10]: r[1] for r in read_csv(op, ("date", "volume"))}
    s = [(d[:10], v) for d, v in read_csv(dp, ("date", "value"))]
    if len(s) < 3:
        continue
    tot["series"] += 1
    tot["bars"] += len(s)
    px = [v for _, v in s]
    zero = [vol.get(d) == 0 for d, _ in s]
    tot["zero_bars"] += sum(zero)
    h1 = None
    flags = {e.index for e in scan_with_policy(px, policy).exclusions}
    for i in range(1, len(s) - 1):
        if not zero[i] or min(px[i - 1], px[i]) <= 0:
            continue
        hit = {}
        if px[i] != px[i - 1]:
            hit["O2"] = True
        j = i + 1
        while j < len(s) - 1 and zero[j]:
            j += 1
        if px[j] > 0 and abs(math.log(px[i] / px[i - 1])) > FAR and abs(math.log(px[i] / px[j])) > FAR:
            hit["O1"] = True
        if i in flags and px[i + 1] > 0:
            up = math.log(px[i] / px[i - 1])
            back = math.log(px[i + 1] / px[i])
            if up != 0 and -back / up >= pr.SHAPE:
                hit["O3"] = True
        a = i
        while a > 0 and zero[a - 1]:
            a -= 1
        b = i
        while b < len(s) - 1 and zero[b + 1]:
            b += 1
        if (a >= 1 and b + 1 < len(s) and not zero[a - 1] and not zero[b + 1]
                and vol.get(s[a - 1][0]) and vol.get(s[b + 1][0])
                and (b - a + 1) <= RUN_MAX and px[i] != px[a - 1] and px[b + 1] > 0):
            hit["O5"] = True
            if (abs(math.log(px[i] / px[a - 1])) > FAR
                    and abs(math.log(px[i] / px[b + 1])) > FAR):
                hit["O6"] = True
        for k in hit:
            by_series[k][stem] += 1
            tot[k] += 1
            if h1 is None:
                h1 = h1_returns(stem)
            x = h1.get(s[i][0])
            up = math.log(px[i] / px[i - 1])
            if x is not None:
                tot[k + "_h1_read"] += 1
                if not (abs(x) < pr.REFUTE * abs(up) or x * up < 0):
                    confirmed[k].append((stem, s[i][0], round(up, 3), round(x, 3)))
            if k in examples and len(examples[k]) < 40:
                examples[k].append((stem, s[i][0], px[i - 1], px[i], px[j], round(px[i] / px[i - 1], 3)))

summary = {"totals": dict(tot),
           "series_touched": {k: len(v) for k, v in by_series.items()},
           "top_series": {k: v.most_common(12) for k, v in by_series.items()},
           "altered_bars_the_1h_record_confirms": {k: v[:20] for k, v in confirmed.items()},
           "confirmed_counts": {k: len(v) for k, v in confirmed.items()}}
print(json.dumps(summary, indent=1))
for k, v in examples.items():
    print(k, "examples:")
    for e in v[:25]:
        print("  ", e)
if out:
    write_record(json.dumps({**summary, "examples": examples}, indent=1), out)
