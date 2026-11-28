r"""F243 / CL-910: why `tools/ask_readiness.py` reads the note NOT READY, shown on the note's own history.

    py -3.14 research/check_cl910_readiness_counterfactual.py

Reads only; writes nothing. It runs the SHIPPED `adaptive_apex.governance.ask_readiness`
three times over the same commits of research/R-CL910-section18-registration.md:

  AS COMMITTED   the note's real history;
  LEVELS         the same commits and the same words, with the four step headings moved
                 from level 1 to level 2 and a "Step 1" heading over the step-1 sections;
  NESTED         LEVELS, with each numbered section one level under its step heading, so
                 the checker's `section` reads a step's body (the results heading stays
                 at level 2, where the checker reads results).

Nothing here edits the note. The transform is applied to each commit's text in memory.
The point is the ORDER: if NESTED reads READY on the real commits, the four steps were
run in order and what the checker cannot read is the heading form.
"""
from __future__ import annotations

import dataclasses
import re
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from adaptive_apex.governance import ask_readiness as ar   # noqa: E402

NOTE = "research/R-CL910-section18-registration.md"


def levels(text: str) -> str:
    for old, new in (("\n# Step 2: ", "\n## Step 2: "), ("\n# Step 3: ", "\n## Step 3: "),
                     ("\n# STEP 4 — PRE-REGISTRATION", "\n## STEP 4 — PRE-REGISTRATION"),
                     ("\n# Step 1 again", "\n## Step 1 again")):
        text = text.replace(old, new)
    return text.replace("\n## 0. Dispositions",
                        "\n## Step 1: every option broken alone on the stores\n\n## 0. Dispositions", 1)


def nested(text: str) -> str:
    return re.sub(r"\n## (?!17\. )(\d+\. )", r"\n### \1", levels(text))


def main() -> int:
    hist = ar.history(_ROOT, NOTE)
    intro = ar.introductions(hist)
    print("commits that touched the note, oldest first, and the headings the checker classed at each:")
    for i, c in enumerate(hist):
        n1 = sum(1 for ln in c.text.splitlines() if ln.startswith("# "))
        got = [(cls, h[:44]) for j, cls, h in intro if j == i]
        print(f"  {c.sha[:8]}  level-1 headings in the text: {n1}  classed: {got}")
    for name, fn in (("AS COMMITTED", lambda t: t), ("LEVELS", levels), ("NESTED", nested)):
        commits = [dataclasses.replace(c, text=fn(c.text)) for c in hist]
        v = ar.judge(NOTE, commits, ar.gate_reader(_ROOT), ar.ancestry(_ROOT))
        print(f"{name}: {'READY' if v.ready else 'NOT READY'}  {v.facts}")
        for f in v.findings:
            print(f"    - {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
