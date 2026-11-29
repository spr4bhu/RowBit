import random

import pytest

from rowbit.characterize.activation_latency import bit_errors, read_bursts, write_bursts

pytestmark = pytest.mark.hardware


def read_errors(sequencer, activate_to_read, count=256):
    """Bit errors reading fresh random bursts (an early read can corrupt the row, so new data every time)."""
    seed = random.randrange(2**32)
    rng = random.Random(seed)
    locations = sequencer.dram.random_locations(rng, count)
    entries = [rng.getrandbits(32 * sequencer.lanes) for _ in locations]
    write_bursts(sequencer, locations, entries)
    return seed, bit_errors(read_bursts(sequencer, locations, activate_to_read), entries), 32 * sequencer.lanes * count


def test_read_one_tck_after_activate_returns_errors(sequencer):
    seed, errors, bits = read_errors(sequencer, 1)
    assert errors > bits // 10, f"seed {seed}: {errors} of {bits} bits wrong"


def test_read_at_spec_activate_to_read_returns_stored_data(sequencer):
    seed, errors, bits = read_errors(sequencer, sequencer.dram.activate_to_read)
    assert errors == 0, f"seed {seed}: {errors} of {bits} bits wrong"
