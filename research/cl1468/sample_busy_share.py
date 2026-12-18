"""R-CL1468-1 step 3 measurement (session A4, 2026-12-18): the machine's busy share, sampled the way
mc_cl351's j5_reading does (psutil.cpu_percent over an interval, /100), every 10 s for a fixed span.
Writes one JSON row per sample to the file named; reads nothing else and writes nothing else."""
import json, sys, time
from datetime import datetime, timezone
import psutil

def main(out, span_s=7200, every_s=10):
    end = time.monotonic() + span_s
    with open(out, "a", encoding="utf-8") as fh:
        while time.monotonic() < end:
            b = psutil.cpu_percent(interval=every_s) / 100.0
            fh.write(json.dumps({"at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                 "busy_share": round(b, 3), "interval_s": every_s}) + "\n")
            fh.flush()

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 7200)
