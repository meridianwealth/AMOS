---
name: build-method
description: Hussain's build method and the fix drill's order, READ FROM THE RECORD at the moment you invoke this (ledger addendum 411 verbatim, FIX_DRILL.md's step table and dated rules). Invoke at the start of every build, register row or handed cluster, and again after a compaction or restart mid-build. Holds no copy of either.
allowed-tools: Bash(py -3.14 tools/build_method.py)
---

# Build method — a pointer, not a copy

Everything between the two rules below was printed just now by
`tools/build_method.py` from the record itself. This file carries none of it,
by FIX_DRILL.md's own one-copy rule, and `tests/test_build_method_skill.py`
fails if it ever does.

**If this skill failed to load, or the text below begins with BUILD METHOD
UNREADABLE, STOP.** Do not work from memory or from an earlier brief. Tell
Hussain what the line says.

---

!`py -3.14 tools/build_method.py`

---

## Where each close-out act lives

The text above is authoritative. This list only tells you where to look and in
what order, with the arguments left to the record:

1. Addendum: take the ledger's newest number just before you write yours, then
   run `tools/verify_citations.py` on it (drill step 19).
2. Commit: through `tools/safe_commit.py` only, and only from your own bound
   worktree (drill step 20, and the 2026-10-28 dated note).
3. LEFTOVERS block, then the hand-off report to amos-assistant: the 2026-10-13
   and 2026-10-15 dated additions.
4. Pre-check your cluster with `tools/handoff_check.py` and `--no-tests`, then
   `tools/close_queue.py submit` last: the 2026-11-06 and 2026-11-10 dated
   additions.
