"""R-CL106-1 step-4 gate: does recommendation 1-prime, worded exactly as pre-registered, read clean
on the SHIPPED detector, move no figure, and leave no haircut citer on R-EST-9?

Pre-registration: research/R-CL106-1-cited-owners-ask.md section 4 (51d20350, amended 59b19a18, ff581482 and cba30446).
Gate r2: r1 (c1bed4b5) read VOID on P2; r2 changes only P2 and the fresh seed (third amendment).
Committed alone after it and before its run; not to be edited before the results.

The path is `adaptive_apex/health/cited_values.py` as shipped: `pairs_in` with an `Owners` built
exactly as `scan` builds it, and `misnamed_in` with the register dict `scan_misnamed` builds. Every
replacement is applied IN MEMORY to the file read from the tree; no file is written but the record.
A replacement whose old text is not found exactly once is a gate ERROR (exit 2), never a pass.

    py -3.14 scripts/mc_cl106_cited_owners.py [--seed N ...] [--write artifacts/mc_cl106/run.json]
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import random
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import cited_values as cv  # noqa: E402

R24 = {
    "red": ["P1 the original seven comments read UNBACKED, 7 of 7",
            "P2 W5 with \"R-CL-16's level, reused: 0.95.\" appended to its block reads MINTRL_CONFIDENCE UNBACKED",
            "P3 the original haircut title against a register without R-EST-16 reads misnamed, 1",
            "P4 the haircut move with one seed-chosen citer dropped leaves 3 R-EST-9 tokens, not 2"],
    "green": ["W1-W7 and H as pre-registered: 0 UNBACKED, 7 of 7 values unchanged, 0 misnamed, "
              "R-EST-9 left only in the two-line alias sentence (2 tokens), 24 lines elsewhere untouched"],
    "same_path": "the shipped cited_values pairs_in / misnamed_in over the same shipped files, "
                 "owners and register built as scan and scan_misnamed build them",
    "seeds": {"fixed": [106, 20261202], "fresh": "int(\"c1bed4b5\", 16), the r1 gate commit"},
}

# ---------------------------------------------------------------- the seven wordings (verbatim) --
W = {
    "adaptive_apex/health/checkers/double_loop.py": (
        "#: Ambiguity floor for asking the owner (H19's threshold, reused: if a\n"
        "#: weighted-sum goal's ambiguity exceeds 0.10 the checker refuses to\n"
        "#: optimise and asks). Nothing new is chosen.\n",
        "#: Ambiguity floor for asking the owner: if a weighted-sum goal's ambiguity\n"
        "#: exceeds 0.10 the checker refuses to optimise and asks. CHOSEN A PRIORI by\n"
        "#: the health checker v8 build (9836fa79, 2026-09-09); no ruling sets it. The\n"
        "#: H19 block measured an ambiguity of 0.20 for weighted sums and states no\n"
        "#: threshold (CL-106, R-CL106-1, provisional).\n",
        "AMBIGUITY_FLOOR"),
    "adaptive_apex/health/closure_chain.py": (
        "#: H33's window: \"3 in a 4-week window\" (learning_health.RECURRENCE_LIMIT).\n",
        "#: The window of the H33 recurrence escalation, 28 days: RATIFIED in ledger\n"
        "#: addendum 257 (Hussain, \"confirm\", on \"the SAME 3-in-28-day escalation every\n"
        "#: other class uses\"). The H33 block in the master states no window (CL-106).\n",
        "CHART_WINDOW_DAYS"),
    "adaptive_apex/health/gap_escalation.py": (
        "#: H33's own window (the class_maturity note: \"recurring past 3 in 28 days\").\n",
        "#: The window of the H33 recurrence escalation, 28 days: RATIFIED in ledger\n"
        "#: addendum 257 (Hussain, \"confirm\", \"3-in-28-day\"); the H33 block states none (CL-106).\n",
        "WINDOW_DAYS"),
    "adaptive_apex/research/design_sims/tablesim.py": (
        "# ruled qualifying moves/day (H37 list rate)",
        "# qualifying moves/day: addendum 223 mechanised Hussain's criterion \"top gainers "
        "of the day\" as top 3 per UTC day (CL-106)",
        "MOVER_RATE"),
    "adaptive_apex/research/deflated_sharpe.py": (
        "#: R1 — BASIS: **primary source cited**, and it is not a new choice. R-CL-16\n"
        "#: states in terms that *\"the 95% confidence is the same level used for MinTRL\n"
        "#: and PSR; nothing new is chosen\"*, and the drawdown stop-out quantile uses\n"
        "#: the same level. Picking a different one here would put two confidence\n"
        "#: levels in one gate.\n",
        "#: R1 — BASIS: **primary source cited.** Bailey & López de Prado (2012), \"The\n"
        "#: Sharpe Ratio Efficient Frontier\", state MinTRL \"subject to a confidence level\n"
        "#: of 95%\": the level is their choice, adopted here, and the drawdown stop-out\n"
        "#: quantile uses the same level. Picking a different one here would put two\n"
        "#: confidence levels in one gate. *(Corrected 2026-12-02, CL-106 / R-CL106-1,\n"
        "#: provisional: this comment quoted R-CL-16 as stating the level; the register\n"
        "#: text of R-CL-16 states none.)*\n",
        "MINTRL_CONFIDENCE"),
    "adaptive_apex/research/drawdown_limit.py": (
        "#: R1 — BASIS: **primary source cited.** R-CL-16: \"the 95% confidence is the\n"
        "#: same level used for MinTRL and PSR; nothing new is chosen.\"\n",
        "#: R1 — BASIS: **primary source cited.** The 95% of Bailey & López de Prado\n"
        "#: (2012, 2014), adopted, the same level as MinTRL's. *(Corrected 2026-12-02,\n"
        "#: CL-106 / R-CL106-1, provisional: this comment quoted R-CL-16 as stating the\n"
        "#: level; the register text of R-CL-16 states none.)*\n",
        "DRAWDOWN_CONFIDENCE"),
    "scripts/mc_cl199_forward_stopout.py": (
        "# criterion S: R-CL-16's ruled 95% confidence",
        "# criterion S: 1 - 0.95, the drawdown limit's confidence (Bailey & López de "
        "Prado's 95%, adopted; CL-106)",
        "SIZE_MAX"),
}
#: r2 (third amendment): appended to the END of W5's block, where no basis word is within CLAIM_REACH
P2_PLANT = ("#: text of R-CL-16 states none.)*\n",
            "#: text of R-CL-16 states none.)*\n#: R-CL-16's level, reused: 0.95.\n")

# ---------------------------------------------------------------------------- the haircut (H) --
H_FILES = ["adaptive_apex/runtime/regime_forecast.py", "scripts/cross_asset_loop.py",
           "scripts/regime_loop.py", "tests/test_forecast_haircut.py",
           "tests/test_f11_regime_modules.py"]
H_TITLE_OLD = "#: **R-EST-9 — THE CALIBRATION HAIRCUT. Ruled by Hussain, 2026-08-25.**\n"
H_TITLE_NEW = ("#: **R-EST-16 — THE CALIBRATION HAIRCUT. Ruled by Hussain, 2026-08-25.** (Titled R-EST-9 in\n"
               "#: ledger addendum 82; the register's R-EST-9 is the 2026-08-14 oracle ruling.)\n")
H_ALIAS_LINE = "#: ledger addendum 82; the register's R-EST-9 is the 2026-08-14 oracle ruling.)"
R_EST_16_TEXT = ("The exit monitor's probability is shrunk toward a base rate before it is allowed "
                 "to move a regime forecast: p_adj = base + 0.5 * (p_raw - base)")
R_EST_16_BASIS = "the calibration haircut, titled R-EST-9 in ledger addendum 82"
TOKEN = re.compile(r"R-EST-9(?!\d)")
SCAN_DIRS = ("adaptive_apex", "scripts", "tools", "tests")


class GateError(Exception):
    pass


def read(rel: str) -> str:
    with open(os.path.join(REPO, rel), encoding="utf-8", newline="") as f:
        return f.read()


def nl(src: str) -> str:
    return "\r\n" if "\r\n" in src else "\n"


def replace_once(src: str, old: str, new: str, where: str) -> str:
    e = nl(src)
    old_e, new_e = old.replace("\n", e), new.replace("\n", e)
    n = src.count(old_e)
    if n != 1:
        raise GateError(f"{where}: old text found {n} times, not once")
    return src.replace(old_e, new_e)


def owners():
    import yaml
    from adaptive_apex.governance import ruling_register as rr
    master = yaml.safe_load(open(os.path.join(REPO, cv.MASTER), encoding="utf-8"))
    ledger = open(os.path.join(REPO, "MILESTONE_LEDGER.md"), encoding="utf-8", errors="replace").read()
    return cv.Owners({r.ruling_id: r.text for r in rr.RULINGS}, master, cv.DEFAULT_VAULT, ledger,
                     conditional=[r.ruling_id for r in rr.RULINGS if r.trigger_condition])


def register(with_16: bool) -> dict:
    from adaptive_apex.governance import ruling_register as rr
    reg = {r.ruling_id: (r.text + " " + r.basis).lower() for r in rr.RULINGS}
    if with_16:
        reg["R-EST-16"] = (R_EST_16_TEXT + " " + R_EST_16_BASIS).lower()
    return reg


def values(path: str, src: str) -> dict:
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) \
                and isinstance(node.value, ast.Constant):
            out[node.targets[0].id] = node.value.value
    return out


def unbacked(path: str, src: str, own) -> list:
    return [p for p in cv.pairs_in(path, src, own) if p.state == "UNBACKED"]


def haircut_moved(srcs: dict, drop: tuple = ()) -> dict:
    out = {}
    for rel, src in srcs.items():
        if rel == "adaptive_apex/runtime/regime_forecast.py":
            src = replace_once(src, H_TITLE_OLD, H_TITLE_NEW, rel + " title")
        lines = src.split("\n")
        dropped = False
        for i, ln in enumerate(lines):
            if H_ALIAS_LINE in ln or "(Titled R-EST-9 in" in ln:
                continue
            if drop and not dropped and (rel, ln) == drop:
                dropped = True
                continue
            lines[i] = TOKEN.sub("R-EST-16", ln)
        out[rel] = "\n".join(lines)
    return out


def tokens(srcs: dict) -> int:
    return sum(len(TOKEN.findall(s)) for s in srcs.values())


def lines_elsewhere() -> int:
    n = 0
    for d in SCAN_DIRS:
        for dp, _, fs in os.walk(os.path.join(REPO, d)):
            for f in fs:
                if not f.endswith(".py"):
                    continue
                rel = os.path.relpath(os.path.join(dp, f), REPO).replace("\\", "/")
                if rel in H_FILES or rel.startswith("scripts/mc_cl106_cited_owners"):   # the gates themselves
                    continue
                n += sum(1 for ln in read(rel).splitlines() if re.search(r"(?<![\w-])R-EST-9(?![\w-])", ln))
    return n


def run(seed: int, own) -> dict:
    rng = random.Random(seed)
    order = sorted(W)
    rng.shuffle(order)
    res = {"seed": seed, "order": order}
    orig = {rel: read(rel) for rel in order}
    edited = {rel: replace_once(orig[rel], W[rel][0], W[rel][1], rel) for rel in order}
    # H1, H2
    res["H1_unbacked_after"] = sum(len(unbacked(rel, edited[rel], own)) for rel in order)
    res["H1_target_pairs_unbacked_after"] = [
        (rel, W[rel][2]) for rel in order if any(p.name == W[rel][2] for p in unbacked(rel, edited[rel], own))]
    res["H2_values_unchanged"] = sum(
        1 for rel in order if values(rel, orig[rel]).get(W[rel][2]) == values(rel, edited[rel]).get(W[rel][2])
        and W[rel][2] in values(rel, edited[rel]))
    # P1, P2
    res["P1_original_unbacked"] = sum(
        1 for rel in order if any(p.name == W[rel][2] for p in unbacked(rel, orig[rel], own)))
    ds = "adaptive_apex/research/deflated_sharpe.py"
    planted = replace_once(edited[ds], P2_PLANT[0], P2_PLANT[1], "P2")
    res["P2_plant_unbacked"] = any(p.name == "MINTRL_CONFIDENCE" for p in unbacked(ds, planted, own))
    # H3, P3, P4
    hsrc = {rel: read(rel) for rel in H_FILES}
    moved = haircut_moved(hsrc)
    reg16 = register(True)
    res["H3_misnamed_after"] = sum(len(cv.misnamed_in(rel, s, reg16)) for rel, s in moved.items())
    res["H3_tokens_left"] = tokens(moved)
    res["H3_lines_left"] = sum(1 for s in moved.values() for ln in s.split("\n") if TOKEN.search(ln))
    res["H3_alias_lines"] = sum(1 for s in moved.values() for ln in s.split("\n")
                                if H_ALIAS_LINE in ln or "(Titled R-EST-9 in" in ln)
    res["P3_original_title_misnamed"] = sum(
        len(cv.misnamed_in(rel, s, register(False))) for rel, s in hsrc.items())
    citers = [(rel, ln) for rel in H_FILES for ln in hsrc[rel].split("\n")
              if TOKEN.search(ln) and "THE CALIBRATION HAIRCUT. Ruled" not in ln]
    drop = rng.choice(sorted(citers))
    res["P4_dropped"] = f"{drop[0]}: {drop[1].strip()[:80]}"
    res["P4_tokens_left"] = tokens(haircut_moved(hsrc, drop=drop))
    return res


def verdict(r: dict, elsewhere_before: int, elsewhere_after: int) -> dict:
    v = {
        "H1": r["H1_unbacked_after"] == 0,
        "H2": r["H2_values_unchanged"] == 7,
        "H3": r["H3_misnamed_after"] == 0 and r["H3_tokens_left"] == 2 and r["H3_lines_left"] == 2
              and r["H3_alias_lines"] == 2,
        "H4": elsewhere_before == 24 and elsewhere_after == 24,
        "P1": r["P1_original_unbacked"] == 7,
        "P2": r["P2_plant_unbacked"] is True,
        "P3": r["P3_original_title_misnamed"] == 1,
        "P4": r["P4_tokens_left"] == 3,
    }
    plants_red = all(v[k] for k in ("P1", "P2", "P3", "P4"))
    v["VERDICT"] = ("VOID" if not plants_red else
                    "GREEN" if all(v[k] for k in ("H1", "H2", "H3", "H4")) else "RED")
    return v


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--write", default="")
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    own = owners()
    before = lines_elsewhere()
    out = {"pre_registration": "51d20350 (amended 59b19a18)", "runs": []}
    try:
        for s in seeds:
            r = run(s, own)
            after = lines_elsewhere()          # nothing is written, so this must equal `before`
            r["H4_lines_elsewhere_before"], r["H4_lines_elsewhere_after"] = before, after
            r["verdict"] = verdict(r, before, after)
            out["runs"].append(r)
            print(f"seed {s}: {r['verdict']}  P4 dropped {r['P4_dropped']}")
            if r["H1_target_pairs_unbacked_after"]:
                print("  UNBACKED after:", r["H1_target_pairs_unbacked_after"])
    except GateError as e:
        print("GATE ERROR:", e)
        return 2
    verdicts = {r["verdict"]["VERDICT"] for r in out["runs"]}
    out["VERDICT"] = "GREEN" if verdicts == {"GREEN"} else ("VOID" if "VOID" in verdicts else "RED")
    print("VERDICT", out["VERDICT"])
    if a.write:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False) + "\n", a.write)
    return 0 if out["VERDICT"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
