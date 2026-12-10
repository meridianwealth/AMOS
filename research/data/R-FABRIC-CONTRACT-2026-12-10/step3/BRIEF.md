# Fabric contract step 3: read-only investigation brief (shared by four agents)

You grade clauses of the Edge Prospecting Fabric's contract against what the code
does and what the live stores record. READ-ONLY: never edit, create or delete any
file anywhere except your ONE results file in this folder. Never run git commands
that change state (no checkout, stash, reset, clean, commit). Never run the
fabric, the loops or any script that writes stores. Python: `py -3.14` (Windows,
Git Bash). Put any helper script you write in this folder only.

## Where things are
- The contract: C:/dev/AdaptiveApex/wt-A6/research/R-FABRIC-CONTRACT-2026-12-10.md.
  Read section 1 (the clauses as derived) AND section 4 (Step 2, Hussain's
  refinements, which override section 1 where they conflict). Grade only clauses
  marked ACTIVE in section 4.2.1. Skip PLAN and RETIRED ones.
- Code (current): C:/dev/AdaptiveApex/wt-A6 . The running loop is
  scripts/loop_fabric.py, its runner scripts/run_prospecting.py, and its library
  is mostly adaptive_apex/prospecting/.
- Live stores: C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/ (fabric:
  data/prospecting/; creation: data/loop_state/, data/trials/; tester:
  data/tester/, data/forward/; health: data/health/). Read them, never write them.
  Large jsonl files: stream them, never load or print them whole.
- The design: C:/dev/AdaptiveApex/wt-A6/amos_edge_prospecting_v4.yaml (+ _v5_overlay.yaml).
- `py -3.14 tools/capability_inventory.py --check <term>` (run from wt-A6) finds modules.

## The grading rule (the estate's R4 rule; follow it exactly)
- **met**: the code implements it AND the store shows it happening. Give both.
- **unmet**: the code lacks it, or the store shows it violated. Give the file
  plus a VERBATIM quote (code line, or the store row/field and value), and the
  count where it is a rate.
- **unmeasured**: the observable is not recorded anywhere you can find. Say where
  you searched (the paths and patterns). Silence is not an explanation, and a
  declared gap explains the ABSENCE of a measurement, never the VALUE of one.
- **A claim of absence needs its search on record**: the capability inventory
  with --check, plus a grep over adaptive_apex/, scripts/ and the data dir.
- Every grade carries FILE and QUOTE, or the measured figure with the exact
  command or script that produced it. No grade from memory or from a docstring
  alone: a docstring says what was intended, and the code and store say what runs.
- Dates: today is 2026-12-10. The fabric's records start 2026-09-01.

## Your results file
Write `<your tier>.md` in this folder with:
1. A table: | Clause | Grade | Evidence (file:line + verbatim quote, or figure + command) |
2. Your special checks (listed in your prompt), each with evidence.
3. "CONFIRMED DEFECTS": each a one-paragraph claim, with FILE and verbatim QUOTE
   in the same breath, and what the system does today because of it. Only things
   you verified on code or store. Put suspicions under "UNCONFIRMED" separately.
4. Your helper scripts' paths and the commands you ran for the figures.
Keep it factual and compact. Your final reply to me: the results file path and a
10-line summary.
