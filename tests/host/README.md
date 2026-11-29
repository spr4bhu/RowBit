# Host tests

Python host code. No board needed: `python3 -m pytest tests/host`

| File | What it checks |
|---|---|
| `test_program_builder.py` | Commands keep their spacing, reads and writes move to their phase, write data limit. |
| `test_program_encoding.py` | Out-of-range banks and addresses are rejected. |
| `test_init_rows_programs.py` | Row init splits many rows over programs that fit. |
| `test_subarray_map.py` | Saved subarray maps load, an unmapped board gets its regular layout, which repeats the board's subarray sizes. |
| `test_timing_sweep_rows.py` | The swept rows are a subarray between two starts, not a repaired-row piece. |
| `test_timing_sweep_classify.py` | Each sweep outcome (none, copy, partial, first changed, other rows) is told apart. |
| `test_board_connect.py` | Connect refuses a port another server holds. |
| `test_bus_timeout.py` | A read with no answer raises instead of returning zeros. |
