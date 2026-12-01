"""R-CL993-2 replay (session A8, 2026-12-01, F20 / CL-993; note
research/R-CL993-2-saturated-record-alarms-four-steps.md section 3.1).

Replays HC.reach's own `survey()` on the trunk tree as it stood at 02:00 UTC
each night. Each tree is taken with `git archive` into a WORK directory OUTSIDE
the repository, never by a checkout (S16). One JSON line per night records:
  unreached     modules in no closure of what runs (today's universe)
  uncalled      public functions in reached modules that no reached file uses
  hand_reached  unreached modules that the closure of every tools/ and scripts/ file reaches
  hand_named    uncalled functions that a file in that closure names
Read only. It writes nothing but OUT and WORK.

    py -3.14 research/R-CL993-2-replay.py OUT.jsonl NIGHTS WORKDIR [LAST_NIGHT]
"""
import ast
import datetime
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = "refs/heads/m14/kc4-spa-and-library-backtesting"


def main(argv):
    out_path, nights, work = argv[1], int(argv[2]), os.path.abspath(argv[3])
    last = datetime.date.fromisoformat(argv[4]) if len(argv) > 4 else datetime.date(2026, 12, 1)
    if os.path.commonpath([work, REPO]) == REPO:
        sys.exit("WORKDIR must be outside the repository")
    sys.path.insert(0, REPO)
    from adaptive_apex.health import reach as R
    from adaptive_apex.governance.import_closure import closure_relpaths

    done = set()
    if os.path.exists(out_path):
        done = {json.loads(line)["night"] for line in open(out_path, encoding="utf-8")}
    for k in range(nights, 0, -1):
        night = (last - datetime.timedelta(days=k - 1)).isoformat()
        if night in done:
            continue
        sha = subprocess.run(["git", "-C", REPO, "rev-list", "-1",
                              f"--before={night} 02:00:00 +0000", REF],
                             capture_output=True, text=True).stdout.strip()
        if not sha:
            continue
        shutil.rmtree(work, ignore_errors=True)
        os.makedirs(work)
        tar = subprocess.run(["git", "-C", REPO, "archive", sha, "adaptive_apex", "scripts", "tools"],
                             capture_output=True).stdout
        tarfile.open(fileobj=io.BytesIO(tar)).extractall(work, filter="data")
        t = time.time()
        got = R.survey(work)
        hand_entries = sorted(f"{d}/{f}" for d in ("tools", "scripts")
                              for f in os.listdir(os.path.join(work, d)) if f.endswith(".py"))
        hand = set(closure_relpaths(hand_entries, work))
        used = set()
        for rel in hand:
            try:
                used |= R._names(ast.parse(open(os.path.join(work, rel), encoding="utf-8").read()))
            except (OSError, SyntaxError, UnicodeDecodeError):
                pass
        row = {"night": night, "sha": sha[:10], "unreached": got["unreached"],
               "uncalled": got["uncalled"],
               "hand_reached": sorted(m for m in got["unreached"] if m in hand),
               "hand_named": sorted(d for d in got["uncalled"] if d.split("::")[1] in used),
               "secs": round(time.time() - t, 1)}
        with open(out_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
        print(night, sha[:10], len(row["unreached"]), len(row["hand_reached"]),
              len(row["hand_named"]), row["secs"], flush=True)
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main(sys.argv)
