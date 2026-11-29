"""STATION 1 for F19 `CR-LOOP-MAIN-STAGES` — CL-19, and the row's figure is wrong.

CL-19 reads *"`main()` is 1,496 lines with no separable stages"*. Station 1's
standing assumption in this programme is that a row restates its own figure,
and it has done so in **ten of ten clusters**. This one is not a drift; it is a
misattribution, and it moves where the defect is.

WHAT THIS MEASURES, and why each matters to the refactor
=========================================================
M1  THE LENGTH, and its history. `main()` is 777 lines, not 1,496, and it has
    NEVER been 1,496 in this file's recorded history — its maximum is today's.
    At commit `7cad574` (2026-09-26) the **FILE** was 1,496 lines. The row took
    the file's length and attributed it to the function.

M2  THE GROWTH RATE, which is the finding the row does not state and the one
    that actually justifies tier. 415 lines on 2026-09-09 to 777 on
    2026-10-06: it nearly doubled in 27 days while 17 of 24 fault clusters
    queued up to touch it.

M3  THE SEAMS. The row says "no separable stages". Measured, `main()` has 42
    top-level statements of which **ONE is 580 lines** — the sweep `while`.
    The shape is SETUP -> SWEEP -> TEARDOWN, and `main()`'s own seams are
    clean. **So the K18 instance is the 580-line while BODY, not `main()`.**
    A refactor aimed at `main()` would extract setup and teardown, feel like
    progress, and leave every one of those 17 clusters contending on the same
    580 lines.

M4  THE SHARED FRAME. K18's definition is *"its stages sharing one frame of
    locals"*, so the locals that cross a seam ARE the defect, not a side
    effect. Counted at both levels: across `main()`'s statements, and across
    the sweep body's own statements — the second is what a stage extraction
    has to thread as parameters.

M5  THE CONTENTION, joined to the fold's cluster map: which clusters must edit
    this file, and which of them land inside the sweep body rather than in
    setup or teardown. That is what decides whether extracting stages actually
    frees anyone.

DETERMINISM
===========
No wall clock in any measured value. `--as-of` labels the run and is never an
input. `--history` walks git, which is read-only.
"""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

TARGET = "scripts/loop_background.py"

#: The row's own claim, kept here so the artifact carries the comparison rather
#: than a bare measurement.
ROW_CLAIM_MAIN_LINES = 1496

#: A top-level statement at or above this many lines is a candidate STAGE
#: boundary. R1 — BASIS: **chosen a priori**. It is not a threshold anything
#: is judged against; it only decides what the report prints in bold, and the
#: full statement list is emitted regardless so a reader can pick their own.
BLOCK_LINES = 25


def _parse(src: str):
    return ast.parse(src)


def _fn(tree, name):
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return n
    return None


def _cross_seam_locals(body) -> list:
    """Names written in one top-level statement and READ in another.

    This is K18's *"stages sharing one frame of locals"* made countable. A
    name that is written and read inside ONE statement does not cross a seam
    and is not counted; a name written in statement i and read in statement j
    is exactly what a stage extraction must pass as an argument or return.
    """
    assigns, reads = defaultdict(set), defaultdict(set)
    for idx, st in enumerate(body):
        for n in ast.walk(st):
            if isinstance(n, ast.Name):
                if isinstance(n.ctx, ast.Store):
                    assigns[n.id].add(idx)
                elif isinstance(n.ctx, ast.Load):
                    reads[n.id].add(idx)
    out = []
    for name, aset in assigns.items():
        rset = reads.get(name, set())
        elsewhere = sorted(rset - aset)
        if elsewhere and len(aset | rset) > 1:
            out.append({"name": name, "written_in": sorted(aset),
                        "read_in_other_statements": elsewhere,
                        "n_other": len(elsewhere)})
    return sorted(out, key=lambda d: -d["n_other"])


def m1_m3_shape(src: str) -> dict:
    tree = _parse(src)
    lines = src.splitlines()
    main = _fn(tree, "main")
    if main is None:
        return {"error": "no main()"}
    main_len = main.end_lineno - main.lineno + 1

    stmts = []
    for st in main.body:
        end = st.end_lineno or st.lineno
        stmts.append({
            "line": st.lineno, "lines": end - st.lineno + 1,
            "kind": type(st).__name__,
            "head": lines[st.lineno - 1].strip()[:90],
        })
    blocks = [s for s in stmts if s["lines"] >= BLOCK_LINES]
    biggest = max(stmts, key=lambda s: s["lines"]) if stmts else None

    # the three-part shape, derived rather than asserted
    setup = sum(s["lines"] for s in stmts
                if biggest and s["line"] < biggest["line"])
    teardown = sum(s["lines"] for s in stmts
                   if biggest and s["line"] > biggest["line"])

    # the sweep body's OWN statements — where the real stages are.
    #
    # **IT MUST DESCEND, and the first version did not.** Reading one level
    # into the `while` found a body of exactly ONE statement (a `for cls in
    # classes`) and duly reported "1 statement, 0 locals crossing a seam" —
    # which reads as "the sweep has no internal structure" when in fact the
    # structure was one level further down. A shallow reading that produces a
    # confident zero is this session's own recurring error in miniature, so
    # the descent is now explicit: walk down through single-statement bodies
    # until a level BRANCHES, and measure there.
    sweep = None
    if biggest:
        node = next((st for st in main.body if st.lineno == biggest["line"]),
                    None)
        descent = []
        while node is not None:
            body = getattr(node, "body", None)
            if not body or len(body) > 1:
                break
            inner_node = body[0]
            descent.append({
                "kind": type(inner_node).__name__,
                "line": inner_node.lineno,
                "head": lines[inner_node.lineno - 1].strip()[:80],
            })
            node = inner_node
        body = getattr(node, "body", None)
        if body:
            inner = []
            for st in body:
                end = st.end_lineno or st.lineno
                inner.append({"line": st.lineno, "lines": end - st.lineno + 1,
                              "kind": type(st).__name__,
                              "head": lines[st.lineno - 1].strip()[:90]})
            stages = [s for s in inner if s["lines"] >= BLOCK_LINES]
            biggest_inner = max(inner, key=lambda s: s["lines"])
            sweep = {
                "line": biggest["line"], "lines": biggest["lines"],
                "head": biggest["head"],
                "descent_to_the_branching_level": descent,
                "branching_at_line": node.lineno,
                "branching_kind": type(node).__name__,
                "n_statements": len(inner),
                "lines_at_this_level": sum(s["lines"] for s in inner),
                "statements": inner,
                "candidate_stages": stages,
                "biggest_inner_statement": biggest_inner,
                "cross_seam_locals": _cross_seam_locals(body),
                "reading": (
                    "The sweep is `while` > `for cls in classes` and THAT is "
                    "where the structure is. Inside it the shape is: a "
                    "per-INSTRUMENT prologue (cost route, series fetch, "
                    "truncation, bar floor, staleness, reference price, "
                    "labels, gate records, hand-off rows) followed by a "
                    f"{biggest_inner['lines']}-line `for eff_name, family in "
                    "EFFECTS` loop which is the per-CELL pipeline. The live "
                    "mean-comparison screen CL-22 names sits inside that "
                    "inner loop, as do most of the 17 clusters' call sites — "
                    "so the stage boundary that actually frees them is "
                    "PER-INSTRUMENT vs PER-CELL, not setup vs sweep."),
            }

    return {
        "file": TARGET, "file_lines": len(lines),
        "main_lines_measured": main_len,
        "main_lines_row_claims": ROW_CLAIM_MAIN_LINES,
        "row_figure_restated": main_len != ROW_CLAIM_MAIN_LINES,
        "main_share_of_file": round(main_len / len(lines), 3),
        "n_top_level_statements": len(stmts),
        "statements": stmts,
        "blocks_at_or_above_threshold": blocks,
        "block_threshold_lines": BLOCK_LINES,
        "biggest_statement": biggest,
        "shape": {"setup_lines": setup,
                  "sweep_lines": biggest["lines"] if biggest else None,
                  "teardown_lines": teardown,
                  "reading": (
                      "SETUP -> SWEEP -> TEARDOWN. main()'s own seams are "
                      "clean: the single biggest statement is "
                      f"{round((biggest['lines'] / main_len) * 100) if biggest else 0}% "
                      "of the function, so the K18 instance is the SWEEP BODY "
                      "and not main(). A refactor aimed at main() would "
                      "extract setup and teardown and free nobody.")},
        "cross_seam_locals_in_main": _cross_seam_locals(main.body),
        "sweep": sweep,
    }


def m2_history(limit: int = 25) -> dict:
    """`main()`'s length over this file's recorded history, and the file's.

    This is what shows the row's 1,496 to be the FILE's figure: the function
    never reaches it, and the file passes through it exactly.
    """
    out = subprocess.run(
        ["git", "log", "--format=%h %ad", "--date=short", f"-{limit}", "--",
         TARGET], capture_output=True, text=True, encoding="utf-8",
        cwd=str(REPO)).stdout.strip().splitlines()
    series = []
    for row in out:
        parts = row.split()
        if len(parts) < 2:
            continue
        sha, date = parts[0], parts[1]
        src = subprocess.run(["git", "show", f"{sha}:{TARGET}"],
                             capture_output=True, text=True, encoding="utf-8",
                             cwd=str(REPO)).stdout
        if not src:
            continue
        try:
            main = _fn(_parse(src), "main")
        except SyntaxError:
            continue
        series.append({
            "date": date, "sha": sha,
            "file_lines": len(src.splitlines()),
            "main_lines": (main.end_lineno - main.lineno + 1) if main else None,
        })
    mains = [s["main_lines"] for s in series if s["main_lines"]]
    files = [s["file_lines"] for s in series]
    ever = [s for s in series if s["file_lines"] == ROW_CLAIM_MAIN_LINES]
    oldest, newest = (series[-1], series[0]) if series else ({}, {})
    grew = ((newest.get("main_lines") or 0) - (oldest.get("main_lines") or 0))
    return {
        "n_revisions_read": len(series),
        "series": series,
        "main_max_ever": max(mains) if mains else None,
        "main_min_in_window": min(mains) if mains else None,
        "file_max_ever": max(files) if files else None,
        "main_ever_reached_the_row_figure": bool(
            [m for m in mains if m >= ROW_CLAIM_MAIN_LINES]),
        "file_was_exactly_the_row_figure_at": [
            {"date": e["date"], "sha": e["sha"]} for e in ever],
        "growth": {
            "from": {"date": oldest.get("date"),
                     "main_lines": oldest.get("main_lines")},
            "to": {"date": newest.get("date"),
                   "main_lines": newest.get("main_lines")},
            "lines_added": grew,
        },
        "finding": (
            "main() has NEVER been 1,496 lines; its maximum in the recorded "
            "history is today's. The FILE was 1,496 lines at the revision "
            "named above. CL-19 took the file's length and attributed it to "
            "the function — so the defect's stated SCALE is roughly double "
            "its real one, while the growth rate the row does NOT state is "
            "the thing that justifies acting."),
    }


def m5_contention() -> dict:
    """Which clusters must edit this file, and whether they land in the sweep.

    Joined to `tools/fold_clusters.py` so the two cannot disagree: if a new
    cluster is added that touches this file, this figure moves with it.
    """
    try:
        from tools.fold_clusters import CLUSTERS, surfaces
    except Exception as exc:                       # pragma: no cover
        return {"error": f"cluster map unreadable: {exc}"}
    base = TARGET.split("/")[-1]
    touching = [c.key for c in CLUSTERS if base in surfaces(c)]
    return {
        "cluster_map": "tools/fold_clusters.py",
        "n_clusters_total": len(CLUSTERS),
        "n_clusters_touching_this_file": len(touching),
        "clusters_touching_this_file": sorted(touching),
        "why_it_decides_the_refactor": (
            "These clusters contend on ONE file. Extracting setup and "
            "teardown does not separate them, because the call sites they "
            "each need are inside the sweep body. The measured unlock — 18 "
            "waves to 5 — assumes the SWEEP is split into stages, not that "
            "main() is tidied."),
    }


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--as-of", required=True,
                    help="labels the measurement; never an input to one")
    ap.add_argument("--history", type=int, default=25)
    ap.add_argument("--out", default="artifacts/measure_loop_main_stages.json")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    src = (REPO / TARGET).read_text(encoding="utf-8")
    report = {
        "measured_as_of": args.as_of,
        "cluster": "F19 — CL-19 (K18 STAGES-IN-ONE-FUNCTION)",
        "station": "1 — re-verify",
        "M1_M3_shape": m1_m3_shape(src),
        "M2_history": m2_history(args.history),
        "M5_contention": m5_contention(),
    }
    out = REPO / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    s = report["M1_M3_shape"]
    h = report["M2_history"]
    c = report["M5_contention"]
    print(f"wrote {args.out}\n")
    print("M1/M3  THE SHAPE")
    print(f"  file                      : {s['file_lines']} lines")
    print(f"  main() measured           : {s['main_lines_measured']} lines "
          f"({s['main_share_of_file']:.0%} of the file)")
    print(f"  main() per CL-19          : {s['main_lines_row_claims']} "
          f"  <== RESTATED" if s["row_figure_restated"] else "")
    print(f"  top-level statements      : {s['n_top_level_statements']}")
    b = s["biggest_statement"]
    print(f"  biggest single statement  : {b['lines']} lines at :{b['line']} "
          f"({b['lines'] / s['main_lines_measured']:.0%} of main)")
    print(f"      {b['head']}")
    sh = s["shape"]
    print(f"  SETUP / SWEEP / TEARDOWN  : {sh['setup_lines']} / "
          f"{sh['sweep_lines']} / {sh['teardown_lines']}")
    print(f"  locals crossing a seam    : {len(s['cross_seam_locals_in_main'])}"
          " in main()")
    if s["sweep"]:
        sw = s["sweep"]
        print(f"  the SWEEP body            : {sw['n_statements']} statements, "
              f"{len(sw['candidate_stages'])} of them >= {BLOCK_LINES} lines")
        print(f"  locals crossing a seam    : "
              f"{len(sw['cross_seam_locals'])} INSIDE the sweep "
              "— these are what a stage must thread")
    print()
    print("M2  HISTORY")
    print(f"  revisions read            : {h['n_revisions_read']}")
    print(f"  main() max ever           : {h['main_max_ever']}")
    print(f"  main() ever >= {ROW_CLAIM_MAIN_LINES}?    : "
          f"{h['main_ever_reached_the_row_figure']}")
    print(f"  file was exactly {ROW_CLAIM_MAIN_LINES} at : "
          f"{h['file_was_exactly_the_row_figure_at']}")
    g = h["growth"]
    print(f"  growth                    : {g['from']['main_lines']} "
          f"({g['from']['date']}) -> {g['to']['main_lines']} "
          f"({g['to']['date']})  = +{g['lines_added']} lines")
    print()
    print("M5  CONTENTION")
    print(f"  clusters touching it      : "
          f"{c.get('n_clusters_touching_this_file')} of "
          f"{c.get('n_clusters_total')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
