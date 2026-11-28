"""RETIRED 2026-10-07 (F27 / CL-117) — this script now REFUSES.

It logged CL-111 once (applied 2026-10-06; its body is in git history at
commit db23ff2). It was one of the hand-rolled loggers CL-117 counted: each
picked its own id, formatted its own ten cells and proved its own diff, and
none checked the benchmark class, the cluster or the cells the rulings sitting
reads. Fault rows are now logged through ONE door:

    py -3.14 tools/log_fault.py --draft <draft.json>            # dry run
    py -3.14 tools/log_fault.py --draft <draft.json> --write

which issues the id inside a lock and writes the vault row, the FAULT_CLASS
entry and the cluster in one act. Kept as a refusal, not deleted, so a session
copying this file by habit is told where to go (the stage_slice.py precedent).
"""
import sys

sys.exit("CL111_log_fault.py is RETIRED (F27 / CL-117). Log a fault with: "
         "py -3.14 tools/log_fault.py --draft <draft.json> [--write]")
