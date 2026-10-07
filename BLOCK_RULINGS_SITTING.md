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
you start. `RL.brief(item)` renders the item's own brief; `RL.current_item`
and `RL.advance` walk the queue.

**BUT DO NOT TAKE THE QUEUE IN ITS OWN ORDER. RE-ORDER IT SO THE RULINGS THAT
BLOCK THE NEXT WAVES COME FIRST.** The sitting orders by what each decision
frees in GOVERNANCE terms; it does not know about the cluster waves, so it
will hand you items that block nothing while a wave sits idle. Compute the
blocking set first and present THOSE, in wave order, before anything else —
then he can deploy the waves and carry on ruling while they build, which is
the whole point:

  py -3.14 -c "
import os,sys; sys.path.insert(0,'.')
from tools.fold_clusters import CLUSTERS, waves, done_keys
from adaptive_apex.alerts import rulings as RL
q=RL.queue('.', os.path.expanduser('~/Documents/AMOS-vault'))
qids={str(getattr(i,'item_id',None) or getattr(i,'id','?')) for i in q}
W=waves(); done=done_keys()
for n,w in enumerate(W[:4],1):
    for c in w:
        if c.key in done: continue
        hits=[f'CL-{r}' for r in c.rows if f'CL-{r}' in qids]
        if hits: print(f'WAVE {n}  {c.key:32s} tier {c.tier}  blocked by: '+', '.join(hits))
near={f'CL-{r}' for n,w in enumerate(W[:4]) for c in w if c.key not in done for r in c.rows}
print(f'queue {len(qids)} | blocking the next waves: {len(qids & near)} | the rest: {len(qids-near)}')
"

Measured 2026-10-07: only **8 of 65** rulings blocked waves 1-3 — CL-34 and
CL-77 (F08), CL-115 (F25), CL-26 (F01), and CL-01/02/03/65 (F02). The other 57
block nothing and can be ruled at leisure. Re-run the command yourself; the
waves move as clusters land.

So the order of business is: the blocking set in wave order, told to him as
"these N unblock waves 1-3", then the rest in the sitting's own order. If he
rules only the blocking set and stops, that is a SUCCESSFUL sitting — say so
rather than pressing on.

BEFORE YOU PRESENT AN ITEM, RESEARCH IT. He wants a recommendation he can
start from, not a bare default. Research the CURRENT item only — never
pre-research the queue, it is 65 items deep and you will run out of context.

For the item in hand:
  * READ THE THREE SOURCES AND RECONCILE THEM, in this order: the CODE (what
    actually runs), the VAULT and the ledger (what was intended and ruled),
    and the RESEARCH (what is known to work). Where they disagree, work out
    WHY — a stale document, an unbuilt intent, an assumption the literature
    has overturned — and say so.
  * GRADE every external finding: A peer-reviewed and replicated · B
    practitioner-measured but self-published by someone selling something
    (say what they sell) · C marketing or anecdote · E worth pre-registering.
    DECIDE ON A, LET B SHAPE, NEVER LEAN ON C. Read at least one source that
    argues the other way. If you could not read a source from source, say
    CITED AND NOT QUOTED and let it shape nothing.
  * BREAK-TEST THE RECOMMENDATION where it is testable: measure it against
    the estate's own stores, or plant the failure it is supposed to prevent
    and check something goes red. A recommendation nobody tried is a
    preference. If it is not testable, say so in one line.
  * CHECK BEFORE RECOMMENDING: reused holdout, hindsight labels, small N per
    cell, uncounted trials, cost differences, a settled ruling it re-opens, an
    existing module it duplicates. Any of those firing goes in the
    presentation.

THEN PRESENT EXACTLY THIS AND NOTHING MORE:

  1. the id and one line saying what it is
  2. WHY it waits on him — whose decision it is and what is blocked by it
  3. the PROPOSED DEFAULT if the record carries one, quoted from the record,
     with its source named
  4. **YOUR RECOMMENDATION, and the one line of evidence it rests on** — the
     measurement you took or the graded source, named. If your recommendation
     differs from the record's default, say which and why in one sentence.
  5. **WHAT WOULD CHANGE YOUR MIND** — the measurement or source that would
     flip it. If nothing would, say the recommendation is a priori and say so.
  6. **THE HONEST LIMIT** — small N, an unread source, an untestable claim,
     whatever it is. One line. Never omit this; a recommendation without its
     limit is the thing this estate keeps catching.
  7. what changes if he says yes, and what changes if he says no
  8. if it is a ONE-WAY DOOR (an architecture amendment, a §51 change, a
     Sharia question, the Seq structure), say so in capitals — those are
     decided in session and never by accepting a default

Keep the presentation under 250 words even with the recommendation. He is
deciding sixty of these, not reading an essay. Do NOT bundle two items into
one question. Do NOT present the next item until he has answered the current
one or said skip.

A RECOMMENDATION IS NOT A DECISION. Mark it as yours, give him the evidence,
and if he overrules it record his words and move on without arguing. If an
item needs more research than a sitting allows, SAY SO and recommend it be
taken as its own session rather than guessed at here.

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
