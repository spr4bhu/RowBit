# In-DRAM bitwise logic (ComputeDRAM): ACT-PRE-ACT opens 3 rows at once so charge sharing computes MAJ3(a, b, c).
from rowbit.operations.copy import add_copy
from rowbit.program import Command

MAJ3_ACTIVATE_TO_PRECHARGE = 1  # tCK (2.5 ns at 100 MHz); measured on the KC705 4 GB DDR3 module
MAJ3_PRECHARGE_TO_ACTIVATE = 1  # tCK (2.5 ns at 100 MHz); (1, 2), (2, 1), (2, 2) fail
TRIPLET_MASK = 0b011  # ACT(first) -> PRE -> ACT(first ^ 0b011) opens {first, first ^ 1, first ^ 0b011}


def triplet_rows(first):
    """Returns the 3 rows (first, first ^ 1, first ^ 0b011) opened together by ACT(first)-PRE-ACT(first ^ 0b011)."""
    return (first, first ^ 1, first ^ TRIPLET_MASK)


def add_maj3(program, dram, bank, first):
    """Appends ACT(first)-PRE-ACT(first ^ 0b011) to compute MAJ3 in-place on `triplet_rows(first)`."""
    second = first ^ TRIPLET_MASK
    program.command(Command.ACT, bank, first)
    program.wait(MAJ3_ACTIVATE_TO_PRECHARGE - 1)
    program.command(Command.PRE, bank)
    program.wait(MAJ3_PRECHARGE_TO_ACTIVATE - 1)
    program.command(Command.ACT, bank, second)
    program.wait(dram.activate_to_precharge - 1)  # sense amps restore MAJ3 onto all 3 open rows
    program.command(Command.PRE, bank)
    program.wait(dram.precharge_to_activate - 1)  # legal tRP before the next command


def maj3_rows(sequencer, bank, first):
    """Computes bitwise MAJ3 in-place across all 3 rows of `triplet_rows(first)` in `bank`."""
    program = sequencer.program()
    add_maj3(program, sequencer.dram, bank, first)
    sequencer.run(program.instructions())


def logic_row(sequencer, bank, source_a, source_b, destination, triplet_first, control_row):
    """Computes MAJ3(source_a, source_b, control_row) into `destination` via `triplet_rows(triplet_first)` in one program.

    All rows must be in the same subarray; `control_row` is all-0s for AND or all-1s for OR.
    `source_a`, `source_b`, and `control_row` are preserved; the 3 triplet rows are used as scratch.
    """
    r0, r1, r2 = triplet_rows(triplet_first)
    program = sequencer.program()
    add_copy(program, sequencer.dram, bank, source_a, r0)
    add_copy(program, sequencer.dram, bank, source_b, r1)
    add_copy(program, sequencer.dram, bank, control_row, r2)
    add_maj3(program, sequencer.dram, bank, triplet_first)
    add_copy(program, sequencer.dram, bank, r0, destination)
    sequencer.run(program.instructions())


def and_row(sequencer, bank, source_a, source_b, destination, triplet_first, zero_row):
    """Computes bitwise `source_a & source_b` into `destination` using `triplet_rows(triplet_first)` and an all-0 `zero_row`."""
    logic_row(sequencer, bank, source_a, source_b, destination, triplet_first, zero_row)


def or_row(sequencer, bank, source_a, source_b, destination, triplet_first, one_row):
    """Computes bitwise `source_a | source_b` into `destination` using `triplet_rows(triplet_first)` and an all-1 `one_row`."""
    logic_row(sequencer, bank, source_a, source_b, destination, triplet_first, one_row)
