---
name: where
description: "Where does X live?" — the estate's pointer rows (every dated pointer table that used to sit in CLAUDE.md, now verbatim in POINTERS.md), each served WITH the later dated notes that correct it, READ FROM THE RECORD at the moment you invoke this. Use it before building, before an absence claim, and whenever CLAUDE.md's index does not name what you need. Holds no copy of any pointer.
allowed-tools: Bash(py -3.14 tools/where.py *)
argument-hint: <words or a path>
---

# Where — a lookup, not a copy

Everything below the rule was printed just now by `tools/where.py` from
`POINTERS.md`. This file carries no pointer of its own, by the one-copy rule
(CLAUDE.md S12; R-002), so it cannot drift from the record.

**Read every LATER NOTE printed under a row before trusting the row.** This
estate corrects a pointer by a later dated note, never by editing it.

**A miss is not an absence.** If no row matches, run
`tools/capability_inventory.py --check <term>` and a newest-mtime Glob before
saying anything is missing (CLAUDE.md S3, S4).

If the text below begins with POINTER SOURCE UNREADABLE, STOP and say so.

---

!`py -3.14 tools/where.py $ARGUMENTS`
