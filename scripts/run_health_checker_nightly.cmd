@echo off
rem AMOS health checker — nightly heartbeat (installed 2026-09-07).
rem Invoked by the Windows scheduled task "AMOS Health Checker Nightly".
rem The runner self-selects its tier: light every night, heavy on Sundays.
rem INTERPRETER PINNED (2026-09-08, Q32 finding): the scheduled-task
rem environment resolved a bare `python` to an interpreter without the
rem estate's packages — absolute path removes the class.
cd /d "C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
"C:\Users\info\AppData\Local\Python\pythoncore-3.14-64\python.exe" scripts\run_health_checker.py >> data\health\runner.log 2>&1
