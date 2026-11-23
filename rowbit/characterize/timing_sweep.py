# ComputeDRAM timing sweep: ACT first -T1- PRE -T2- ACT second, and what it does to the rows of a subarray.
import json
import os
import random

from rowbit.board import Board
from rowbit.characterize.subarrays import (MAP_DIRECTORY, SUBARRAY_ROWS, blocks_inside_subarrays, known_starts,
                                           read_first_bursts, write_first_bursts)
from rowbit.program import Command
from rowbit.sequencer import LANES, Sequencer


def add_activate_precharge_activate(program, dram, bank, first, second, t1, t2):
    """ACT first, PRE t1 tCK later, ACT second t2 tCK after that; then legal tRAS and tRP."""
    program.command(Command.ACT, bank, first)
    program.wait(t1 - 1)
    program.command(Command.PRE, bank)
    program.wait(t2 - 1)
    program.command(Command.ACT, bank, second)
    program.wait(dram.activate_to_precharge - 1)
    program.command(Command.PRE, bank)
    program.wait(dram.precharge_to_activate - 1)


def classify(before, after, first, second):
    """before/after: {row: data}; one of "none", "copy", "partial", "first changed", "other rows"."""
    if any(after[row] != before[row] for row in before if row not in (first, second)):
        return "other rows"
    if after[first] != before[first]:
        return "first changed"
    if after[second] == before[second]:
        return "none"
    return "copy" if after[second] == before[first] else "partial"


def sweep(sequencer, bank, rows, first, second, t1s, t2s, rng):
    """{(t1, t2): outcome} over `rows` of one subarray, with fresh random data per cell."""
    rows = list(rows)
    outcomes = {}
    for t1 in t1s:
        for t2 in t2s:
            before = {row: rng.getrandbits(32 * LANES) for row in rows}
            write_first_bursts(sequencer, bank, rows, list(before.values()))
            program = sequencer.program()
            add_activate_precharge_activate(program, sequencer.dram, bank, first, second, t1, t2)
            sequencer.run(program.instructions())
            after = dict(zip(rows, read_first_bursts(sequencer, bank, rows)))
            outcomes[(t1, t2)] = classify(before, after, first, second)
    return outcomes


def main():
    seed = random.randrange(2**32)
    rng = random.Random(seed)
    board = Board()
    board.program()
    board.connect()
    try:
        board.read_console("litex> ")
        sequencer = Sequencer(board.bus)
        dram = sequencer.dram
        bank = rng.randrange(dram.banks)
        first_row = rng.choice(blocks_inside_subarrays(known_starts(board.serial, dram)[bank], dram.rows,
                                                       SUBARRAY_ROWS))
        rows = range(first_row, first_row + SUBARRAY_ROWS)
        first, second = rng.sample(rows, 2)
        t1s = range(1, dram.activate_to_precharge + 1)
        t2s = range(1, dram.precharge_to_activate + 1)
        outcomes = sweep(sequencer, bank, rows, first, second, t1s, t2s, rng)
    finally:
        board.close()
    os.makedirs(MAP_DIRECTORY, exist_ok=True)
    path = os.path.join(MAP_DIRECTORY, f"timing-sweep-{board.serial}.json")
    with open(path, "w") as file:
        json.dump({"seed": seed, "bank": bank, "first": first, "second": second,
                   "outcomes": [[t1, t2, outcome] for (t1, t2), outcome in outcomes.items()]}, file)
    print(f"saved {path} (seed {seed}); bank {bank}, ACT {first} -T1- PRE -T2- ACT {second}")
    print("T1\\T2 " + "".join(f"{t2:>12}" for t2 in t2s))
    for t1 in t1s:
        print(f"{t1:5} " + "".join(f"{outcomes[(t1, t2)]:>12}" for t2 in t2s))


if __name__ == "__main__":
    main()
