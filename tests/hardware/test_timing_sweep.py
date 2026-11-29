import random

import pytest

from rowbit.characterize.subarrays import known_starts
from rowbit.characterize.timing_sweep import pick_subarray, sweep
from rowbit.operations.copy import COPY_PRECHARGE_TO_ACTIVATE

pytestmark = pytest.mark.hardware


def test_sweep_copies_only_at_the_copy_gap(board, sequencer):
    seed = random.randrange(2**32)
    rng = random.Random(seed)
    dram = sequencer.dram
    bank = rng.randrange(dram.banks)
    rows = pick_subarray(known_starts(board.serial, dram)[bank], dram.rows, rng)
    first, second = rng.sample(rows, 2)
    t1 = dram.activate_to_precharge
    t2s = sorted({1, COPY_PRECHARGE_TO_ACTIVATE, COPY_PRECHARGE_TO_ACTIVATE + 1, dram.precharge_to_activate})
    outcomes = sweep(sequencer, bank, rows, first, second, [t1], t2s, rng)
    where = f"seed {seed}, bank {bank}, rows {first} -> {second}, outcomes {outcomes}"
    assert outcomes[(t1, COPY_PRECHARGE_TO_ACTIVATE)] == "copy", where
    assert outcomes[(t1, 1)] == outcomes[(t1, dram.precharge_to_activate)] == "none", where
    assert [t2 for (_, t2), outcome in outcomes.items() if outcome == "copy"] == [COPY_PRECHARGE_TO_ACTIVATE], where
