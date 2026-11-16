"""pytest plugins the close loads into a child pytest by MODULE NAME (F140, session A9, 2026-11-16).

This folder, not the package, goes onto the child's PYTHONPATH (`governance/test_deadline.with_plugin_path`),
so a close run in a tree that cannot import `adaptive_apex` (a test's temporary repository) still loads them.
Each module here is self-contained: standard library and pytest only, and a name no test tree uses."""
