"""MC gate for CL-544 (F98): reading a row store as a crash leaves it.

The question: with a JSON-lines store damaged the ways a crash damages one,
and then appended to by the restarted loop, does the shipped reader
`adaptive_apex.governance.jsonl_rows.read_rows`

  I1  never raise;
  I2  never fabricate: every row it returns was written, in written order;
  I3  keep every row written AFTER the restart (the first of them is glued
      straight onto the damage, with no line ending between);
  I4  keep every row written before the damage began, and every row wholly
      after an interior run;
  I6  `rows()` (the loops' reader) raise exactly where a whole newline-ended
      line touching no NUL is not JSON: garbage no crash leaves (RFC 9413's
      intolerance), and never on crash residue;
  I5  name the damage: a damaged world has at least one unreadable piece, and
      a healthy world reads exactly what was written with none named.
  I7  (CL-672) a reader that parses each line itself inside a `try` that skips
      the line, routed through `jsonl_rows.lines` (the form the loop readers
      were migrated to), reads exactly the rows `read_rows` reads, world by
      world: one rule, so the row glued onto a NUL run is kept there too.

Damage models (drawn per world):
  none          healthy store
  nul_boundary  the last m rows replaced by NULs of the same length, the
                boundary a line start: what this estate MEASURED, 7 of 7 tails
                on 2026-11-04 and 2026-11-05 (ledger addendum 1069)
  nul_mid_row   NULs from a byte inside a row to the end (Pillai et al. 2014,
                size-atomicity: the boundary need not be a row boundary)
  nul_interior  a NUL run that starts inside one row and ends inside a later
                one, the rest intact (content-atomicity garbage, zeros)
  torn_tail     the last row cut at a byte with no line ending (a killed
                single append before its bytes all landed)
then 0 to 3 rows appended after the restart.

TRUTH. Each world's expected kept rows come from its own draw: rows not
touching the damage. One case is a carried LIMIT, not a pass: a torn tail
followed by an append glues a row fragment to the first new row with no NUL
between, and that row is lost and named UNPARSABLE. I3 excludes exactly that
row and the gate counts how often it happens (`torn_glue_losses`).

Rows are drawn with braces, quotes, backslashes, escaped NULs and non-ASCII
inside strings, nested objects and lists, so I2 tests the claim that a proper
suffix of an object's text never parses as an object.

Run:  py -3.14 scripts/mc_cl544_nul_tail_readers.py [--seed N]
        [--plant-raise | --plant-drop-line | --plant-cut | --plant-scan |
         --plant-lenient | --plant-guarded] [--out PATH]
Exit 0 = GREEN, 1 = RED.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.governance import jsonl_rows as JR  # noqa: E402

WORLDS = 400
DAMAGE = ("none", "nul_boundary", "nul_mid_row", "nul_interior", "torn_tail", "garbled")
PLANTS = ("raise", "drop-line", "cut", "scan", "lenient", "guarded")

R24 = {
    "red": ["--plant-raise: json.loads on every line unguarded, the pre-fold loop readers (I1)",
            "--plant-drop-line: a line holding a NUL dropped whole, record_resolvers' first "
            "form (I3: the row glued onto the NUL run is lost)",
            "--plant-cut: everything from the first NUL dropped, the manual cut of addendum "
            "1069 read as a reader (I3 and I4 on an interior run)",
            "--plant-scan: an unparsable piece searched for an object at every brace, the "
            "'recover more' design considered and rejected (I2: it returns rows never written)"],
    "red_strict": ["--plant-lenient: rows() never raises, so a whole line of garbage that no "
                   "crash leaves is skipped in silence by the loops (I6)"],
    "red_guarded": ["--plant-guarded: the guarded per-line reader over plain lines, the form "
                    "CL-544's census passed as GUARDED (I7: the row glued onto the NUL run is "
                    "skipped with its line)"],
    "green": ["I1-I7 as built: 3 fixed seeds x 400 worlds, damage and appends drawn per world"],
    "same_path": "the shipped jsonl_rows.read_rows over real files in a temp folder; each "
                 "plant replaces only the reader",
    "seeds": {"fixed": [20261111, 544, 98], "fresh": "--seed, the run day"},
}

_ALPHABET = list('abcxyz{}[]":,\\ \t') + ["é", " ", "€"]


def _value(rng, depth=0):
    k = rng.random()
    if depth < 2 and k < 0.15:
        return {_text(rng): _value(rng, depth + 1) for _ in range(rng.randint(0, 3))}
    if depth < 2 and k < 0.25:
        return [_value(rng, depth + 1) for _ in range(rng.randint(0, 3))]
    if k < 0.45:
        return rng.randint(-10**6, 10**6)
    if k < 0.55:
        return rng.choice([True, False, None, 1.5, -0.25])
    return _text(rng)


def _text(rng):
    s = "".join(rng.choice(_ALPHABET) for _ in range(rng.randint(0, 12)))
    if rng.random() < 0.1:
        s += "\x00"                                  # json.dumps escapes it as \u0000
    return s


def _row(rng, i):
    r = {"seq": i}
    for _ in range(rng.randint(1, 4)):
        r[_text(rng) or f"k{i}"] = _value(rng)
    return r


def _line(r):
    return json.dumps(r, ensure_ascii=rng_ascii[0]).encode("utf-8") + b"\n"


rng_ascii = [True]


def draw(rng):
    """One world: the bytes on disk and the truth about them."""
    rng_ascii[0] = rng.random() < 0.5
    n = rng.randint(2, 12)
    pre = [_row(rng, i) for i in range(n)]
    post = [_row(rng, 1000 + i) for i in range(rng.choice([0, 0, 1, 2, 3]))]
    damage = rng.choice(DAMAGE)
    lines = [_line(r) for r in pre]
    starts = [sum(len(x) for x in lines[:i]) for i in range(n + 1)]
    text = bytearray(b"".join(lines))
    keep_pre = list(range(n))
    glue_loss = False
    if damage == "nul_boundary":
        m = rng.randint(1, n - 1)
        b = starts[n - m]
        text[b:] = b"\x00" * (len(text) - b)
        keep_pre = list(range(n - m))
    elif damage == "nul_mid_row":
        j = rng.randint(1, n - 1)
        b = rng.randint(starts[j] + 1, starts[j + 1] - 2)
        text[b:] = b"\x00" * (len(text) - b)
        keep_pre = list(range(j))
    elif damage == "nul_interior":
        j = rng.randint(0, n - 2)
        k = rng.randint(j, n - 2)
        b = rng.randint(starts[j] + 1, starts[j + 1] - 2)
        e = rng.randint(max(b + 1, starts[k] + 1), starts[k + 1] - 1)
        text[b:e] = b"\x00" * (e - b)
        keep_pre = [i for i in range(n) if i < j or i > k]
    elif damage == "torn_tail":
        b = rng.randint(starts[n - 1] + 1, starts[n] - 2)
        del text[b:]
        keep_pre = list(range(n - 1))
        glue_loss = bool(post)
    elif damage == "garbled":
        at = starts[rng.randint(0, n)]
        text[at:at] = rng.choice([b"not json\n", b'{"a": 1,, }\n', b"<html>\n"])
    for r in post:
        text += _line(r)
    expect = [pre[i] for i in keep_pre] + (post[1:] if glue_loss else post)
    written = pre + post
    return {"damage": damage, "bytes": bytes(text), "expect": expect,
            "written": written, "post": post[1:] if glue_loss else post,
            "glue_loss": glue_loss,
            # I6: a strict rows() raises exactly where a whole newline-ended line
            # touching no NUL is not JSON: a garbled line, or a torn fragment a
            # later append glued (the carried limit, the old behaviour there)
            "strict_raises": damage == "garbled" or glue_loss}


def _plant_raise(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return JR.RowRead(path, True, tuple(rows), ())


def _plant_drop_line(path):
    data = open(path, "rb").read()
    keep = b"\n".join(ln for ln in data.split(b"\n") if b"\x00" not in ln)
    got = JR.parse_lines(keep, path)
    named = tuple(JR.Unreadable(i, JR.NUL) for i, ln in enumerate(data.split(b"\n"), 1)
                  if b"\x00" in ln)
    return JR.RowRead(path, True, got.rows, got.unreadable + named)


def _plant_cut(path):
    data = open(path, "rb").read()
    i = data.find(b"\x00")
    got = JR.parse_lines(data if i < 0 else data[:i], path)
    extra = () if i < 0 else (JR.Unreadable(data[:i].count(b"\n") + 1, JR.NUL),)
    return JR.RowRead(path, True, got.rows, got.unreadable + extra)


def _plant_scan(path):
    got = JR.read_rows(path)
    rows = list(got.rows)
    dec = json.JSONDecoder()
    for raw in open(path, "rb").read().split(b"\n"):
        for piece in re.split(rb"\x00+", raw):
            t = piece.decode("utf-8", "replace").strip()
            try:
                json.loads(t)
                continue
            except ValueError:
                pass
            for k in [m.start() for m in re.finditer(r"\{", t)][1:]:
                try:
                    obj, _end = dec.raw_decode(t, k)
                except ValueError:
                    continue
                if isinstance(obj, dict):
                    rows.append(obj)
                    break
    return JR.RowRead(path, True, tuple(rows), got.unreadable)


def _guarded_rows(path, through_lines=True):
    """CL-672: the guarded per-line reader the loops use, routed through
    `jsonl_rows.lines` as migrated, or over plain lines as before (the plant)."""
    out = []
    with open(path, "rb") as fh:
        src = fh.read().split(b"\n")
    for line in (JR.lines(src) if through_lines else src):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict):
            out.append(obj)
    return out


READERS = {None: JR.read_rows, "guarded": JR.read_rows, "lenient": JR.read_rows, "raise": _plant_raise,
           "drop-line": _plant_drop_line, "cut": _plant_cut,
           "scan": _plant_scan}


def _subsequence(got, written):
    it = iter(written)
    return all(any(g == w for w in it) for g in got)


def run_world(w, plant, folder):
    path = os.path.join(folder, "store.jsonl")
    with open(path, "wb") as fh:
        fh.write(w["bytes"])
    try:
        got = READERS[plant](path)
    except Exception:                                # noqa: BLE001 — I1 is the question
        return ["I1"]
    bad = []
    rows = list(got.rows)
    if not _subsequence(rows, w["written"]):
        bad.append("I2")
    if not _subsequence(w["post"], rows):
        bad.append("I3")
    if not _subsequence(w["expect"], rows):
        bad.append("I4")
    if w["damage"] == "none":
        if rows != w["written"] or got.unreadable:
            bad.append("I5")
    elif not got.unreadable:
        bad.append("I5")
    if plant in (None, "lenient"):
        try:
            JR.rows(path, strict=plant is None)
            raised = False
        except json.JSONDecodeError:
            raised = True
        if raised != w["strict_raises"]:
            bad.append("I6")
    if plant in (None, "guarded"):
        if _guarded_rows(path, through_lines=plant is None) != list(JR.read_rows(path).rows):
            bad.append("I7")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(a, f"plant_{p.replace('-', '_')}")), None)
    seeds = list(R24["seeds"]["fixed"]) + ([a.seed] if a.seed is not None else [])
    tally, by_damage, examples, glue = {}, {}, [], 0
    with tempfile.TemporaryDirectory() as folder:
        for seed in seeds:
            rng = random.Random(seed)
            for _ in range(WORLDS):
                w = draw(rng)
                by_damage[w["damage"]] = by_damage.get(w["damage"], 0) + 1
                glue += w["glue_loss"]
                for inv in run_world(w, plant, folder):
                    tally[inv] = tally.get(inv, 0) + 1
                    if len(examples) < 5:
                        examples.append({"seed": seed, "invariant": inv,
                                         "damage": w["damage"], "post": len(w["post"])})
    verdict = "GREEN" if not tally else "RED"
    out = {"gate": "mc_cl544_nul_tail_readers", "plant": plant, "seeds": seeds,
           "worlds": WORLDS * len(seeds), "worlds_by_damage": by_damage,
           "torn_glue_losses": glue, "violations": tally, "examples": examples,
           "verdict": verdict, "R24": R24}
    text = json.dumps(out, indent=2, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        o = Path(a.out)
        if not o.is_absolute():
            o = Path(__file__).resolve().parents[1] / o
        write_record(text + "\n", o)
    print(text)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
