"""Derive the milestone -> scenario-family dependency map from the vault plan.

    python scripts/extract_milestone_dependencies.py --plan <path>
    python scripts/extract_milestone_dependencies.py --plan <path> --emit

Open item #58. `gate_review.review_clustering` blocks a clustering review when
the families that failed entirely are declared as needed by an **open**
milestone. This derives that declaration from `05-build/milestone-plan.md`
rather than restating it.

**The map is written to `artifacts/`, never into a module.** The plan is vault
reference and this repository is code and evidence; a second copy of the plan's
dependency map living in Python would drift from it silently, which is R-002's
own shape. An artifact is dated, regenerable, and obviously derived.

Deterministic: no clock is read into the output, no ordering by anything but
name.
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

OUT_PATH = REPO_ROOT / "artifacts" / "gate" / "milestone_scenario_dependencies.json"
from adaptive_apex.governance.vault_path import vault_file  # noqa: E402
DEFAULT_PLAN = vault_file("05-build", "milestone-plan.md")   # F100: the one resolver

MILESTONE_HEADING = re.compile(r"^##\s+Milestone\s+(\d+)\s*[—-]\s*(.*)$")
SCENARIO_ID = re.compile(r"\b([A-K][0-9])-([0-9])\b")


def extract(plan_path: Path) -> dict:
    lines = plan_path.read_text(encoding="utf-8").split("\n")
    current = None
    by_milestone: dict = collections.OrderedDict()
    for line in lines:
        head = MILESTONE_HEADING.match(line)
        if head:
            current = f"M{head.group(1)}"
            by_milestone.setdefault(current, {"name": head.group(2).strip(),
                                              "scenarios": set()})
            continue
        if current is None:
            continue
        for family, variant in SCENARIO_ID.findall(line):
            by_milestone[current]["scenarios"].add(f"{family}-{variant}")
    return by_milestone


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plan", type=Path, default=DEFAULT_PLAN,
                    help="path to the vault's milestone-plan.md")
    ap.add_argument("--emit", action="store_true",
                    help="write the JSON artifact")
    args = ap.parse_args()

    if not args.plan.is_file():
        print(f"plan not found: {args.plan}")
        print("The vault is granted to a session with --add-dir; pass --plan "
              "if it lives elsewhere. Nothing was written.")
        return 2

    by_milestone = extract(args.plan)
    declaring = {k: v for k, v in by_milestone.items() if v["scenarios"]}

    print(f"plan            : {args.plan}")
    print(f"milestones      : {len(by_milestone)}")
    print(f"declaring a dep : {len(declaring)}\n")
    for milestone, entry in by_milestone.items():
        sids = sorted(entry["scenarios"])
        fams = sorted({s.split("-")[0] for s in sids})
        if not sids:
            print(f"  {milestone:<4} {entry['name'][:52]:<54} (none declared)")
            continue
        print(f"  {milestone:<4} {entry['name'][:52]:<54} "
              f"families {','.join(fams)}")

    print("\nNOTE: a milestone declaring no scenario cannot be blocked by a "
          "clustering\nreview. That is a fact about the plan's wording, not a "
          "statement that the\nmilestone is independent of the suite.")

    if not args.emit:
        print("\nreport only — pass --emit to write the artifact")
        return 0

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source": args.plan.name,
        "milestones": {
            milestone: {
                "name": entry["name"],
                "scenarios": sorted(entry["scenarios"]),
                "families": sorted({s.split("-")[0]
                                    for s in entry["scenarios"]}),
            }
            for milestone, entry in by_milestone.items()
        },
        "note": ("Derived from the milestone plan's own scenario references. "
                 "A milestone with no scenarios declared none in the plan text; "
                 "it is not a claim of independence from the suite."),
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2, sort_keys=True),
                        encoding="utf-8")
    print(f"\nwrote {OUT_PATH.relative_to(REPO_ROOT).as_posix()}")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
