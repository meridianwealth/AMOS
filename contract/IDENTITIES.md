# Cross-key identities · declared here, CHECKED by generated code
Phase 1 of the GAP CLOSURE order. Each identity is one row: an id, its
clause reference, an APPLICABILITY guard (an identity whose inputs are not
on the emit SKIPS — absence is not violation), a PREDICATE over the L
object, and the SENTENCE a violation files. `scripts/gen_invariants.py`
walks this file and EMITS `scripts/check_invariants.py` — edit here, never
the generated file.

Applicability/predicate are Python expressions over `L` (the emit dict)
and `B` (the backend root path, for on-disk reference resolution).

## Seed set (from the order), with honest applicability
| id | clause | applicability | predicate | sentence |
|---|---|---|---|---|
| I1-cash-equity | law 1 | `False` | `True` | N/A-BY-SHAPE: no cash/equity keys exist in contract 1.9.0 — recorded so the identity is not mistaken for checked; activates when a cash key ships |
| I2-fills-well-formed | CR-017 | `bool(L.get('fills'))` | `all(f.get('qty') and f.get('px') and str(f.get('rcp','')).strip() for f in L['fills'])` | a fill without qty, px, or an rcp disclosure is on the emit (CR-017: every fill cites its receipt state) |
| I3-learned-complete | CR-007 | `bool(L.get('learned'))` | `all(all(str(e.get(k,'')).strip() for k in ('who','what','ev','eff','rcp')) for e in L['learned'])` | a learned entry lacks who/what/ev/eff/rcp — law 10 forbids emitting a move as a lesson |
| I4-universe-screen | CR-004/005 | `bool(L.get('universe'))` | `all(not (isinstance(r.get('screen'),dict) and r['screen'].get('pass') is False and r.get('tradable')) for r in L['universe'])` | a screen-failed instrument is marked tradable — law 8 violated on the emit itself |
| I5-schedules-bounded | CR-006 | `bool(L.get('schedules'))` | `all(isinstance(p.get('left'),(int,float)) and isinstance(p.get('of'),(int,float)) and str(p.get('next','')).strip() for p in L['schedules'])` | a schedule row lacks its bounds (left/of/next) — unbounded standing authority on the emit |
| I6-drift-refs-resolve | CR-008 | `bool((L.get('drift') or {}).get('chain'))` | `all(__import__('os').path.exists(__import__('os').path.join(B, r['repo'].split(' ')[0])) and __import__('os').path.exists(__import__('os').path.join(B, r['test'].split(' ')[0])) for r in L['drift']['chain'] if r.get('st')=='aligned')` | an aligned drift row cites a repo artefact or test that does not exist on disk — the chain is claiming an alignment nothing enforces |

## PROPOSED-IDENTITY additions (found reading the contract; Hussain may strike any)
| id | clause | applicability | predicate | sentence |
|---|---|---|---|---|
| P1-seq-monotonic | CR-023 | `isinstance((L.get('meta') or {}).get('seq'), int)` | `__CHECKER_SEQ__` | the emit's seq did not advance on the previous seen emit — a replayed or stuck emitter |
| P2-envelope-arithmetic | CR-019 | `bool(L.get('envelopes'))` | `all(not (e.get('st')=='not-viable' and isinstance(e.get('floor'),(int,float)) and isinstance(e.get('ceiling'),(int,float)) and e['floor'] <= e['ceiling']) for e in L['envelopes'])` | an envelope claims not-viable while its own floor does not exceed its ceiling — the verdict contradicts its arithmetic |
| P3-wip-covers-workorders | H28 | `isinstance((L.get('wip') or {}).get('open'), int) and isinstance(L.get('workorders'), list)` | `L['wip']['open'] >= len(L['workorders'])` | wip.open is smaller than the work orders shown — the count and the list disagree |
| P4-strategies-on-book | CR-002 | `bool(L.get('strategies')) and bool(L.get('positions'))` | `all(any(str(p.get('by','')).startswith(s['id']) for p in L['positions']) for s in L['strategies'])` | a databank strategy has no leg on the paper book — the databank and the book disagree about who exists |
| P5-money-progress | law 4 | `isinstance((L.get('money') or {}).get('total'),(int,float))` | `L['money']['total'] >= 0` | the money total is negative on a long-only, no-leverage book — impossible by constitution (CA-001) |
