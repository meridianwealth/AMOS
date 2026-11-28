"""F107 CODE-IDENTITY gate (CL-372, CL-376, CL-377): does the run-identity
record tie every harness receipt to the code and the writer that produced it,
and does the ledger reader survive a key it does not know?

    py -3.14 scripts/mc_f107_code_identity.py               # fixed seeds
    py -3.14 scripts/mc_f107_code_identity.py --seed 99     # plus a fresh one
    py -3.14 scripts/mc_f107_code_identity.py --record      # write the run record

Everything runs in a temporary directory: a scratch git repository (scrubbed
environment, discovery ceilinged), a fake release folder with its own
manifest, and copies of the ledger. The live ledger is READ once, for H5, and
never written. Writer processes are real OS processes appending through the
real locked append.

INVARIANTS
  H1  under 4 interleaved writer processes, every claimed row is attributed
      to the process that wrote it (0 wrong), and exactly the planted crash
      rows read UNATTRIBUTED. The two alternative joins are measured on the
      SAME ledger: a per-run byte SPAN and a content-hash claim without the
      offset. They are evidence for the design, not invariants.
  H2  identity separates: a clean tree names no file; a one-line uncommitted
      edit names that file UNCOMMITTED; two different edits on one commit give
      two different digests (the commit-plus-dirty-flag record collapses them);
      a release names an edited file EDITED_AFTER_EXPORT against its manifest;
      a file touched after the process started reads CHANGED_SINCE_START and
      the identity reads NOT faithful.
  H3  the reader keeps a row with an unknown key and COUNTS the key, and
      refuses a row lacking a required field by name.
  H4  a row rewritten in place reads MISMATCH; a truncated row leaves its
      claim ORPHAN.
  H5  on a copy of the live ledger the new reader returns exactly the old
      reader's receipts (no existing row reads differently).
  H6  the counts of H1 are identical across two runs of the same seed.
  H7  the bytes of an uncommitted file are kept once per blob and reproduce
      its blob after the working copy has moved on; a clean tree keeps none.

PLANTS (each must turn the named invariant RED)
  P1  the recorder claims offset+1                       -> H1
  P2  identity skips the not-named check                 -> H2
  P3  the reader drops unknown keys without counting     -> H3
  P4  the pre-fold reader from the commit before F107    -> H3 (CL-372 itself)
  P5  the source keeper keeps nothing                     -> H7
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import multiprocessing as mp
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402

_ENV = git_env.scrubbed()       # read BEFORE clearing: scrubbed() derives from os.environ
os.environ.clear()
os.environ.update(_ENV)

from adaptive_apex.governance import gate_report, run_identity as RI  # noqa: E402
from adaptive_apex.health import ledger as LG  # noqa: E402

PRE_FOLD = "7a79b2c85f390a9da36964e31afffeb52ca58004"
FIXED_SEEDS = (20261023, 7)
RECORD = REPO / "artifacts" / "mc_f107_code_identity" / "run_2026-10-23.json"

R24 = {
    "red": ["a recorder claiming offset+1 attributes rows wrongly (P1 -> H1)",
            "an identity that skips the not-named check names no edited file (P2 -> H2)",
            "a reader that drops unknown keys silently counts none (P3 -> H3)",
            "the pre-fold reader raises on a row with one unknown key, CL-372 (P4 -> H3)"],
    "green": ["4 interleaved writers: every claimed row attributed to its writer, crash rows UNATTRIBUTED (H1)",
              "the new reader returns the old reader's receipts on the live ledger copy (H5)"],
    "same_path": "plants and twins write through the same HarnessLedger, locked append and run-identity reader; only the planted function differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}


def _receipt(tag: str, i: int, same: bool):
    return LG.CheckReceipt(
        run_on="2026-10-23", checker="ALIVE", component_no=1, component_label="gate",
        question_id="MC.F107.shared" if same else f"MC.F107.{tag}.{i}", outcome="GREEN",
        seed=None, inputs_note="mc_f107" if same else f"writer={tag};pid={os.getpid()}",
        detail="identical across writers" if same else f"row {i}")


def _worker(ledger_root: str, tag: str, n: int, seed: int, crash: list, plant_p1: bool, q):
    rng = random.Random(seed)
    if plant_p1:
        orig = RI.RunRecorder.claim
        RI.RunRecorder.claim = lambda self, s, off, line: orig(self, s, off + 1, line)
    led = LG.HarnessLedger(ledger_root)
    bare = LG.HarnessLedger(ledger_root, record_identity=False)
    mine, same_rows = [], []
    for i in range(n):
        same = rng.random() < 0.2
        r = _receipt(tag, i, same)
        (bare if i in crash else led).append(r)
        time.sleep(rng.random() * 0.002)
    q.put((tag, os.getpid()))


def h1_attribution(tmp: Path, seed: int, plant_p1: bool = False) -> dict:
    root = Path(tempfile.mkdtemp(prefix=f"h1_{seed}_{int(plant_p1)}_", dir=str(tmp)))
    rng = random.Random(seed)
    n = 60
    crashes = {f"w{k}": sorted(rng.sample(range(n), 3)) for k in range(4)}
    ctx = mp.get_context("spawn")
    q = ctx.Queue()
    ps = [ctx.Process(target=_worker, args=(str(root), t, n, seed + k, crashes[t], plant_p1, q))
          for k, t in enumerate(crashes)]
    for p in ps:
        p.start()
    for p in ps:
        p.join(120)
    pid_of = dict(q.get(timeout=5) for _ in ps)
    tag_of_pid = {v: k for k, v in pid_of.items()}
    led = root / LG.LEDGER_BASENAME
    att = RI.attribute(str(led), str(root / LG.RUNS_BASENAME))
    idents = att["idents"]
    raw_rows = {}
    with open(led, "rb") as fh:
        off = 0
        for raw in fh:
            raw_rows[off] = raw
            off += len(raw)
    # the truth for each row: its writer's tag, from the row itself when it is
    # unique; identical rows carry no tag, so their truth is the claim set
    wrong = right = unatt = 0
    unique_unclaimed = 0
    for off, st, rid in att["rows"]:
        row = json.loads(raw_rows[off])
        note = row["inputs_note"]
        truth = note.split(";")[0].split("=")[1] if note.startswith("writer=") else None
        if st == RI.UNATTRIBUTED:
            unatt += 1
            continue
        if st != RI.ATTRIBUTED:
            wrong += 1
            continue
        got = tag_of_pid.get(idents[rid]["pid"])
        if truth is None:
            right += 1          # identical bytes: any claim names a writer that wrote such a row
        elif got == truth:
            right += 1
        else:
            wrong += 1
    planted = sum(len(v) for v in crashes.values())
    per_writer = {}
    for off, st, rid in att["rows"]:
        if st == RI.ATTRIBUTED:
            t = tag_of_pid.get(idents[rid]["pid"])
            per_writer[t] = per_writer.get(t, 0) + 1
    counts_ok = per_writer == {t: n - len(c) for t, c in crashes.items()}
    # ALTERNATIVE A: per-run byte span; ALTERNATIVE B: content hash only
    spans = {}
    _, claims = RI.read_runs(str(root / LG.RUNS_BASENAME))
    for off, cl in claims.items():
        for rid, _ in cl:
            lo, hi = spans.get(rid, (off, off))
            spans[rid] = (min(lo, off), max(hi, off))
    span_wrong = span_amb = 0
    by_sha = {}
    for off, cl in claims.items():
        for rid, sha in cl:
            by_sha.setdefault(sha, set()).add(rid)
    hash_amb = 0
    for off, raw in raw_rows.items():
        row = json.loads(raw)
        note = row["inputs_note"]
        truth = note.split(";")[0].split("=")[1] if note.startswith("writer=") else None
        inside = [rid for rid, (lo, hi) in spans.items() if lo <= off <= hi]
        if len(inside) > 1:
            span_amb += 1
        elif len(inside) == 1 and truth is not None and tag_of_pid.get(idents[inside[0]]["pid"]) != truth:
            span_wrong += 1
        if len(by_sha.get(hashlib.sha256(raw).hexdigest(), ())) > 1:
            hash_amb += 1
    ok = (counts_ok and wrong == 0 and unatt == planted and att["orphans"] == [] and right == len(raw_rows) - planted)
    return {"rows": len(raw_rows), "right": right, "wrong": wrong, "unattributed": unatt,
            "planted_crashes": planted, "orphans": len(att["orphans"]), "ok": ok,
            "alt_span_ambiguous": span_amb, "alt_span_wrong": span_wrong,
            "alt_hash_ambiguous": hash_amb}


def _put(path: Path, data: bytes) -> None:
    """The gate's ONE file write: every planted file goes here, always under the
    mkdtemp root `run` removes, and always as bytes (write_text adds CR on
    Windows, which once made the release manifest disagree with its file)."""
    path.write_bytes(data)


def _git(cwd: Path, *a):
    subprocess.run(["git", *a], cwd=str(cwd), check=True, capture_output=True,
                   env=git_env.scratch_env(cwd))


def _sub(tmp: Path, name: str) -> Path:
    d = tmp / name
    d.mkdir()
    return d


def h2_identity(tmp: Path, plant_p2: bool = False) -> dict:
    tree = tmp / "h2_tree"
    tree.mkdir()
    _git(tree, "init", "-q")
    _git(tree, "config", "user.email", "gate@example.invalid")
    _git(tree, "config", "user.name", "gate")
    _git(tree, "config", "core.autocrlf", "false")
    _put(tree / "a.py", b"X = 1\n")
    _put(tree / "b.py", b"Y = 2\n")
    _git(tree, "add", "a.py", "b.py")
    _git(tree, "commit", "-q", "-m", "base")
    orig = RI._not_named
    if plant_p2:
        RI._not_named = lambda root, kind, rels, blobs: ([], "skipped")
    try:
        past = time.time() - 3600
        os.utime(tree / "a.py", (past - 10, past - 10))
        os.utime(tree / "b.py", (past - 10, past - 10))
        clean = RI.identity(str(tree), rels=["a.py", "b.py"], started=past)
        _put(tree / "a.py", b"X = 10\n")
        os.utime(tree / "a.py", (past - 5, past - 5))
        e1 = RI.identity(str(tree), rels=["a.py", "b.py"], started=past)
        _put(tree / "a.py", b"X = 11\n")
        os.utime(tree / "a.py", (past - 5, past - 5))
        e2 = RI.identity(str(tree), rels=["a.py", "b.py"], started=past)
        os.utime(tree / "b.py", (past - 3, past - 3))
        late = RI.identity(str(tree), rels=["a.py", "b.py"], started=past - 7)
        rel = tmp / "h2_release"
        rel.mkdir()
        _put(rel / "a.py", b"X = 1\n")
        man = {"a.py": RI.blob_id(b"X = 1\n")}
        _put(rel / "RELEASE.json", json.dumps({"release_id": "rTEST", "commit": "c0ffee",
                                                      "live_root": str(tree)}).encode())
        _put(rel / "RELEASE.manifest.json", json.dumps(man).encode())
        os.utime(rel / "a.py", (past - 10, past - 10))
        rclean = RI.identity(str(rel), rels=["a.py"], started=past)
        _put(rel / "a.py", b"X = 99\n")
        os.utime(rel / "a.py", (past - 10, past - 10))
        redit = RI.identity(str(rel), rels=["a.py"], started=past)
    finally:
        RI._not_named = orig
    st = lambda i: [(f["path"], f["state"]) for f in i["not_named"]]
    mlflow = lambda i: (i["commit"], bool(i["not_named"]))
    checks = {
        "clean_names_nothing": st(clean) == [] and clean["faithful"],
        "edit_named_uncommitted": st(e1) == [("a.py", RI.UNCOMMITTED)],
        "two_edits_two_digests": e1["uncommitted_digest"] != e2["uncommitted_digest"]
                                 and e1["code_digest"] != e2["code_digest"],
        "release_clean": st(rclean) == [] and rclean["kind"] == "release",
        "release_edit_named": st(redit) == [("a.py", RI.EDITED_AFTER_EXPORT)],
        "changed_since_start": ("b.py", RI.CHANGED_SINCE_START) in st(late) and not late["faithful"]
                               and e1["faithful"],
    }
    return {"checks": checks, "ok": all(checks.values()),
            "commit_plus_dirty_flag_collapses": mlflow(e1) == mlflow(e2)}


def _reader_from(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def h3_reader(tmp: Path, mode: str = "new") -> dict:
    root = tmp / f"h3_{mode}"
    root.mkdir()
    good = LG.CheckReceipt(run_on="2026-10-23", checker="ALIVE", component_no=1,
                           component_label="g", question_id="Q", outcome="GREEN", seed=None,
                           inputs_note="x", detail="d")
    row = dict(LG.asdict(good))
    _put(root / LG.LEDGER_BASENAME, (json.dumps(row) + "\n" + json.dumps(
        dict(row, code_identity={"commit": "abc"})) + "\n").encode())
    if mode == "prefold":
        src = subprocess.run(["git", "show", f"{PRE_FOLD}:adaptive_apex/health/ledger.py"],
                             cwd=str(REPO), capture_output=True, text=True, check=True,
                             env=git_env.scrubbed()).stdout
        f = tmp / "ledger_prefold.py"
        _put(f, src.replace("from . import CHECKERS, HEALTH_DATA_DIR",
                                 "from adaptive_apex.health import CHECKERS, HEALTH_DATA_DIR").encode("utf-8"))
        mod = _reader_from(f, "ledger_prefold")
        try:
            n = len(mod.HarnessLedger(str(root)).receipts())
            return {"read": n, "counted": None, "refused_missing": None, "ok": False,
                    "note": "pre-fold read the unknown key"}
        except TypeError as exc:
            return {"read": 0, "counted": 0, "ok": False, "note": f"pre-fold raised: {exc}"}
    led = LG.HarnessLedger(str(root))
    if mode == "silent":
        orig = LG.receipt_from_row
        LG.receipt_from_row = lambda r: (orig(r)[0], {})
    try:
        n = len(led.receipts())
    finally:
        if mode == "silent":
            LG.receipt_from_row = orig
    counted = led.unknown_keys.get("code_identity", 0)
    try:
        bad = dict(row)
        del bad["outcome"]
        LG.receipt_from_row(bad)
        refused = False
    except LG.RowMalformed as exc:
        refused = "outcome" in str(exc)
    return {"read": n, "counted": counted, "refused_missing": refused,
            "ok": n == 2 and counted == 1 and refused}


def h4_rewrite(tmp: Path) -> dict:
    root = tmp / "h4"
    root.mkdir()
    led = LG.HarnessLedger(str(root))
    for i in range(5):
        led.append(_receipt("w", i, False))
    p = root / LG.LEDGER_BASENAME
    lines = p.read_bytes().splitlines(keepends=True)
    lines[1] = lines[1].replace(b"row 1", b"row X")
    _put(p, b"".join(lines))
    a = RI.attribute(str(p), str(root / LG.RUNS_BASENAME))
    mism = sum(1 for _, s, _ in a["rows"] if s == RI.MISMATCH)
    _put(p, b"".join(lines[:-1]))
    b = RI.attribute(str(p), str(root / LG.RUNS_BASENAME))
    return {"mismatch": mism, "orphans_after_truncate": len(b["orphans"]),
            "ok": mism == 1 and len(b["orphans"]) == 1}


def h7_sources(tmp: Path, plant_p5: bool = False) -> dict:
    tree = tmp / "tree"
    tree.mkdir()
    _git(tree, "init", "-q")
    _git(tree, "config", "user.email", "gate@example.invalid")
    _git(tree, "config", "user.name", "gate")
    _git(tree, "config", "core.autocrlf", "false")
    _put(tree / "a.py", b"X = 1\n")
    _git(tree, "add", "a.py")
    _git(tree, "commit", "-q", "-m", "base")
    past = time.time() - 3600
    os.utime(tree / "a.py", (past - 10, past - 10))
    runs = str(tmp / "runs" / "harness_runs.jsonl")
    rec = RI.RunRecorder(runs, root=str(tree))
    if plant_p5:
        rec._keep_sources = lambda ident: None
    rec._keep_sources(RI.identity(str(tree), rels=["a.py"], started=past))
    kept_clean = len(RI.kept_blobs(RI.sources_path_for(runs)))
    _put(tree / "a.py", b"X = 2\n")
    os.utime(tree / "a.py", (past - 5, past - 5))
    ident = RI.identity(str(tree), rels=["a.py"], started=past)
    rec._keep_sources(ident)
    rec._keep_sources(ident)
    blob = ident["not_named"][0]["blob"] if ident["not_named"] else None
    _put(tree / "a.py", b"X = 3\n")
    got = RI.source_bytes(RI.sources_path_for(runs), blob) if blob else None
    n = len(RI.kept_blobs(RI.sources_path_for(runs)))
    return {"kept_on_clean": kept_clean, "kept_after_edit": n, "reproduced": got == b"X = 2\n",
            "ok": kept_clean == 0 and n == 1 and got == b"X = 2\n"}


def h5_live_equivalence(tmp: Path) -> dict:
    live = REPO / "data" / "health" / LG.LEDGER_BASENAME
    if not live.exists():
        return {"ok": None, "note": "no live ledger in this tree: UNMEASURED"}
    root = tmp / "h5"
    root.mkdir()
    shutil.copyfile(live, root / LG.LEDGER_BASENAME)
    new = LG.HarnessLedger(str(root)).receipts()
    old = []
    with open(root / LG.LEDGER_BASENAME, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                old.append(LG.CheckReceipt(**json.loads(line)))
    return {"rows": len(new), "ok": new == old}


def run(seeds) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="mc_f107_"))
    try:
        h1 = {s: h1_attribution(tmp, s) for s in seeds}
        h1b = h1_attribution(tmp, seeds[0] + 1000000)
        h1_again = h1_attribution(tmp, seeds[0] + 1000000)
        keys = ("rows", "right", "wrong", "unattributed", "orphans")
        h6 = {k: h1b[k] for k in keys} == {k: h1_again[k] for k in keys}
        h2 = h2_identity(tmp)
        h3 = h3_reader(tmp)
        h4 = h4_rewrite(tmp)
        h5 = h5_live_equivalence(tmp)
        h7 = h7_sources(_sub(tmp, "h7"))
        plants = {
            "P1_offset_plus_one": not h1_attribution(tmp, seeds[0] + 7, plant_p1=True)["ok"],
            "P2_identity_skips_check": not h2_identity(_sub(tmp, "p2"), plant_p2=True)["ok"],
            "P3_silent_reader": not h3_reader(tmp, "silent")["ok"],
            "P4_prefold_reader": not h3_reader(tmp, "prefold")["ok"],
            "P5_sources_not_kept": not h7_sources(_sub(tmp, "p5"), plant_p5=True)["ok"],
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    inv = {"H1": all(v["ok"] for v in h1.values()), "H2": h2["ok"], "H3": h3["ok"],
           "H4": h4["ok"], "H5": bool(h5["ok"]), "H6": h6, "H7": h7["ok"]}
    ran = sum(1 for v in plants.values() if v is not None)
    red = sum(1 for v in plants.values() if v)
    verdict = (("GREEN" if all(inv.values()) and red == len(plants) else "RED")
               + f" ({sum(inv.values())} of {len(inv)} invariants; {red} of {ran} plants RED,"
               f" {len(plants)} planted)")
    return {"verdict": verdict, "invariants": inv, "plants_red": plants,
            "H1": {str(k): v for k, v in h1.items()}, "H1_rerun": [h1b, h1_again],
            "H2": h2, "H3": h3, "H4": h4, "H5": h5, "H7": h7, "R24": R24}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    res = run(seeds)
    res["seeds"] = seeds
    text = json.dumps(res, indent=1, sort_keys=True, default=str)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
