import random

import pytest

from rowbit.characterize.subarrays import layout_starts
from rowbit.operations.logic import and_row, maj3_rows, or_row, triplet_rows

pytestmark = pytest.mark.hardware

MIN_ACCURACY = 0.999  # >99.9% of all bits match ideal response (random=50%, copy=75%)


def row_words(sequencer):
    return sequencer.lanes * sequencer.dram.columns // sequencer.dram.burst_length


def bit_accuracy(actual, expected):
    total = 32 * len(expected)
    errors = sum((a ^ e).bit_count() for a, e in zip(actual, expected))
    return (total - errors) / total, errors


def pick_subarray_base(rng, sequencer):
    starts = [0] + layout_starts(sequencer.controller_rows)
    return rng.choice(starts[:-1])


def test_maj3_computes_bitwise_majority_of_three_rows(board, sequencer):
    seed = random.randrange(2**32)
    rng = random.Random(seed)
    bus, words = board.bus, row_words(sequencer)
    for bank in (0, 5):
        base = pick_subarray_base(rng, sequencer) + 8 * rng.randrange(1, 32)
        first = base + 6  # triplet {base+5, base+6, base+7}
        r0, r1, r2 = triplet_rows(first)
        neighbors = [base + i for i in range(8) if base + i not in (r0, r1, r2)]
        data = {row: [rng.getrandbits(32) for _ in range(words)] for row in (r0, r1, r2, *neighbors)}
        for row, values in data.items():
            bus.write(sequencer.controller_address(bank, row), values)
        maj3_rows(sequencer, bank, first)
        expected = [(a & b) | (b & c) | (c & a) for a, b, c in zip(data[r0], data[r1], data[r2])]
        where = f"seed {seed}, bank {bank}, triplet {(r0, r1, r2)}"
        for row in (r0, r1, r2):
            acc, errs = bit_accuracy(bus.read(sequencer.controller_address(bank, row), length=words), expected)
            assert acc >= MIN_ACCURACY, f"{where}, row {row}: accuracy {acc:.5f} ({errs} bit errors)"
        for row in neighbors:
            assert bus.read(sequencer.controller_address(bank, row), length=words) == data[row], f"{where}, neighbor {row}"


@pytest.mark.parametrize("op,control_word,ideal", [
    (and_row, 0x00000000, lambda a, b: a & b),
    (or_row, 0xFFFFFFFF, lambda a, b: a | b),
], ids=["and", "or"])
def test_and_and_or_compute_bitwise_logic_preserving_sources(board, sequencer, op, control_word, ideal):
    seed = random.randrange(2**32)
    rng = random.Random(seed)
    bus, words = board.bus, row_words(sequencer)
    for bank in (0, 5):
        base = pick_subarray_base(rng, sequencer)
        first = base + 6  # triplet {base+5, base+6, base+7}
        r0, r1, r2 = triplet_rows(first)
        # Single-bit flips from the triplet stay inside the same subarray (within 128 rows) without neighbor disturb.
        source_a, source_b, control, destination = r0 ^ 8, r1 ^ 16, r2 ^ 32, r0 ^ 64
        data_a = [rng.getrandbits(32) for _ in range(words)]
        data_b = [rng.getrandbits(32) for _ in range(words)]
        data_c = [control_word] * words
        bus.write(sequencer.controller_address(bank, source_a), data_a)
        bus.write(sequencer.controller_address(bank, source_b), data_b)
        bus.write(sequencer.controller_address(bank, control), data_c)
        bus.write(sequencer.controller_address(bank, destination), [rng.getrandbits(32) for _ in range(words)])
        op(sequencer, bank, source_a, source_b, destination, first, control)
        expected = [ideal(a, b) for a, b in zip(data_a, data_b)]
        where = f"seed {seed}, bank {bank}, base {base}"
        acc, errs = bit_accuracy(bus.read(sequencer.controller_address(bank, destination), length=words), expected)
        assert acc >= MIN_ACCURACY, f"{where}: accuracy {acc:.5f} ({errs} bit errors)"
        assert bus.read(sequencer.controller_address(bank, source_a), length=words) == data_a, f"{where}, source_a"
        assert bus.read(sequencer.controller_address(bank, source_b), length=words) == data_b, f"{where}, source_b"
        assert bus.read(sequencer.controller_address(bank, control), length=words) == data_c, f"{where}, control"
