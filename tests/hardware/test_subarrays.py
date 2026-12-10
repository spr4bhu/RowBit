import random

import pytest

from rowbit.characterize.subarrays import layout_starts, subarray_starts
from rowbit.operations.copy import copy_row

pytestmark = pytest.mark.hardware


@pytest.fixture(scope="module")
def measured(sequencer):
    """Subarray starts of a random bank from the middle of one subarray to the middle of the one two further on, across two boundaries."""
    seed = random.randrange(2**32)
    rng = random.Random(seed)
    dram = sequencer.dram
    bank = rng.randrange(dram.banks)
    layout = layout_starts(sequencer.controller_rows)
    index = rng.randrange(1, len(layout) - 2)
    rows = range((layout[index - 1] + layout[index]) // 2, (layout[index + 1] + layout[index + 2]) // 2)
    return seed, rng, bank, rows, subarray_starts(sequencer, bank, rows, rng)


def copies(board, sequencer, rng, bank, source, destination):
    """True if `destination` ends up with `source`'s data, checked over the whole row."""
    words = sequencer.lanes * sequencer.dram.columns // sequencer.dram.burst_length
    data = [rng.getrandbits(32) for _ in range(words)]
    board.bus.write(sequencer.controller_address(bank, source), data)
    board.bus.write(sequencer.controller_address(bank, destination), [word ^ 0xFFFFFFFF for word in data])
    copy_row(sequencer, bank, source, destination)
    return board.bus.read(sequencer.controller_address(bank, destination), length=words) == data


def test_every_subarray_boundary_is_found(sequencer, measured):
    seed, _, bank, rows, starts = measured
    boundaries = [row for row in layout_starts(sequencer.dram.rows) if row in rows[1:]]
    assert set(boundaries) <= set(starts), f"seed {seed}, bank {bank}, starts {starts}"


def test_single_copies_work_inside_a_subarray_and_fail_across(board, sequencer, measured):
    seed, rng, bank, rows, starts = measured
    where = f"seed {seed}, bank {bank}, starts {starts}"
    for start in starts:
        assert not copies(board, sequencer, rng, bank, start - 1, start), f"{where}: {start - 1} -> {start} copied"
    edges = [rows[0]] + starts + [rows[-1] + 1]
    segments = [range(low, high) for low, high in zip(edges, edges[1:]) if high - low > 1]
    assert segments, f"{where}: no two neighbouring rows copy"
    for _ in range(8):
        source, destination = rng.sample(rng.choice(segments), 2)
        assert copies(board, sequencer, rng, bank, source, destination), f"{where}: {source} -> {destination}"
