"""CL-888 measurement: what stands behind each research note's SIMULATION leg.

Read-only. Reads research/R-*.md, scripts/, artifacts/ in THIS tree, git history
for when a note was added, and (with --verdicts PATH) the live gate-run store
data/governance/gate_verdicts.jsonl. Writes nothing; prints one JSON document.
No clock, no randomness: the same tree gives the same output.

The readings it compares (each is a way to read the leg, not a proposal):
  W   today's: any match of r24_conformance._SIMULATION in the text
  S1  the note names a scripts/mc_*.py that EXISTS in the tree
  S2  S1, or the note names a path under artifacts/ that exists
  S3  S1 and that script has a row in the gate-run store
  S4  S1 and the script's own text names the note (the script says it is this note's)

Usage:  py -3.14 research/measure_cl888_sim_leg.py [--verdicts PATH] [--names]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, REPO)
import r24_conformance as r24  # noqa: E402

_PATH = re.compile(r"scripts/(mc_[a-z0-9_]+\.py)", re.I)
_WORLDS = re.compile(r"\b\d[\d,]*\s+worlds\b", re.I)
_WORD = re.compile(r"\bsimulat(?:ion|ed)\b", re.I)
_ARTIFACT = re.compile(r"artifacts/[A-Za-z0-9_.\-/]+")
_MEASURE = re.compile(r"(?:research|scripts)/((?:measure|sim|replay|census)_[A-Za-z0-9_]+\.py)")
_SENT = re.compile(r"[^.\n]*\bsimulat(?:ion|ed)\b[^.\n]*", re.I)
_TEST = re.compile(r"tests/(test_[A-Za-z0-9_]+[.]py)")
_ANYPY = re.compile(r"(?:scripts|research|tools)/([A-Za-z0-9_]+[.]py)")
_NONE = re.compile(r"(no figure|no threshold|not applicable|none (?:is |was )?(?:run|owed)|not (?:yet )?run\b|"
                   r"no simulation|owed at the build|does not apply|nothing to simulate)", re.I)
_NEG = re.compile(r"\b(no|not|never|without|planned|owed|pending|to be|will be|none)\b", re.I)


def git(*a: str) -> str:
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, encoding="utf-8",
                          errors="replace").stdout


def added_dates() -> dict:
    """note name -> (date, sha) of the commit that ADDED it."""
    out, cur = {}, None
    log = git("log", "--diff-filter=A", "--name-only", "--format=@%H %cs", "--", "research")
    for line in log.splitlines():
        if line.startswith("@"):
            sha, day = line[1:].split()
            cur = (day, sha)
        elif line.startswith("research/R-") and line.endswith(".md") and line.count("/") == 1:
            out.setdefault(os.path.basename(line), cur)      # newest-first log: keep overwriting below
            out[os.path.basename(line)] = cur                # the OLDEST add wins (last seen)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verdicts", default=None)
    ap.add_argument("--names", action="store_true")
    ap.add_argument("--since", default="2026-11-19", help="the forward-only cutover probed (CL-863 landed)")
    args = ap.parse_args()

    ran = {}
    if args.verdicts and os.path.isfile(args.verdicts):
        for line in open(args.verdicts, encoding="utf-8", errors="replace"):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            g = os.path.basename(str(row.get("gate", "")))
            ran.setdefault(g, set()).add(str(row.get("verdict")))

    scripts = {n: open(os.path.join(REPO, "scripts", n), encoding="utf-8", errors="replace").read()
               for n in os.listdir(os.path.join(REPO, "scripts")) if n.startswith("mc_") and n.endswith(".py")}
    added = added_dates()
    rdir = os.path.join(REPO, "research")
    rows = {}
    for name in sorted(os.listdir(rdir)):
        if not (name.startswith("R-") and name.endswith(".md")):
            continue
        text = open(os.path.join(rdir, name), encoding="utf-8", errors="replace").read()
        legs = r24.note_legs(text)
        named = sorted(set(m.lower() for m in _PATH.findall(text)))
        exist = [n for n in named if n in scripts]
        arts = sorted(set(a.rstrip(".,;)`") for a in _ARTIFACT.findall(text)))
        arts_ok = [a for a in arts if os.path.exists(os.path.join(REPO, a))]
        meas = sorted(set(_MEASURE.findall(text)))
        meas_ok = [m for m in meas if os.path.exists(os.path.join(REPO, "research", m))
                   or os.path.exists(os.path.join(REPO, "scripts", m))]
        sents = _SENT.findall(text)
        # the SIMULATION PART of the note: every section whose heading carries the word, plus every
        # paragraph that carries it; a file named there is named AS the leg, not merely somewhere
        part, keep = [], False
        for para in re.split(r"\n\s*\n", text):
            head = para.lstrip().startswith("#")
            if head:
                keep = bool(_WORD.search(para.splitlines()[0]))
            if keep or _WORD.search(para) or _WORLDS.search(para):
                part.append(para)
        part = "\n".join(part)
        part_files = [("tests", t) for t in _TEST.findall(part)] + [
            (d, m) for m in _ANYPY.findall(part) for d in ("scripts", "research", "tools")]
        part_ok = sorted(set(f"{d}/{m}" for d, m in part_files if os.path.exists(os.path.join(REPO, d, m))))
        other = {k: v for k, v in legs.items() if k != "simulation"}
        rows[name] = {
            "W": legs["simulation"],
            "others_ok": all(other.values()),
            "four_step": r24.four_step_step(text),
            "by_path": bool(named), "by_worlds": bool(_WORLDS.search(text)), "by_word": bool(sents),
            "named": named, "exist": exist, "missing": [n for n in named if n not in scripts],
            "S1": bool(exist), "S2": bool(exist) or bool(arts_ok),
            "S3": any(n in ran for n in exist),
            "S4": any(name in scripts[n] or name[:-3] in scripts[n] for n in exist),
            "r24_ok": any(not r24.conforms(r24.read_r24(os.path.join(REPO, "scripts", n))) for n in exist),
            "measure_script": bool(meas_ok),
            "names_existing_test": any(os.path.exists(os.path.join(REPO, "tests", t)) for t in _TEST.findall(text)),
            "names_existing_other_script": any(
                not m.startswith("mc_") and any(os.path.exists(os.path.join(REPO, d, m))
                                                for d in ("scripts", "research", "tools"))
                for m in _ANYPY.findall(text)),
            "says_none_run": bool(_NONE.search(text)),
            "part_names_existing_file": bool(part_ok),
            "part_names_existing_mc": any(x.startswith("scripts/mc_") for x in part_ok),
            "part_names_existing_test": any(x.startswith("tests/") for x in part_ok),
            "every_word_negated": bool(sents) and all(_NEG.search(s) for s in sents),
            "added": added.get(name, (None, None))[0], "added_sha": added.get(name, (None, None))[1],
        }

    def conf(key):      # conforming when the simulation leg is read by `key`
        return [n for n, r in rows.items() if r["others_ok"] and r[key]]

    W = set(conf("W"))
    tally = {"notes": len(rows), "gates_in_tree": len(scripts), "gates_with_a_run_row": len(ran)}
    for key in ("W", "S1", "S2", "S3", "S4"):
        c = set(conf(key))
        non = [n for n in rows if n not in c]
        tally[key] = {"conforming": len(c), "nonconforming": len(non),
                      "nonconforming_less_four_step": sum(1 for n in non if not rows[n]["four_step"]),
                      "lost_against_W": len(W - c)}
    text_only = sorted(n for n in W if not rows[n]["S1"])
    tally["W_conforming_text_only"] = {
        "count": len(text_only),
        "names_a_script_that_is_missing": sum(1 for n in text_only if rows[n]["missing"]),
        "worlds_count_no_script": sum(1 for n in text_only if rows[n]["by_worlds"] and not rows[n]["named"]),
        "the_word_only": sum(1 for n in text_only if not rows[n]["by_worlds"] and not rows[n]["named"]),
        "every_use_of_the_word_negated": sum(1 for n in text_only if rows[n]["every_word_negated"]),
        "names_an_existing_artifact": sum(1 for n in text_only if rows[n]["S2"]),
        "names_an_existing_measure_script": sum(1 for n in text_only if rows[n]["measure_script"]),
        "neither_artifact_nor_measure_script": sum(1 for n in text_only
                                                   if not rows[n]["S2"] and not rows[n]["measure_script"]),
        "says_none_run_or_not_applicable": sum(1 for n in text_only if rows[n]["says_none_run"]),
        "names_an_existing_test_file": sum(1 for n in text_only if rows[n]["names_existing_test"]),
        "names_an_existing_non_mc_script": sum(1 for n in text_only if rows[n]["names_existing_other_script"]),
        "no_runnable_file_of_any_kind": sum(1 for n in text_only if not (
            rows[n]["names_existing_test"] or rows[n]["names_existing_other_script"] or rows[n]["S2"])),
        "simulation_part_names_an_existing_runnable_file": sum(1 for n in text_only
                                                               if rows[n]["part_names_existing_file"]),
        "simulation_part_names_an_existing_test": sum(1 for n in text_only if rows[n]["part_names_existing_test"]),
        "simulation_part_names_no_file_and_says_none_run": sum(
            1 for n in text_only if not rows[n]["part_names_existing_file"] and rows[n]["says_none_run"]),
        "simulation_part_names_no_file_and_does_not_say_none_run": sum(
            1 for n in text_only if not rows[n]["part_names_existing_file"] and not rows[n]["says_none_run"]),
        "says_none_run_and_names_a_test": sum(1 for n in text_only
                                              if rows[n]["says_none_run"] and rows[n]["names_existing_test"]),
    }
    s1 = sorted(n for n in W if rows[n]["S1"])
    tally["W_conforming_script_exists"] = {
        "count": len(s1),
        "script_has_a_run_row": sum(1 for n in s1 if rows[n]["S3"]),
        "script_names_the_note": sum(1 for n in s1 if rows[n]["S4"]),
        "script_r24_conforms": sum(1 for n in s1 if rows[n]["r24_ok"]),
        "also_names_a_missing_script": sum(1 for n in s1 if rows[n]["missing"]),
    }
    # scripts shared by several notes: a borrowed leg is one run counted more than once
    users = {}
    for n in s1:
        for g in rows[n]["exist"]:
            users.setdefault(g, []).append(n)
    only_shared = [n for n in s1 if all(len(users[g]) > 1 for g in rows[n]["exist"])]
    tally["script_sharing"] = {"scripts_named_by_conforming_notes": len(users),
                               "named_by_more_than_one_note": sum(1 for v in users.values() if len(v) > 1),
                               "most_notes_on_one_script": max((len(v) for v in users.values()), default=0),
                               "notes_whose_every_script_is_shared": len(only_shared)}
    # forward-only: what a landing-time check would have met since the probed cutover
    new = sorted(n for n, r in rows.items() if r["added"] and r["added"] >= args.since)
    born_marked = []
    for n in new:
        t = git("show", f"{rows[n]['added_sha']}:research/{n}")
        if r24.four_step_step(t) is not None:
            born_marked.append(n)
    tally["forward_only"] = {
        "since": args.since, "notes_added": len(new),
        "added_carrying_the_four_step_marker": len(born_marked),
        "of_those_now_W_conforming": sum(1 for n in born_marked if n in W),
        "of_those_now_text_only": sum(1 for n in born_marked if n in W and not rows[n]["S1"]),
        "added_unmarked": len(new) - len(born_marked),
        "added_unmarked_text_only": sum(1 for n in new if n not in born_marked and n in W and not rows[n]["S1"]),
        "added_unmarked_text_only_saying_none_run": sum(
            1 for n in new if n not in born_marked and n in W and not rows[n]["S1"] and rows[n]["says_none_run"]),
        "added_unmarked_script_exists_but_part_does_not_name_it": sum(
            1 for n in new if n not in born_marked and n in W and rows[n]["S1"]
            and not rows[n]["part_names_existing_mc"]),
    }
    # the run store: how long after a gate is first committed does its first run row appear?
    first_on = {}
    if args.verdicts and os.path.isfile(args.verdicts):
        for line in open(args.verdicts, encoding="utf-8", errors="replace"):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            g, on = os.path.basename(str(row.get("gate", ""))), str(row.get("on") or "")
            if on and (g not in first_on or on < first_on[g]):
                first_on[g] = on
    gate_added, cur = {}, None
    for line in git("log", "--diff-filter=A", "--name-only", "--format=@%cs", "--", "scripts").splitlines():
        if line.startswith("@"):
            cur = line[1:]
        elif line.startswith("scripts/mc_") and line.endswith(".py"):
            gate_added[os.path.basename(line)] = cur
    import datetime as _dt
    store_from = min(first_on.values()) if first_on else None
    lags = []
    for g, day in gate_added.items():
        if store_from and day and day > store_from and g in scripts:
            lags.append(((_dt.date.fromisoformat(first_on[g]) - _dt.date.fromisoformat(day)).days)
                        if g in first_on else None)
    seen = sorted(x for x in lags if x is not None)
    tally["run_store"] = {
        "first_row_on": store_from, "gates_in_tree_without_any_row": len([g for g in scripts if g not in ran]),
        "gates_first_committed_after_the_store_began": len(lags),
        "of_those_with_no_row_yet": sum(1 for x in lags if x is None),
        "of_those_with_a_row_on_the_commit_day_or_before": sum(1 for x in seen if x <= 0),
        "of_those_with_a_first_row_one_or_more_days_later": sum(1 for x in seen if x >= 1),
        "median_days_to_first_row": (seen[len(seen) // 2] if seen else None),
        "verdicts_seen": sorted({v for vs in ran.values() for v in vs}),
        "gates_with_a_row_but_never_GREEN": sum(1 for g, vs in ran.items() if g in scripts and "GREEN" not in vs),
    }
    # ---- added for the refined option (note section "Step 1, continued"): the declared line, the
    # back-reference, the order of gate and note, and how often a post-cutover note is touched
    line = re.compile(r"^\*\*Simulation leg\b[^\n]*", re.M | re.I)
    with_line = {n: line.findall(open(os.path.join(rdir, n), encoding="utf-8", errors="replace").read())
                 for n in rows}
    with_line = {n: v for n, v in with_line.items() if v}
    line_has_file = [n for n, v in with_line.items()
                     if any(_PATH.search(x) or _TEST.search(x) for x in v)]
    gate_day = {}
    cur = None
    for ln in git("log", "--diff-filter=A", "--name-only", "--format=@%H %cs", "--", "scripts").splitlines():
        if ln.startswith("@"):
            cur = tuple(ln[1:].split())
        elif ln.startswith("scripts/mc_") and ln.endswith(".py"):
            gate_day[os.path.basename(ln)] = cur
    later, same, earlier = [], [], []
    for n in s1:
        r = rows[n]
        ds = [gate_day[g] for g in r["exist"] if g in gate_day]
        if not ds or not r["added"]:
            continue
        if any(sha == r["added_sha"] for sha, _ in ds):
            same.append(n)
        elif all(day > r["added"] for _, day in ds):
            later.append(n)
        else:
            earlier.append(n)
    new_s1 = [n for n in new if n in W and rows[n]["S1"]]
    touches = {n: len(git("log", "--format=%H", "--", f"research/{n}").split()) for n in new}
    tally["refined_option"] = {
        "notes_already_carrying_a_Simulation_leg_line": len(with_line),
        "of_those_the_line_names_an_mc_script_or_a_test": len(line_has_file),
        "of_those_the_line_names_no_file": len(with_line) - len(line_has_file),
        "script_first_committed_in_the_notes_own_first_commit": len(same),
        "every_script_first_committed_on_a_later_day_than_the_note": len(later),
        "a_script_committed_on_or_before_the_notes_day": len(earlier),
        "new_notes_with_an_existing_script": len(new_s1),
        "of_those_script_names_the_note": sum(1 for n in new_s1 if rows[n]["S4"]),
        "of_those_script_r24_conforms": sum(1 for n in new_s1 if rows[n]["r24_ok"]),
        "text_only_saying_none_run_that_name_an_existing_test": sum(
            1 for n in text_only if rows[n]["says_none_run"] and rows[n]["names_existing_test"]),
        "text_only_saying_none_run_that_name_no_test": sum(
            1 for n in text_only if rows[n]["says_none_run"] and not rows[n]["names_existing_test"]),
        "commits_touching_a_note_added_since_the_cutover": {
            "notes": len(touches), "commits": sum(touches.values()),
            "notes_touched_more_than_once": sum(1 for v in touches.values() if v > 1)},
    }
    rec = r24.load_ratchet(REPO) or {}
    rec_ok = [n for n, v in rec.get("notes", {}).items() if v.get("conforms")]
    tally["recorded_ratchet"] = {
        "file": os.path.relpath(r24.ratchet_path(REPO), REPO).replace("\\", "/"),
        "notes_recorded": len(rec.get("notes", {})), "recorded_conforming": len(rec_ok),
        "would_regress_under_S1": sorted(n for n in rec_ok if n in rows and not (rows[n]["others_ok"] and rows[n]["S1"])),
        "would_regress_under_S2": sorted(n for n in rec_ok if n in rows and not (rows[n]["others_ok"] and rows[n]["S2"])),
    }
    by_month = {}
    for n in text_only:
        by_month[(rows[n]["added"] or "unknown")[:7]] = by_month.get((rows[n]["added"] or "unknown")[:7], 0) + 1
    tally["text_only_by_month_added"] = dict(sorted(by_month.items()))
    out = {"head": git("rev-parse", "--short=8", "HEAD").strip(), "tally": tally}
    if args.names:
        out["text_only"] = {n: {k: rows[n][k] for k in ("missing", "by_worlds", "every_word_negated", "S2",
                                                        "measure_script", "added", "says_none_run",
                                                        "names_existing_test", "names_existing_other_script")} for n in text_only}
        out["born_marked"] = born_marked
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
