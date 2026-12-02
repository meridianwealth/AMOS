"""CL-106 / R-CL106-1, STEP 1 measurement: each option broken alone on our stores.

Read-only. For each pair HC.arch.cited_values reads UNBACKED, and for the one
MISNAMED title (R-EST-9), measure on this tree:

  * the scanner's own state now (UNBACKED / misnamed), so the row is re-read,
    not trusted;
  * what the cited owner carries: the health-checker block (H ids) or the
    register text (R ids), and whether the figure is stated there;
  * the LEDGER: every line that names the constant, and every line within
    WINDOW lines of a mention of the owner id that states the figure (a ruling
    the register never wrote down would show here: the row's own caution);
  * the commit that introduced the claim (git log -S on the claim's words);
  * the constant's consumers (reads of the name outside its own definition)
    and whether any test pins the claim's words;
  * for R-EST-9: the citers of each meaning, in code and in the ledger.

Writes one JSON record through `gate_report.write_record` (never over a record
that says something else).

    py -3.14 research/measure_cl106_owners.py [--out artifacts/cl106_owners/step1_run1.json]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import cited_values as cv  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.governance.ruling_register import RULINGS  # noqa: E402

#: A ruling that states a figure states it near its id. 40 lines is chosen a
#: priori: one ledger addendum section; wider windows read neighbouring
#: addenda (stated as a limit in the note).
WINDOW = 40

#: The claim's own words, as they stand in the code, for git log -S.
CLAIM_WORDS = {
    "AMBIGUITY_FLOOR": "H19's threshold, reused",
    "CHART_WINDOW_DAYS": "H33's window",
    "WINDOW_DAYS": "H33's own window",
    "MOVER_RATE": "H37 list rate",
    "MINTRL_CONFIDENCE": "same level used for MinTRL and PSR",
    "DRAWDOWN_CONFIDENCE": "same level used for MinTRL and PSR",
    "SIZE_MAX": "R-CL-16's ruled 95% confidence",
}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True, encoding="utf-8", errors="replace").stdout


def owner_text(owner: str) -> str:
    if owner.startswith("H"):
        import yaml
        master = yaml.safe_load(open(os.path.join(REPO, "amos_health_checker_v10.yaml"),
                                     encoding="utf-8"))
        return cv._master_block(master, owner) or ""
    for r in RULINGS:
        if r.ruling_id == owner:
            return f"[{r.text_provenance}] {r.text}"
    return ""


def ledger_lines() -> list:
    with open(os.path.join(REPO, "MILESTONE_LEDGER.md"), encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


def figure_forms(name: str, value: float) -> list:
    return cv._forms(name, value)


def ledger_near_owner(lines: list, owner: str, name: str, value: float) -> list:
    """Ledger lines stating the figure within WINDOW lines of an owner mention,
    excluding lines that are CL-106's own description of the defect."""
    pat = re.compile(rf"(?<![\w-]){re.escape(owner)}(?![\w-]|\.\d)")
    hits = [i for i, l in enumerate(lines) if pat.search(l)]
    out = set()
    for i in hits:
        for j in range(max(0, i - WINDOW), min(len(lines), i + WINDOW + 1)):
            if cv.stated(lines[j], name, value):
                out.add(j)
    return sorted(out)


def consumers(name: str, path: str) -> list:
    out = git("grep", "-n", "-w", name, "--", "adaptive_apex", "scripts", "tools").splitlines()
    return [l for l in out if not re.match(rf"^{re.escape(path)}:\d+:\s*{name}\s*[:=]", l)
            and not re.match(rf"^{re.escape(path)}:\d+:\s*#", l)]


def tests_pinning(words: str) -> list:
    return git("grep", "-n", "-F", words, "--", "tests").splitlines()


def introduced(words: str, path: str) -> str:
    out = git("log", "--reverse", "--format=%h %ad %s", "--date=short", "-S", words, "--", path)
    return out.splitlines()[0][:200] if out.strip() else ""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="artifacts/cl106_owners/step1_run1.json")
    a = ap.parse_args(argv)
    lines = ledger_lines()
    head = git("rev-parse", "--short=8", "HEAD").strip()
    pairs = [p for p in cv.scan(REPO) if p.state == "UNBACKED"]
    rec = {"head": head, "window_lines": WINDOW, "pairs": [], "misnamed": []}
    for p in pairs:
        otext = owner_text(p.owner)
        words = CLAIM_WORDS.get(p.name, "")
        near = ledger_near_owner(lines, p.owner, p.name, p.value)
        named = [i + 1 for i, l in enumerate(lines) if re.search(rf"\b{p.name}\b", l)]
        rec["pairs"].append({
            "path": p.path, "line": p.line, "name": p.name, "value": p.value,
            "owner": p.owner, "state": p.state,
            "owner_kind": "health-checker block" if p.owner.startswith("H") else otext[1:otext.find("]")],
            "owner_states_figure": cv.stated(otext, p.name, p.value),
            "owner_text": otext[:600],
            "ledger_lines_naming_constant": named[:30],
            "ledger_lines_figure_near_owner": [i + 1 for i in near][:60],
            "ledger_figure_near_owner_count": len(near),
            "introduced_by": introduced(words, p.path) if words else "",
            "consumers": consumers(p.name, p.path)[:20],
            "tests_pinning_claim_words": tests_pinning(words) if words else [],
        })
    for m in cv.scan_misnamed(REPO):
        rid = m.ruling
        code = git("grep", "-n", "-w", rid, "--", "adaptive_apex", "scripts", "tools", "tests").splitlines()
        led = [i + 1 for i, l in enumerate(lines) if re.search(rf"{re.escape(rid)}(?![\w-])", l)]
        haircut = [n for n in led if re.search(r"haircut|HAIRCUT", lines[n - 1])]
        oracle = [n for n in led if re.search(r"statsmodels|oracle|filtered_marginal", lines[n - 1])]
        rec["misnamed"].append({
            "path": m.path, "line": m.line, "ruling": rid, "title": m.title,
            "register_text": owner_text(rid)[:400],
            "code_citers": code,
            "code_citers_haircut": [c for c in code if re.search(r"haircut|HAIRCUT|forecast", c, re.I)],
            "code_citers_oracle": [c for c in code if re.search(r"statsmodels|oracle|filtered_marginal", c)],
            "ledger_lines": len(led), "ledger_lines_haircut": haircut[:40],
            "ledger_lines_oracle": oracle[:40],
            "free_ids": [f"R-EST-{k}" for k in range(16, 19)
                         if not any(re.search(rf"R-EST-{k}(?!\d)", l) for l in lines)
                         and not git("grep", "-l", f"R-EST-{k}", "--", ".").strip()],
        })
    text = json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    out = gate_report.write_record(text, a.out)
    print(f"head {head}: {len(rec['pairs'])} UNBACKED, {len(rec['misnamed'])} misnamed -> {out}")
    for r in rec["pairs"]:
        print(f"  {r['name']}={r['value']} owner {r['owner']} ({r['owner_kind']}) states={r['owner_states_figure']} "
              f"ledger-named={len(r['ledger_lines_naming_constant'])} near-owner={r['ledger_figure_near_owner_count']} "
              f"consumers={len(r['consumers'])} test-pins={len(r['tests_pinning_claim_words'])}")
        print(f"     introduced: {r['introduced_by']}")
    for m in rec["misnamed"]:
        print(f"  {m['ruling']} title {m['title']!r}: code citers {len(m['code_citers'])} "
              f"(haircut {len(m['code_citers_haircut'])}, oracle {len(m['code_citers_oracle'])}); "
              f"ledger {m['ledger_lines']} (haircut {len(m['ledger_lines_haircut'])}, oracle {len(m['ledger_lines_oracle'])}); free {m['free_ids']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
