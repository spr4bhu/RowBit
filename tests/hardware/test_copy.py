import random

import pytest

from rowbit.operations.copy import copy_row

pytestmark = pytest.mark.hardware


def row_words(sequencer):
    return sequencer.lanes * sequencer.dram.columns // sequencer.dram.burst_length


def test_copy_row_overwrites_destination_with_source(board, sequencer):
    seed = random.randrange(2**32)
    rng = random.Random(seed)
    dram, bus, words = sequencer.dram, board.bus, row_words(sequencer)
    for _ in range(8):
        # An even row and the next one: same subarray for any even-row-aligned subarray layout.
        bank, source = rng.randrange(dram.banks), 2 * rng.randrange(sequencer.controller_rows // 2)
        destination = source + 1
        source_data = [rng.getrandbits(32) for _ in range(words)]
        bus.write(sequencer.controller_address(bank, source), source_data)
        bus.write(sequencer.controller_address(bank, destination), [rng.getrandbits(32) for _ in range(words)])
        copy_row(sequencer, bank, source, destination)
        where = f"seed {seed}, bank {bank}, rows {source} -> {destination}"
        assert bus.read(sequencer.controller_address(bank, destination), length=words) == source_data, where
        assert bus.read(sequencer.controller_address(bank, source), length=words) == source_data, where


def test_single_bit_copy_leaves_neighboring_rows_unchanged(board, sequencer):
    """A single-bit-flip copy inside a subarray copies cleanly without disturbing neighboring rows."""
    seed = random.randrange(2**32)
    rng = random.Random(seed)
    dram, bus, words = sequencer.dram, board.bus, row_words(sequencer)
    for bit in (0, 1, 2):
        # 8-row-aligned block stays inside one subarray for any 8-row-aligned subarray layout.
        bank, base = rng.randrange(dram.banks), 8 * rng.randrange(sequencer.controller_rows // 8)
        source = base + rng.randrange(8)
        destination = source ^ (1 << bit)
        neighbors = [row for row in (base + ((source - base + 1) % 8), base + ((source - base + 2) % 8)) if row not in (source, destination)]
        source_data = [rng.getrandbits(32) for _ in range(words)]
        neighbor_data = {row: [rng.getrandbits(32) for _ in range(words)] for row in neighbors}
        bus.write(sequencer.controller_address(bank, source), source_data)
        bus.write(sequencer.controller_address(bank, destination), [rng.getrandbits(32) for _ in range(words)])
        for row, data in neighbor_data.items():
            bus.write(sequencer.controller_address(bank, row), data)
        copy_row(sequencer, bank, source, destination)
        where = f"seed {seed}, bank {bank}, rows {source} -> {destination}"
        assert bus.read(sequencer.controller_address(bank, destination), length=words) == source_data, where
        assert bus.read(sequencer.controller_address(bank, source), length=words) == source_data, where
        for row, data in neighbor_data.items():
            assert bus.read(sequencer.controller_address(bank, row), length=words) == data, f"{where}, neighbor {row}"
