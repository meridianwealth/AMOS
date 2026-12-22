# R-CL1495: the confirm-hits cache keyed on the salted builtin hash()

Session A2, worktree wt-A2, F35-SITTING-RULING-ROUTE, 2026-12-21. Own regression
from b4b4d6ee (the CL-1342 follow-up), reported by A11.

## Route

Claim: `adaptive_apex/health/governance_interval.py:294` reads
`key = (hash(ledger_text), ledger)`, and
`tests/test_cl134_salted_hash_seeds.py::test_the_real_tree_has_no_unexplained_hash_call_and_no_stale_allowance`
fails on it: "Left contains one more item: Site(path='adaptive_apex/health/governance_interval.py',
line=294, source='hash(ledger_text)', reason=None)".
Answered at step 2 (the failing thing's own docstring): `_confirm_hits`'s
docstring says the cache exists only to derive the hits once per ledger text.
It does not ask for a hash, and nothing outside the process reads the key.

## Differential

1. The census is too strict: an in-process cache key is harmless, so it should be
   allowed with a reason in `salted_hash_scan.ALLOWED`. Against this: the key is
   not harmless. Two different ledger texts with the same 64-bit hash would share
   a cache entry, and the hits served would belong to the other text. The chance
   is small, but it is not zero, and an allowance would put it on the record as
   accepted.
2. The key was the wrong thing to use (the chosen reading). The text itself is
   an exact key, and it costs nothing more: a str caches its own hash, and a
   lookup on the same object hits `is` before it compares.

## Gap

What is missing: an exact cache key. What the system does without it: it keys a
derived result on a salted, collision-capable digest, so the CL-134 census goes RED.

## Classification

None of the stop kinds apply. No money, no venue, no universe, no compliance, no
amendment, no new number in a decision path. It is a cache key in a health reader.

## Pre-mortem

Assume this fix failed a month from now: (a) the cache holds four ledger strings
of about 12 MB each, which is held memory. They are held already, because callers
pass the same object, so the cache adds references and no copies. (b) Callers
build a fresh, equal string on every call, so each hit pays a full compare. The
live caller reads the ledger once and passes that one object (the CL-1342
measurement).

## Reconciliation

Code: b4b4d6ee added the `hash()` call. Vault: the CL-1495 row (cdcf5dcc) names
the census refusal. Research: nothing external is needed. Python's str hash is
salted per process (PEP 456), and that is the reason CL-134 forbids it for
anything that leaves the process. The three agree.

## Measurement

Measured on this tree: the census test failed at 392e9afe (15 collected, 14
passed) and passes with the fix (15/15). `test_governance_interval.py` and
`test_cl1342_l_tasks_rulings.py` stay green (27 passed together with the census
file).

## Sources

| Grade | Source | Quote | Scope |
|---|---|---|---|
| A | PEP 456, "Secure and interchangeable hash algorithm" (Heimes, 2013), and the Python data model docs, `object.__hash__` (the language's own accepted specification, reproduced by every CPython since 3.3). docs.python.org/3/reference/datamodel.html#object.__hash__ | *"the __hash__() values of str and bytes objects are 'salted' with an unpredictable random value"* | `hash(str)` is stable within a process and differs between processes. A key that never leaves the process is not wrong for that reason alone; the collision is. |
| A | The `functools.lru_cache` docs and source, `_make_key` (the standard library's own memoiser). docs.python.org/3/library/functools.html#functools.lru_cache | *"Since a dictionary is used to cache results, the positional and keyword arguments to the function must be hashable"* | The idiomatic memo key is the value itself, so equality decides a hit and a collision cannot serve the wrong entry. This argues against an allowance for `hash()`, the reading rejected here. |

## Simulation

**Simulation leg (planted run):** tests/test_cl134_salted_hash_seeds.py

No figure, threshold or policy moves. The leg is the census test: RED on 392e9afe, green with the fix.

**Agreement:** the route, the census and the docstring agree that the key needed
to be exact, not allowed.
