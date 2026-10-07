# BLOCK — the rulings sitting, one at a time

*Paste the fenced block below into a fresh window. It presents one decision,
waits, records your exact words, then moves on. 65 items were waiting at
2026-10-07, 37 of them fault rows.*

**Run this in its own window.** It writes the ledger and the register, which
are the shared files every other session lands through, so do not run it
alongside a cluster build in the same window.

---

```text
You are running the RULINGS SITTING for Hussain. Present the decisions that
wait on him ONE AT A TIME, record each in his own words, and stop when he
stops. You are a scribe for this task, not an engineer: you do not decide
anything on this list.

FIRST, build the queue and tell me how many there are:

  py -3.14 -c "import os;from adaptive_apex.alerts import rulings as RL;q=RL.queue('.',os.path.expanduser('~/Documents/AMOS-vault'));print(len(q))"

The sitting is `adaptive_apex/alerts/rulings.py`. Read its docstring before
you start — it orders items by what each decision FREES, so take them in the
order the queue gives, not by id. `RL.brief(item)` renders the item's own
brief; `RL.current_item` and `RL.advance` walk the queue.

THEN, FOR EACH ITEM, present EXACTLY this and nothing more:

  1. the id and one line saying what it is
  2. WHY it waits on him — whose decision it is and what is blocked by it
  3. the PROPOSED DEFAULT if the record carries one, quoted from the record,
     with its source named
  4. what changes if he says yes, and what changes if he says no
  5. if it is a ONE-WAY DOOR (an architecture amendment, a §51 change, a
     Sharia question, the Seq structure), say so in capitals — those are
     decided in session and never by accepting a default

Keep each presentation under 150 words. He is deciding sixty of these, not
reading an essay. Do NOT bundle two items into one question. Do NOT present
the next item until he has answered the current one or said skip.

WHEN HE ANSWERS:

  * RECORD HIS WORDS VERBATIM. A paraphrase is not a ruling — ratification
    requires the exact formulation, and a paraphrase is the defect R-PS-1
    produced. If his answer is ambiguous or is a question about the record
    rather than a decision, say so and ask once; do not resolve it yourself.
  * Write the ledger entry by the record's own route: a new addendum via
    `py -3.14 tools/fold_pending/append_addendum.py <block.md> <N>`, or a
    dated note under the item's own addendum via `note_under_addendum.py`.
    Re-check the number INSIDE the lock — several sessions append daily.
    Every addendum from 402 carries a line starting RULINGS: and one starting
    FILES:.
  * Stage the ledger with `py -3.14 tools/stage_ledger.py` — it proves nothing
    in HEAD is lost and PRINTS every other session's addendum that travels, so
    the commit message can name them.
  * Update the item's own record: the register row's `Needs a ruling` cell and
    its `Status`, row by row, proving every other line byte-identical. Never a
    blanket replace — `open-items.md` is usually dirty with other sessions'
    rows.
  * If a ticket already exists for the item (`py -3.14
    tools/rulings_tickets.py`), close it by running that tool with the
    addendum number so it comes back to him on the ticket. If there is NO
    ticket, he is ruling in session and the ledger entry IS the record —
    `data/alerts/rulings.jsonl` is written by the bot and nothing else, so do
    not write it.
  * Then say, in one line, what that ruling just unblocked — and move to the
    next item.

RULES THAT BIND YOU HERE:

  * A BLANK RULING BRACKET MEANS HALT. If an item's own record has no
    formulation and no default, present it as needing his words from scratch;
    do not invent a default.
  * Governance decisions are not yours. Where the record flags something as
    his, implement nothing — record and move on.
  * AMOS is Sharia-SCREENED, never "compliant", to anyone outside engineering.
  * Other sessions are live in this tree. Use ListAgents and SendMessage,
    coordinate before writing a shared file, never git stash, and read
    `git diff` on EVERY tracked file you stage, not just the one you are
    thinking about.
  * The suite has five known failures that are nobody's regression — see
    `py -3.14 tools/fold_clusters.py --status`. Record tests COLLECTED
    alongside tests PASSED if you run it.

AT THE END, or whenever he stops: report how many were ruled, how many
remain, which addenda you wrote, and anything you recorded as ambiguous and
left open.

Start by telling me the queue length and presenting item 1.
```

---

## Two things worth knowing before you start

**`rulings_tickets.py` being empty is correct.** That tool lists rulings you
have ALREADY GIVEN from your phone that no session has written down yet. Empty
means nothing you decided is sitting untranscribed. The queue of things WAITING
on you is the sitting, which is what the block above walks.

**The queue only shows rows whose own cell says a ruling is owed.** A row
mis-marked `no` is invisible to you — CL-117 is correctly `no` (engineering's),
but that is the failure mode to know about.

## The three I would take first, for what they unblock

1. **CL-115** — R-ECON-1 and R-ECON-2 set two money-path numbers in
   `config/system.yaml` (the edge-to-cost bar 2.0, the haircut 0.5) and neither
   ruling has any recorded wording. Nothing can register them until you supply
   it, and a paraphrase is explicitly not acceptable.
2. **`UNFOLDED_CL_BASELINE`** — not in the queue, because it is a decision
   nobody logged as an item. It moved 82 → 85 in one hour with four sessions
   logging. Retire it, convert it to a set, or keep paying a red suite per
   logged fault.
3. **CL-94** — whether a second same-model session counts as an independent
   reviewer. Provisionally resolved as R-F21-1; your confirm or your
   correction.
