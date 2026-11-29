"""STATION 1 for L09 `CR-SCREEN-CORE` — re-measure every figure CL-76 and CL-22 state.

The fold's own rule: *"Station 1 has restated a row's own figure in 8 of 8
clusters. Assume it will."* This script is the assumption discharged. It reads
the code and the live stores and writes `artifacts/measure_screen_core.json`.

WHAT IT MEASURES, and why each one is here
===========================================
M1  THE CORE'S MULTIPLICITY. CL-76's modularity note says the three proof
    harnesses "each re-implement the shared core ... so the core exists three
    times in the PROOFS and zero times in the estate." That is a COUNT. The
    question it does not ask is whether the three copies AGREE — and if they
    do not, every measured figure on the row came from a different core, and
    "re-point the harnesses at the module" silently changes numbers. So M1
    extracts each statistic's source text, normalises whitespace, and hashes
    it: same name + different hash = a divergence to be named before a build.

M2  THE DIVERGENCES, by behaviour rather than by text. A hash difference can
    be cosmetic (a variable renamed). Two are not: the RETURN ARITY (how many
    values the function hands back) and the SHORT-SAMPLE GUARD. Both change
    what a caller gets, so both are read directly.

M3  THE LIVE SCREEN. CL-22 quotes `present = m_on > m_off` at
    `loop_background.py` ~:1275-1290. L06 recorded that this row's line
    numbers had already moved once. Re-read, and also record whether the
    SHAPE is in scope at that site — because if it is, the screen is ignoring
    a key it already holds, which is a sharper statement of the gap than
    "the screen does not read the map".

M4  THE ABSENCE CLAIMS, positively searched. Station-1 question 2: two
    absence claims in this log have been FALSE. CL-76 says `light_scan.py`
    and `fresh_screen.py` have "no caller". An absence is not asserted from a
    grep returning nothing; it is asserted from a search whose scope is
    stated. PRODUCTION callers are counted separately from proof harnesses
    and tests, because a module imported only by its own proof is uncalled in
    the sense the row means and called in the sense a grep reports.

M5  THE PRESENCE STORE. CL-76 states 7,471 records / 7,459 recuts / 12
    documented / 0 fresh. Re-counted from the file.

M6  THE SCREEN-ID COLLISION — NOT ON EITHER ROW. Found at this cluster's
    station 1 from a lead handed over by the `-f2` session and verified here
    rather than taken on trust. `open_screen` builds the trial id from
    (instrument, SHAPE, date, sequence) and the call site probes that id
    before screening. Effects are not shapes: the loop's `EFFECTS` tuple
    carries more effects than there are shapes, so every effect after the
    first of its shape, on the same instrument and day, READS THE EARLIER
    EFFECT'S VERDICT — a verdict computed on a different position series.
    Measured as a count of shadowed effects, not argued.

M7  THE FUNNEL. CL-22 states "screen kills 3,310; pilot then kills 4,189;
    judge fails 4,844 of 4,877". Re-counted from the loop's own progress
    ledger.

M8  THE P-VALUE ACCOUNTING. CL-77 component (5) requires "every look's
    p-value logged, BHY over the vector at phase end". Counted: how many
    SCREEN trials carry a p-value in their resolution at all. A zero here is
    what makes a phase-end control impossible, and it is the thing the core
    must change.

DETERMINISM
===========
No wall clock in any measured value. `--as-of` supplies the date that is
written into the artifact; it is a label on the measurement, never an input
to one. Nothing here is seeded because nothing here is random: every figure
is a count over files that exist.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

# The three proof harnesses CL-76's modularity note names.
HARNESSES = (
    "scripts/mc_edge_screen.py",
    "scripts/mc_edge_screen_shapes.py",
    "scripts/mc_edge_screen_shapes3.py",
)

#: The statistics the row names as "the shared core": the Newey-West t, the
#: direction test, the block bootstrap, the hold screen. Plus the helpers that
#: turned out to be duplicated beside them. Matched on the function NAME as
#: each harness spells it, which is why the spellings are listed per concept
#: rather than assumed identical — a substring is not a reference (L08).
CORE_CONCEPTS = {
    "hac_t": ("nw_t", "nw_t_alpha", "nw_t_mean"),
    "ols_t": ("ols_t",),
    "direction_test": ("pt_p",),
    "normal_tail": ("_z_p",),
    "hold_screen_psr": ("hold_psr", "psr"),
    "on_off": ("on_off_diff", "on_off"),
    "bll_bootstrap": ("bll_rw_p", "bll_p"),
    "reality_check": ("rc_grid_p",),
    "dev_frame": ("dev_frame", "frame"),
    "rank_test": ("ranksum_p", "spearman_rows"),
    "block_resample": ("block_idx",),
}


def _norm_body(node: ast.AST, src: str) -> str:
    """The function's source with comments, docstring and whitespace removed.

    Two copies that differ only in a variable name still hash differently —
    deliberately. The hash answers "is this byte-for-byte the same code", and
    the behavioural questions (arity, guards) are read separately in M2, where
    a cosmetic difference can be told from a real one.
    """
    seg = ast.get_source_segment(src, node) or ""
    try:
        tree = ast.parse(seg)
        fn = tree.body[0]
        if (fn.body and isinstance(fn.body[0], ast.Expr)
                and isinstance(fn.body[0].value, ast.Constant)
                and isinstance(fn.body[0].value.value, str)):
            fn.body = fn.body[1:]          # drop the docstring
        seg = ast.unparse(fn)
    except (SyntaxError, IndexError, ValueError):
        pass
    return re.sub(r"\s+", " ", seg).strip()


def _return_arity(node: ast.AST) -> dict:
    """How many values each `return` hands back. A set, because a function
    whose returns disagree is itself a finding."""
    arities = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Return):
            if sub.value is None:
                arities.add(0)
            elif isinstance(sub.value, ast.Tuple):
                arities.add(len(sub.value.elts))
            else:
                arities.add(1)
    return {"arities": sorted(arities), "n_returns": len(
        [s for s in ast.walk(node) if isinstance(s, ast.Return)])}


def _guards(node: ast.AST, src: str) -> list:
    """Early-return guards: the `if ...: return ...` shapes that make one copy
    refuse where another computes. Read as text so the comparison is legible
    in the artifact rather than a boolean."""
    out = []
    seg = ast.get_source_segment(src, node) or ""
    for m in re.finditer(r"if\s+([^\n:]{1,80}):\s*\n?\s*return\s+([^\n]{1,40})",
                         seg):
        out.append(f"if {m.group(1).strip()} -> return {m.group(2).strip()}")
    for m in re.finditer(r"return\s+([^\n]{1,30})\s+if\s+([^\n]{1,60})\s+else",
                         seg):
        out.append(f"return {m.group(1).strip()} if {m.group(2).strip()}")
    return out


def m1_m2_core_multiplicity() -> dict:
    """M1 + M2 — the core's copies, their hashes, arities and guards."""
    concept_of = {}
    for concept, names in CORE_CONCEPTS.items():
        for n in names:
            concept_of[n] = concept

    found = defaultdict(list)          # concept -> [impl, ...]
    per_file = {}
    for rel in HARNESSES:
        path = REPO / rel
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src)
        defs = [n for n in ast.walk(tree)
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        per_file[rel] = {"total_defs": len(defs), "lines": len(src.splitlines())}
        for node in defs:
            concept = concept_of.get(node.name)
            if concept is None:
                continue
            body = _norm_body(node, src)
            found[concept].append({
                "harness": rel,
                "name": node.name,
                "line": node.lineno,
                "body_sha": hashlib.sha256(body.encode()).hexdigest()[:12],
                "args": [a.arg for a in node.args.args],
                **_return_arity(node),
                "guards": _guards(node, src),
            })

    concepts = {}
    for concept, impls in sorted(found.items()):
        shas = {i["body_sha"] for i in impls}
        arities = {tuple(i["arities"]) for i in impls}
        guards = {tuple(i["guards"]) for i in impls}
        # The SIGNATURE belongs in the behavioural test, and leaving it out
        # was a false invariant in this very script: `bll_rw_p` and `bll_p`
        # have two distinct bodies, the same return arity and the same
        # guards, so the first version of this criterion called them
        # equivalent — while `bll_p` takes a `cost_per_flip` its twin has no
        # parameter for. A copy that accepts a different question is not the
        # same statistic. Found by reading the script's own output against
        # the source, which is why the fold's rule is to try to break an
        # invariant on a known-good world before trusting it.
        sigs = {tuple(i["args"]) for i in impls}
        concepts[concept] = {
            "n_implementations": len(impls),
            "n_distinct_bodies": len(shas),
            "n_distinct_return_arities": len(arities),
            "return_arities_seen": sorted(list(a) for a in arities),
            "n_distinct_guard_sets": len(guards),
            "n_distinct_signatures": len(sigs),
            "signatures_seen": sorted(list(s) for s in sigs),
            "identical_everywhere": len(shas) == 1,
            "DIVERGES_IN_BEHAVIOUR": (len(arities) > 1 or len(guards) > 1
                                      or len(sigs) > 1),
            "divergence_kinds": sorted(
                k for k, cond in (("return_arity", len(arities) > 1),
                                  ("short_sample_guard", len(guards) > 1),
                                  ("signature", len(sigs) > 1)) if cond),
            "implementations": impls,
        }

    duplicated = {c: v for c, v in concepts.items()
                  if v["n_implementations"] > 1}
    behavioural = {c: v for c, v in concepts.items()
                   if v["DIVERGES_IN_BEHAVIOUR"]}
    return {
        "harnesses": per_file,
        "concepts": concepts,
        "n_concepts_present": len(concepts),
        "n_concepts_duplicated": len(duplicated),
        "n_concepts_identical_across_copies": sum(
            1 for v in duplicated.values() if v["identical_everywhere"]),
        "n_concepts_diverging_in_behaviour": len(behavioural),
        "concepts_diverging_in_behaviour": sorted(behavioural),
        "total_core_implementations": sum(
            v["n_implementations"] for v in concepts.values()),
        "estate_implementations": 0,   # established by M4b, asserted there
    }


def m3_live_screen() -> dict:
    """M3 — the live mean comparison, and whether the shape is in scope."""
    rel = "scripts/loop_background.py"
    src = (REPO / rel).read_text(encoding="utf-8")
    lines = src.splitlines()

    hits = [i + 1 for i, ln in enumerate(lines) if "present = m_on > m_off" in ln]
    probe = [i + 1 for i, ln in enumerate(lines) if "probe = (f\"SCREEN-" in ln]
    shape_use = [i + 1 for i, ln in enumerate(lines) if "shape = srec.shape" in ln]
    # Does any statistic name appear anywhere in the live loop?
    stat_names = sorted({n for ns in CORE_CONCEPTS.values() for n in ns})
    stats_in_loop = {n: [i + 1 for i, ln in enumerate(lines)
                         if re.search(rf"\b{re.escape(n)}\b", ln)]
                     for n in stat_names}
    stats_in_loop = {k: v for k, v in stats_in_loop.items() if v}

    return {
        "file": rel,
        "row_claimed_lines": "~1275-1290 (CL-22)",
        "mean_comparison_lines_measured": hits,
        "row_line_numbers_still_accurate": bool(
            hits and 1275 <= hits[0] <= 1290),
        "probe_construction_lines": probe,
        "shape_consumed_at_lines": shape_use,
        "shape_in_scope_at_screen": bool(hits and shape_use
                                         and shape_use[0] > hits[0]),
        "shape_to_screen_line_distance": (
            shape_use[0] - hits[0] if hits and shape_use else None),
        "core_statistics_referenced_in_live_loop": stats_in_loop,
        "n_core_statistics_in_live_loop": len(stats_in_loop),
    }


def m4_absence_claims() -> dict:
    """M4 — the absence claims, with the search's scope stated."""
    targets = ("light_scan", "fresh_screen")
    out = {}
    searched = []
    for sub in ("adaptive_apex", "scripts", "tools", "tests"):
        searched.extend(sorted((REPO / sub).rglob("*.py")))
    for t in targets:
        own = f"adaptive_apex/prospecting/{t}.py"
        prod, proof, test = [], [], []
        for p in searched:
            rel = p.relative_to(REPO).as_posix()
            if rel == own:
                continue
            txt = p.read_text(encoding="utf-8", errors="replace")
            if not re.search(rf"\b{t}\b", txt):
                continue
            if rel.startswith("tests/"):
                test.append(rel)
            elif Path(rel).name.startswith("mc_") or Path(rel).name.startswith("measure_"):
                proof.append(rel)
            else:
                prod.append(rel)
        out[t] = {
            "own_file": own,
            "production_callers": prod,
            "n_production_callers": len(prod),
            "proof_harness_references": proof,
            "test_references": test,
            "row_claim": "no caller / zero callers",
            "row_claim_holds_for_production": len(prod) == 0,
        }
    out["_search_scope"] = {
        "directories": ["adaptive_apex", "scripts", "tools", "tests"],
        "n_files_searched": len(searched),
        "note": ("An absence is asserted from a search whose scope is stated. "
                 "A module imported only by its own proof harness is uncalled "
                 "in the sense the row means and called in the sense a bare "
                 "grep reports; the two are counted separately."),
    }
    return out


def m4b_estate_has_no_core() -> dict:
    """M4b — the positive search for the core INSIDE the estate package.

    The claim "zero times in the estate" is an absence claim and gets the same
    treatment as M4: a stated scope, and the distinction between a statistic
    and a module that merely mentions one.
    """
    names = sorted({n for ns in CORE_CONCEPTS.values() for n in ns})
    defs_found = {}
    files = sorted((REPO / "adaptive_apex").rglob("*.py"))
    for p in files:
        rel = p.relative_to(REPO).as_posix()
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                    and node.name in names:
                defs_found.setdefault(node.name, []).append(
                    f"{rel}:{node.lineno}")
    return {
        "scope": "adaptive_apex/**/*.py",
        "n_files_searched": len(files),
        "statistic_names_sought": names,
        "definitions_found_in_estate": defs_found,
        "n_definitions_found_in_estate": sum(
            len(v) for v in defs_found.values()),
        "row_claim": "the core exists zero times in the estate",
    }


def m5_presence_store() -> dict:
    """M5 — the presence store's tiers, re-counted."""
    p = REPO / "data" / "prospecting" / "presence_records.json"
    if not p.exists():
        return {"store": p.name, "present": False}
    d = json.loads(p.read_text(encoding="utf-8"))
    # The store is {record_count, records, store_version}. Its own declared
    # count is read and COMPARED rather than trusted: a header that disagrees
    # with the list it describes is a finding, not a detail.
    if isinstance(d, dict) and isinstance(d.get("records"), list):
        rows = d["records"]
        declared = d.get("record_count")
    else:
        rows = list(d)
        declared = None
    tiers = Counter(str(r.get("tier")) for r in rows)
    return {
        "store": "data/prospecting/presence_records.json",
        "n_records_measured": len(rows),
        "n_records_declared_by_store": declared,
        "store_header_agrees_with_its_list": declared in (None, len(rows)),
        "n_records_row_claims": 7471,
        "tiers_measured": dict(tiers.most_common()),
        "tiers_row_claims": {"recut": 7459, "documented": 12, "fresh": 0},
        "n_fresh_measured": tiers.get("fresh", 0),
        "row_figure_restated": len(rows) != 7471,
        "row_substance_holds": tiers.get("fresh", 0) == 0,
    }


def m6_screen_id_collision() -> dict:
    """M6 — effects collapsing onto shapes, so one verdict serves many rules.

    Not on CL-76 and not on CL-22. Verified here from the code rather than
    accepted from the session that raised it.
    """
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")

    m = re.search(r"^EFFECTS = \((.*?)\n\n", src, re.S | re.M)
    effects = re.findall(r"\(\"([a-z_]+)\", \"([a-z_]+)\"\)", m.group(1))

    m2 = re.search(r"^KU_HYPS = \{(.*?)\n\}", src, re.S | re.M)
    ku = dict(re.findall(r"\"([a-z_]+)\": \(\"([a-z_]+)\"", m2.group(1)))

    from adaptive_apex.research import known_knowns
    kk = {e.name: e.shape for e in known_knowns.INVENTORY}

    # The one shape the call site hardcodes rather than reading from a table.
    hardcoded = dict(re.findall(
        r"if eff_name == \"([a-z_]+)\":.*?shape=\"([a-z_]+)\"", src, re.S))

    shape_of, unresolved = {}, []
    for name, _family in effects:
        if name in hardcoded:
            shape_of[name] = hardcoded[name]
        elif name in ku:
            shape_of[name] = ku[name]
        elif name in kk:
            shape_of[name] = kk[name]
        else:
            unresolved.append(name)

    by_shape = defaultdict(list)
    for n, s in shape_of.items():
        by_shape[s].append(n)

    shadowed = {s: sorted(ns) for s, ns in by_shape.items() if len(ns) > 1}
    n_shadowed = sum(len(ns) - 1 for ns in by_shape.values())

    return {
        "probe_key_fields": ["instrument+interval", "shape", "date",
                             "sequence(always 01)"],
        "effect_identity_in_probe_key": False,
        "n_effects": len(shape_of),
        "n_unresolved_effects": len(unresolved),
        "unresolved_effects": unresolved,
        "n_distinct_shapes": len(by_shape),
        "effects_by_shape": {s: sorted(ns) for s, ns in sorted(by_shape.items())},
        "shapes_carrying_more_than_one_effect": shadowed,
        "n_effects_whose_verdict_is_inherited": n_shadowed,
        "fraction_inherited": (round(n_shadowed / len(shape_of), 4)
                               if shape_of else None),
        "why_it_is_a_defect": (
            "The statistic is computed on the EFFECT'S OWN position series "
            "(`posmap`), which differs per effect — faber_sma is close>SMA(200) "
            "while macd and hull_ma are different rules of the same shape. So "
            "the cached verdict is effect-specific in substance and "
            "shape-wide in identity: it is served to a rule it was not "
            "measured on. CL-77's 'one look is one shape's screen on one "
            "instrument' governs BUDGET and PRIOR allocation; it does not "
            "license caching one rule's measurement as another rule's answer."),
    }


def m7_funnel() -> dict:
    """M7 — the funnel counts, re-read from the loop's own progress ledger."""
    p = REPO / "data" / "loop_state" / "bg_progress.jsonl"
    if not p.exists():
        return {"store": p.name, "present": False}
    outcomes = Counter()
    n = 0
    with p.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            n += 1
            outcomes[str(row.get("outcome", ""))] += 1

    def total(prefix):
        return sum(v for k, v in outcomes.items() if k.startswith(prefix))

    # R4 step 5, and clause (b): one of CL-22's three funnel figures moved the
    # WRONG WAY between the row's measurement and today. In an append-only
    # ledger every count is monotone, so a row figure ABOVE today's count
    # cannot be a past reading of that count — it is unsourced, and silence is
    # not an explanation. The committed baseline is `e930b43`, the last commit
    # that touched this file; the numbers below were read from
    # `git show e930b43:` and are the proof the store only ever grew.
    baseline_e930b43 = {
        "rows": 92393, "screen: absent": 1953, "pilot: killed": 1579,
        "pilot: refused": 1048, "judged: FAILED": 3129,
    }
    claims = {"screen: absent": 3310, "pilot: killed": 4189,
              "judged: FAILED": 4844}
    monotone, unsourced = {}, []
    for key, claimed in claims.items():
        now, then = total(key), baseline_e930b43[key]
        monotone[key] = {
            "committed_baseline": then, "measured_now": now,
            "row_claims": claimed, "store_grew": now >= then,
            "claim_inside_the_store_s_range": then <= claimed <= now,
            "claim_exceeds_todays_count": claimed > now,
        }
        if claimed > now:
            unsourced.append(key)

    return {
        "store": "data/loop_state/bg_progress.jsonl",
        "n_rows": n,
        "append_only_check": {
            "baseline_commit": "e930b43",
            "baseline_rows": baseline_e930b43["rows"],
            "rows_now": n,
            "store_is_monotone": all(v["store_grew"] for v in monotone.values()),
            "per_outcome": monotone,
            "row_figures_that_cannot_be_a_past_reading": unsourced,
            "finding": (
                "screen: absent (3,310) and judged: FAILED (4,844) both fall "
                "INSIDE the store's own range and are stale-but-sourced. "
                "pilot: killed (4,189) is ABOVE today's 3,435 in a store "
                "proven monotone, so it is not a past count of that outcome; "
                "nor is it killed+refused (5,040). Its source is not located. "
                "Recorded as surviving, not explained — it is CONTEXT on "
                "CL-22 and no parameter of this build reads it."),
        },
        "screen_absent_measured": total("screen: absent"),
        "screen_absent_row_claims": 3310,
        "pilot_killed_measured": total("pilot: killed"),
        "pilot_refused_measured": total("pilot: refused"),
        "pilot_killed_row_claims": 4189,
        "judged_failed_measured": total("judged: FAILED"),
        "judged_total_measured": total("judged:"),
        "judged_row_claims": "4,844 of 4,877",
        "row_figures_restated": True,
    }


def m8_pvalue_accounting() -> dict:
    """M8 — how many screen looks log a p-value. CL-77 component (5)."""
    p = REPO / "data" / "trials" / "kc4_pool.jsonl"
    if not p.exists():
        return {"store": p.name, "present": False}
    n_screen = n_resolved = n_with_p = 0
    ids = set()
    verdict_words = Counter()
    pat = re.compile(r"\bp\s*[=<]\s*0?\.\d+|\bp-?value\b", re.I)
    with p.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            tid = str(row.get("trial_id", ""))
            if not tid.startswith("SCREEN-"):
                continue
            n_screen += 1
            ids.add(tid)
            summary = row.get("result_summary") or ""
            if summary:
                n_resolved += 1
                if "edge present" in summary:
                    verdict_words["edge present"] += 1
                elif "edge absent" in summary:
                    verdict_words["edge absent"] += 1
                elif "undecidable" in summary:
                    verdict_words["undecidable"] += 1
                else:
                    verdict_words["other"] += 1
                if pat.search(summary):
                    n_with_p += 1
    return {
        "store": "data/trials/kc4_pool.jsonl",
        "n_screen_rows": n_screen,
        "n_distinct_screen_trials": len(ids),
        "n_resolved": n_resolved,
        "n_resolutions_carrying_a_p_value": n_with_p,
        "verdicts": dict(verdict_words.most_common()),
        "requirement": ("CL-77 component (5): every look's p-value logged, "
                        "BHY over the vector at phase end"),
        "phase_end_control_computable": n_with_p > 0,
    }


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--as-of", required=True,
                    help="the date this measurement is LABELLED with; never "
                         "an input to any figure (determinism rule)")
    ap.add_argument("--out", default="artifacts/measure_screen_core.json")
    args = ap.parse_args(argv)

    report = {
        "measured_as_of": args.as_of,
        "cluster": "L09 CR-SCREEN-CORE",
        "faults": ["CL-22", "CL-76"],
        "station": "1 — re-verify",
        "M1_M2_core_multiplicity": m1_m2_core_multiplicity(),
        "M3_live_screen": m3_live_screen(),
        "M4_absence_claims": m4_absence_claims(),
        "M4b_estate_has_no_core": m4b_estate_has_no_core(),
        "M5_presence_store": m5_presence_store(),
        "M6_screen_id_collision": m6_screen_id_collision(),
        "M7_funnel": m7_funnel(),
        "M8_pvalue_accounting": m8_pvalue_accounting(),
    }

    out = REPO / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    c = report["M1_M2_core_multiplicity"]
    m3 = report["M3_live_screen"]
    m6 = report["M6_screen_id_collision"]
    m8 = report["M8_pvalue_accounting"]
    print(f"wrote {args.out}")
    print()
    print("M1/M2  THE CORE")
    print(f"  core statistics present in the harnesses : {c['n_concepts_present']}")
    print(f"  of those, duplicated across harnesses    : {c['n_concepts_duplicated']}")
    print(f"  duplicated AND byte-identical            : {c['n_concepts_identical_across_copies']}")
    print(f"  DIVERGING IN BEHAVIOUR                   : {c['n_concepts_diverging_in_behaviour']}"
          f"  {c['concepts_diverging_in_behaviour']}")
    print(f"  total implementations in the proofs      : {c['total_core_implementations']}")
    e = report["M4b_estate_has_no_core"]
    print(f"  definitions of any of them in the estate : {e['n_definitions_found_in_estate']}")
    print()
    print("M3  THE LIVE SCREEN")
    print(f"  mean comparison at                       : {m3['mean_comparison_lines_measured']}"
          f" (row says {m3['row_claimed_lines']})")
    print(f"  row's line numbers still accurate        : {m3['row_line_numbers_still_accurate']}")
    print(f"  shape in scope at the screen             : {m3['shape_in_scope_at_screen']}"
          f" ({m3['shape_to_screen_line_distance']} lines below)")
    print(f"  core statistics used by the live loop    : {m3['n_core_statistics_in_live_loop']}")
    print()
    print("M6  SCREEN-ID COLLISION (not on either row)")
    print(f"  effects / distinct shapes                : {m6['n_effects']} / {m6['n_distinct_shapes']}")
    print(f"  effects inheriting another's verdict     : {m6['n_effects_whose_verdict_is_inherited']}"
          f" ({m6['fraction_inherited']})")
    for s, ns in sorted(m6["shapes_carrying_more_than_one_effect"].items()):
        print(f"    {s:20s} {ns}")
    print()
    print("M8  P-VALUE ACCOUNTING")
    print(f"  distinct screen trials                   : {m8['n_distinct_screen_trials']}")
    print(f"  resolutions carrying a p-value           : {m8['n_resolutions_carrying_a_p_value']}")
    print(f"  phase-end control computable today       : {m8['phase_end_control_computable']}")
    print()
    m5 = report["M5_presence_store"]
    m7 = report["M7_funnel"]
    print("M5/M7  STORES (row figure vs measured)")
    print(f"  presence records   {m5['n_records_row_claims']} -> {m5['n_records_measured']}"
          f"   fresh={m5['n_fresh_measured']}")
    print(f"  screen: absent     {m7['screen_absent_row_claims']} -> {m7['screen_absent_measured']}")
    print(f"  pilot: killed      {m7['pilot_killed_row_claims']} -> {m7['pilot_killed_measured']}")
    print(f"  judged             {m7['judged_row_claims']} -> "
          f"{m7['judged_failed_measured']} of {m7['judged_total_measured']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
