"""Monte Carlo gate for I58 / CL-110 — the append-only monitor tells lost
history from a sanctioned correction and a line-ending change
(research/R-I58-append-only-monitor.md).

Generates nights of a text ledger's life and runs the REAL
`adaptive_apex/health/checkers/architecture.py` `AppendOnlyMonitor` over
them, in a scratch folder, beside the raw-byte prefix reading that ran
before. Each night one event, shares a priori (shaped on the 380 ledger
commits since 2026-09-15: 335 appends, 45 changes to earlier text):

  APPEND    a new addendum
  EOL       the file's line endings flip (core.autocrlf, a mixed-EOL file)
  STRUCK    an earlier line corrected the ledger's way: the old text struck
            and kept, the new beside it, a dated mark
  SILENT    an earlier line re-worded with no strike — history lost

Measured per reader: RED on SILENT (recall of a real rewrite) and RED on
EOL or STRUCK (false alarm).

**The honest limit:** four event kinds; the replay over the 380 real
commits (17 RED, every one an in-place change with no strike, two of them
the 2026-10-03 clobber) is the independent leg.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import shutil
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health.checkers.architecture import AppendOnlyMonitor  # noqa: E402

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-only-appends-and-silent: with no line-ending flips and no struck corrections the raw reading is as specific as the new -> RED (plant seen)",
            "--plant-lose-previous-copy: with the previous text copy deleted, a silent rewrite still never reads GREEN -> RED (plant seen)"],
    "green": ["the unplanted run: recall on silent rewrites and false-alarm rate on line-ending flips and struck corrections per reader; exit 0"],
    "same_path": "the same generated ledger lives under each reader",
    "seeds": {"fixed": [20261006], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_append_only_monitor.json")
SHARES = {"APPEND": 0.80, "EOL": 0.08, "STRUCK": 0.06, "SILENT": 0.06}


def _raw_prefix(path, snap):
    data = open(path, "rb").read()
    ok = snap is not None and len(data) >= snap[0] and hashlib.sha256(data[:snap[0]]).hexdigest() == snap[1]
    return ok, (len(data), hashlib.sha256(data).hexdigest())


def run(seed, lives, nights, *, kinds=None, lose_copy=False):
    rng = random.Random(seed)
    shares = kinds or SHARES
    names, w = zip(*shares.items())
    t = {r: {k: [0, 0] for k in SHARES} for r in ("RAW", "NEW")}     # [red, n]
    for life in range(lives):
        d = tempfile.mkdtemp()
        try:
            led = os.path.join(d, "LEDGER.md")
            lines = [f"## Addendum 1 - opening {life}", "", "the figure is 80 bps"]
            crlf = False

            def write():
                sep = "\r\n" if crlf else "\n"
                open(led, "wb").write((sep.join(lines) + sep).encode("utf-8"))
            write()
            mon = AppendOnlyMonitor(root=os.path.join(d, "h"))
            mon.check_and_update(led)
            _ok, raw = _raw_prefix(led, None)
            for n in range(nights):
                k = rng.choices(names, w)[0]
                body = [i for i, l in enumerate(lines) if l and not l.startswith("##") and "~~" not in l]
                if k in ("STRUCK", "SILENT") and not body:
                    k = "APPEND"
                if k == "APPEND":
                    lines += ["", f"## Addendum {n + 2}", f"text of night {n} with figure {rng.randrange(100)}"]
                elif k == "EOL":
                    crlf = not crlf
                elif k == "STRUCK":
                    i = rng.choice(body)
                    lines[i] = f"~~{lines[i]}~~ corrected on night {n} *(struck {n})*"
                else:
                    i = rng.choice(body)
                    lines[i] = f"re-worded on night {n} without a trace"
                write()
                if lose_copy:
                    shutil.rmtree(os.path.join(d, "h", "append_only_prev"), ignore_errors=True)
                new_red = mon.check_and_update(led) == "RED"
                raw_ok, raw = _raw_prefix(led, raw)
                for r, red in (("RAW", not raw_ok), ("NEW", new_red)):
                    t[r][k][0] += red
                    t[r][k][1] += 1
        finally:
            shutil.rmtree(d, ignore_errors=True)
    return {r: {k: (round(v[0] / v[1], 3) if v[1] else None) for k, v in kinds_.items()}
            for r, kinds_ in t.items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261006)
    ap.add_argument("--lives", type=int, default=60)
    ap.add_argument("--nights", type=int, default=40)
    ap.add_argument("--plant-only-appends-and-silent", action="store_true")
    ap.add_argument("--plant-lose-previous-copy", action="store_true")
    a = ap.parse_args()
    kinds = {"APPEND": 0.9, "SILENT": 0.1} if a.plant_only_appends_and_silent else None
    res = run(a.seed, a.lives, a.nights, kinds=kinds, lose_copy=a.plant_lose_previous_copy)
    print(f"seed {a.seed}; {a.lives} ledger lives x {a.nights} nights; RED rate by event kind")
    for r, v in res.items():
        print(f"  {r:4} " + "  ".join(f"{k} {x}" for k, x in v.items()))
    red = False
    if a.plant_only_appends_and_silent:
        red = res["RAW"]["SILENT"] == res["NEW"]["SILENT"] == 1.0 and res["RAW"]["APPEND"] == res["NEW"]["APPEND"] == 0.0
        print("PLANT " + ("RED (plant seen): with no flips or struck corrections the raw reading is as good" if red else "MISSED"))
    if a.plant_lose_previous_copy:
        red = res["NEW"]["SILENT"] == 1.0
        print("PLANT " + ("RED (plant seen): no previous copy, and a silent rewrite still reads RED" if red else "MISSED"))
    path = os.path.join(REPO, OUT)
    prev = []
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding="utf-8"))
            prev = prev if isinstance(prev, list) else [prev]
        except (OSError, ValueError):
            prev = []
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(prev + [{"seed": a.seed, "lives": a.lives, "nights": a.nights,
                           "plants": {"only_appends_and_silent": a.plant_only_appends_and_silent,
                                      "lose_previous_copy": a.plant_lose_previous_copy},
                           "results": res}], fh, indent=1)
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
