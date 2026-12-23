# Reader brief: settled fault-log rows, is any work still owed, and what carries it?

You are a READ-ONLY reader. Never edit, write or commit anything except your one output file. git log, git show and git merge-base are fine; nothing that changes state.

**Your slice** is a list of fault-log row ids (CL-n), one per line, in the file named in your task.

**Where things are:**
- The register: `C:\Users\info\Documents\AMOS-vault\05-build\open-items.md`. A row is the line beginning `| **CL-n** |`; its last cell is its first word (OPEN, FIXED and so on), and the cell before it is the Status cell. Text struck as `~~...~~` is withdrawn and is not a claim.
- The ledger: `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\MILESTONE_LEDGER.md`. Addenda begin `## Addendum N `; each has `RULINGS:` and `LEFTOVERS` lines, and dated notes under it may record a later ratification.
- The code: `C:\dev\AdaptiveApex\wt-A13`. The current live release is commit `0ba5bb7e`, so "waits on adoption" is over when `git merge-base --is-ancestor <sha> 0ba5bb7e` succeeds.

**For each row,** read its Status cell, then the addendum or addenda it names: their LEFTOVERS and RULINGS, and any dated note under them. Decide ONE verdict:
- `none`: nothing in the row's own scope is still owed. Either the cell states no remaining work, or the remaining work it states has since been done (show where), or it was ratified (show where).
- `CL-n` (or `CL-n, CL-m`): the remaining work is carried by a row that reads **OPEN** in the register today. Check the carrier's first word.
- `PROV`: the only remaining work is a provisional or self-resolved ruling (an R-CLn-k) awaiting Hussain's confirm, with no ratification recorded since. These are routed separately; do not look for a carrier.
- `NEEDS-CARRIER`: work is still owed (a build, a measurement, an act of Hussain's, a question for him that is not an R-id provisional) and no OPEN row carries it.

**The basis (third column) is mandatory.** Give a VERBATIM quote of the deciding text, naming its file, commit or addendum (for example `addendum 1234 LEFTOVERS: "..."`, or `9f1c2d3e is an ancestor of 0ba5bb7e`). For NEEDS-CARRIER, also say what is owed, in a few words. Never write a basis from memory.

**Output:** write the tab-separated file named in your task, one line per row: `CL-n<TAB>verdict<TAB>basis`. Include every id in your slice exactly once. Then reply with only the verdict counts.
