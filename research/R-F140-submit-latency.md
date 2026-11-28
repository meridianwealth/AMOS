# R-F140-submit-latency: why `close_queue.py submit` takes 1 to 3 minutes (session A9, 2026-11-16)

**Asked by:** amos-assistant, relaying A6's observation that submits took 2 to 3 minutes while many sessions resubmitted together. The guess was lock contention.

## Measured on this tree (b9ea1086), 2026-11-16 about 13:45Z

**Submit times.** Three real resubmits, F35, F80 and F27, took 64.9 s, 46.7 s and 42.8 s.

**The pre-flight alone.** `cmd_submit` calls `handoff_check.verify(cluster, run_tests=False, run_gates=False, static_tests=True)`. Run alone under cProfile (F27), it took **89.2 s**:

| Call | Cumulative seconds |
|---|---|
| `handoff_check.select_tests` | 80.8 |
| `test_select.index_for` / `scan` (the AST index) | 44.5 |
| `test_select.direct_edges` | 54.6, overlapping the index |
| `test_scanners.scanners` (folder scanners) | 36.2 |
| `import_graph.gate_modules` | 28.0 |
| `ast.walk` | 44.6 |

**Reading:**
- The submit is CPU-bound. It re-parses the whole tree's Python on every call, so it slows in proportion to machine load. That fits "slow when many resubmit together" without any lock wait.
- The queue append (`CQ.submit`, behind its lock) was not separately timed. It is one line under a file lock, so it cannot account for tens of seconds. That is an inference, not a measurement.

## Gap, named (not yet built)

The submit's pre-flight rebuilds the test-selection index, which depends only on the tree's bytes, from scratch on every call. The close then rebuilds the same index again at the same commit.

**Candidate:** cache the index keyed by the git tree id of the commit. A tree id is a content hash, so equal ids mean byte-identical inputs. That is the same keying `gate_verdicts` uses for its closure digest.

**Owed before building:** the drill's steps (route, differential, plants, break test). This note is the measurement only. It belongs to F140's close-cost work.
