import random

import pytest

from rowbit.bursts import read_bursts, write_bursts

pytestmark = pytest.mark.hardware


def test_bios_calibrated_dram(board):
    assert "Memtest OK" in board.boot_log
    assert "Memory initialization failed" not in board.boot_log


def test_random_words_read_back(board):
    main_ram = board.bus.mems.main_ram
    seed = random.randrange(2**32)  # new each run, since DRAM keeps old runs' data
    rng = random.Random(seed)
    words = {main_ram.base + 4 * rng.randrange(main_ram.size // 4): rng.getrandbits(32) for _ in range(2000)}
    for address, value in words.items():
        board.bus.write(address, value)
    wrong = [hex(a) for a, v in words.items() if board.bus.read(a) != v]
    assert wrong == [], f"seed {seed}"


def test_every_row_bit_selects_a_different_row(sequencer):
    """Row r and r ^ bit hold different data for every row address bit (catches a row count the chips do not have)."""
    seed = random.randrange(2**32)
    rng = random.Random(seed)
    dram = sequencer.dram
    for bit in (1 << index for index in range(dram.rows.bit_length() - 1)):
        bank, row = rng.randrange(dram.banks), rng.randrange(dram.rows)
        locations = [(bank, row, 0), (bank, row ^ bit, 0)]
        entries = [rng.getrandbits(32 * sequencer.lanes) for _ in locations]
        write_bursts(sequencer, locations, entries)
        where = f"seed {seed}, bank {bank}, rows {row} and {row ^ bit}"
        assert read_bursts(sequencer, locations, dram.activate_to_read) == entries, where
