import random

import pytest

from rowbit.characterize.subarrays import SUBARRAY_ROWS, blocks_inside_subarrays, known_starts
from rowbit.characterize.timing_sweep import sweep
from rowbit.operations.copy import COPY_PRECHARGE_TO_ACTIVATE

pytestmark = pytest.mark.hardware


def test_sweep_copies_only_at_the_copy_gap(board, sequencer):
    seed = random.randrange(2**32)
    rng = random.Random(seed)
    dram = sequencer.dram
    bank = rng.randrange(dram.banks)
    first_row = rng.choice(blocks_inside_subarrays(known_starts(board.serial, dram)[bank], dram.rows, SUBARRAY_ROWS))
    rows = range(first_row, first_row + SUBARRAY_ROWS)
    first, second = rng.sample(rows, 2)
    t1 = dram.activate_to_precharge
    t2s = sorted({1, COPY_PRECHARGE_TO_ACTIVATE, COPY_PRECHARGE_TO_ACTIVATE + 1, dram.precharge_to_activate})
    outcomes = sweep(sequencer, bank, rows, first, second, [t1], t2s, rng)
    expected = {(t1, t2): "copy" if t2 == COPY_PRECHARGE_TO_ACTIVATE else "none" for t2 in t2s}
    assert outcomes == expected, f"seed {seed}, bank {bank}, rows {first} -> {second}"
