PY=/c/Users/info/AppData/Local/Python/pythoncore-3.14-64/python.exe
for d in 2026-10-13 2026-10-10 2026-10-08 2026-10-06 2026-10-03 2026-09-29 2026-09-13 2026-09-01 2025-10-13 2025-10-13 2025-10-06 2025-09-29 2025-09-01 2024-10-13 2024-10-06; do
  [ -f streams_d_$d.pkl ] || $PY load_streams.py $d d_$d daily
done
