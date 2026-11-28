"""Generate BUILD_ORDERS.md — one ready-to-paste kickoff per cluster.

Generated rather than hand-written so every cluster name is exact: the name
appears twice in each block and a typo in either sends a window to a cluster
that does not exist.

Run order: the two ALONE clusters first (F21 repairs the done-grader every
other window reports through; F19 splits the file 17 clusters contend on),
then tier 1, then tier 2, then tier 3 — Hussain's ruling of 2026-10-06,
"we do tier 1 and 2 first then tier 3s".
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(REPO))

from tools.fold_clusters import (  # noqa: E402
    CLUSTERS, done_keys, folded_in, mechanism_lines, one_read, open_in,
    open_rows, rows_label)

METHOD = """okay let's do it in the following manner: make sure we do proper graded research before implementation. Primary sources first: journal papers, the practitioner's own book or blog, interview transcripts. Read at least one source that argues the other way. Grade every finding — **A** peer-reviewed and replicated · **B** practitioner-measured but self-published by someone selling something (say what) · **C** marketing or anecdote · **E** worth pre-registering as an experiment. Decide on A; let B shape; never lean on C. Reconcile the three sources rather than rank them: the code shows what actually runs, the vault shows what was intended and ruled, the research shows what is known to work each can be missing something the others supply. Where they disagree, work out *why* (stale document, unbuilt intent, an assumption the literature has since overturned) and decide on the reconciled picture not only that we should be break testing the research and see if we can double down and improvise on what's out there. if we do have a solution proposal which we think would be more superior we should put the solution into monte carlo to test it and then also double check if it misses scenarios that the research covered. before adopting it: reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences, a settled ruling it re-opens, an existing module it duplicates. Fix what breaks; drop the fix if it can't be made honest. Only after that we implement.

We will keep everything modular and will use a step by step approach. you need to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position where your context is full mid build. once the context is full report back but till then you keep building. this is a very important mission and I don't want any loose ends"""

#: Clusters with their own written brief, and what to read instead.
EXTRA_READ = {
    "F21-GOVERNANCE-TOOLING":
        "Read `BRIEF_F21_GOVERNANCE_TOOLING.md` at the repo root FIRST, in "
        "full — its station 1 is already done and the brief corrects the "
        "handover on CL-111.",
    "F19-LOOP-MAIN-REFACTOR":
        "Read **section 11** of `HANDOVER_2026-10-06_fault_fold_L10.md` "
        "FIRST — F19's station 1 is already done there, including the "
        "corrected line counts and the stage decomposition.",
}


DONE = done_keys()
#: CL-159: every count below is OPEN rows, read once from the live register.
LIVE = open_rows()


def order() -> list:
    by_key = {c.key: c for c in CLUSTERS}
    first = ["F21-GOVERNANCE-TOOLING", "F19-LOOP-MAIN-REFACTOR"]
    out = [by_key[k] for k in first if k in by_key]
    rest = [c for c in CLUSTERS if c.key not in first]
    rest.sort(key=lambda c: (c.tier, c.key))
    live = [c for c in out + rest if c.key not in DONE]
    shut = [c for c in out + rest if c.key in DONE]
    return live + shut


def folded_note(c) -> str:
    """CL-159: a partly-folded cluster says which rows are NOT the work."""
    done = folded_in(c, LIVE)
    if not done:
        return ""
    return ("\n**Already folded, not this window's work:** "
            f"CL-{', CL-'.join(done)}. **Open:** "
            f"CL-{', CL-'.join(open_in(c, LIVE))}.\n")


def mechanism_md(c) -> str:
    """CL-505: the mechanism with the rows it was written for, then each open
    row in its own words — the block printed only the mechanism, which for a
    cluster whose founding rows are folded can describe none of the work."""
    with one_read():
        ml = mechanism_lines(c, LIVE, width=300)
    if len(ml) == 1:
        return ml[0]
    return (ml[0] + f"\n\n**{ml[1]}**\n\n"
            + "\n".join(f"- {line.strip()}" for line in ml[2:]))


def block(n: int, c) -> str:
    if c.key in DONE:
        return f"""
---

## ~~{c.key}~~ — DONE, every row folded
**tier {c.tier} · {len(c.rows)} fault rows · CLOSED**

Do NOT start a window on this. Its rows (CL-{', CL-'.join(c.rows)}) all carry
a disposition, so the work is finished and the record holds it. Kept here
struck rather than deleted so the numbering of what remains does not shift
under you.
"""
    extra = EXTRA_READ.get(c.key)
    alone = ("\n**THIS CLUSTER RUNS ALONE.** Nothing else may be writing the "
             "tree while it does — it edits machinery every other window "
             "lands its work through.\n" if c.alone else "")
    head = f"Take cluster {c.key}."
    if extra:
        head += " " + extra
    return f"""
---

## {n}. {c.key}
**tier {c.tier} · {rows_label(c, LIVE)} · {'RUNS ALONE' if c.alone else 'can share a wave'}**
{folded_note(c)}
{mechanism_md(c)}
{alone}
<details><summary>paste this whole block into a fresh window</summary>

```text
{head}

Before writing anything, run these in order:
  py -3.14 tools/fold_clusters.py --cluster {c.key}
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/rulings_tickets.py
  git -C ~/Documents/AMOS-vault status --short 05-build/
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, the standing
                                           rules R1-R4 verbatim, and the
                                           cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (start at the newest addendum;
                                           the number moves hourly)

THE SUITE IS NOT GREEN AND IT MAY NOT BE YOUR FAULT. The failures that are
nobody's regression, and whether each one STILL fails, are verified live by
  py -3.14 tools/known_failures.py
— compare against that, never against a list written in a document. Record
tests COLLECTED alongside tests PASSED, before and after your own changes.
Never report a pass count alone — a pass count cannot detect a deleted test.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Never git stash. Never
blanket-replace a shared file. Read `git diff` on every TRACKED file before
you stage it — staging a path is not auditing what is in it.

CLAIM, AND COMMIT ONLY THROUGH THE ROUTE (ruling 3 under ledger addendum
665, 2026-10-09). Research claims nothing. At BUILD start claim what you edit:
  py -3.14 tools/fold_claim.py claim {c.key} --session <you> --from-forecast
                                  (or --file PATH / --fn PATH::NAME instead)
Commit ONLY through
  py -3.14 tools/safe_commit.py --session <you> -F <msgfile> <explicit files>
A moved HEAD refuses, never reverts. For a file a peer also has uncommitted
lines in, build a HEAD-plus-mine copy and pass --blob PATH=FILE --base SHA.
The ledger goes the same way: name MILESTONE_LEDGER.md with --mine N and the
stager's proof runs on the exact bytes committed. Never a plain git commit:
the nightly names every commit without the route's trailer
(HC.governance.commit_route). Release when the fold has landed:
  py -3.14 tools/fold_claim.py release {c.key} --session <you>

ONE CLUSTER ONLY. Stop and report when it is done. Report tests collected and
passed, the addendum number you wrote, and anything you did NOT finish.

{METHOD}
```

</details>
"""


def main() -> int:
    for _s in (__import__("sys").stdout, __import__("sys").stderr):  # CL-853: UTF-8 before anything prints (stdlib-only tool)
        getattr(_s, "reconfigure", lambda **_k: None)(encoding="utf-8", errors="backslashreplace")
    cs = order()
    from tools.fold_clusters import CLUSTERS as _ALL
    assert len(cs) == len(_ALL), (len(cs), len(_ALL))
    doc = [f"""# BUILD ORDERS — every cluster, ready to paste

*Generated 2026-10-06 from `tools/fold_clusters.py`, so every cluster name is
exact and every DONE marking is derived from the live register rather than
remembered.*

**{len([c for c in cs if c.key not in DONE])} clusters to do, {len(DONE)} already
done.** Re-generate this file if it has been a while: the first version of it
was stale within the hour because a session folded a whole cluster while it was
being written.

**How to use this.** Open a fresh Claude Code window, expand the block for the
cluster you are starting, copy the whole thing, paste it as ONE message. That
is all — the window does the rest and reports back. Nothing in a block needs
editing.

**The order.** Work down this document; it is already in the order to run.
Tier 1 and tier 2 come before tier 3 (your ruling of 2026-10-06), and the two
clusters marked **RUNS ALONE** must have the tree to themselves.

**The one that is worth doing early even though it looks like tidying** is
`F19-LOOP-MAIN-REFACTOR`. It splits the single file that **17 of the clusters
must edit**; until it lands they mostly cannot run in parallel, and doing it
early takes the programme from about 18 rounds to about 5. Its station 1 is
already done in section 11 of the handover.

Anything struck at the END of this file is already finished — do not start a
window on it.

After those two, run **3 to 5 windows at a time**, picking clusters from
different areas (trading loop / health estate / governance) so a collision is
obvious. Check what is safe together with:

```
py -3.14 tools/fold_clusters.py --waves
```

**Judging "done".** Believe it when the window reports (a) tests collected and
passed, before and after, (b) the addendum it wrote, and (c) what it did NOT
finish. No numbers means not finished.

**Expect roughly 45-50 windows in total** — most clusters are too big for one
window. Running 10 at a time is about 5 rounds rather than 24.
"""]
    for i, c in enumerate(cs, 1):
        doc.append(block(i, c))
    doc.append("""
---

## If something goes wrong

| symptom | what it is | what to do |
|---|---|---|
| A window says another session changed a file under it | two clusters touching one file; the map has been wrong twice | tell both windows to message each other, then re-run `--conflicts` |
| A window reports done with no test numbers | not finished | ask for collected and passed, before and after |
| A window stops saying its context is full | correct behaviour, by instruction | open a fresh window and give it the same block; it will pick up from the record |
| `--check` reports unclustered faults | a new fault was logged and not clustered | it names the id; give that id to the next window |
""")
    out = REPO / "BUILD_ORDERS.md"
    out.write_text("".join(doc), encoding="utf-8")
    print(f"wrote {out.name}: {len(cs)} blocks")
    for i, c in enumerate(cs, 1):
        print(f"  {i:2d}. {c.key:32s} tier {c.tier} "
              f"{rows_label(c, LIVE)}{'  ALONE' if c.alone else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
