import pytest
from types import SimpleNamespace

from rowbit.characterize import subarrays
from rowbit.characterize.subarrays import blocks_inside_subarrays, known_starts, layout_starts, save_map

DRAM = SimpleNamespace(banks=2, rows=2560)
LAYOUT = [416, 832, 1248, 1664, 2048, 2464]  # four subarrays of 416 rows, then one of 384, repeating


@pytest.fixture(autouse=True)
def five_subarrays_per_2048_rows(monkeypatch):
    monkeypatch.setattr(subarrays, "SUBARRAY_SIZES", [416, 416, 416, 416, 384])


def test_the_layout_repeats_the_board_sizes():
    assert layout_starts(DRAM.rows) == LAYOUT
    assert layout_starts(416) == []
    assert layout_starts(417) == [416]


def test_an_unmapped_board_gets_its_layout(tmp_path):
    assert known_starts("never-mapped", DRAM, tmp_path) == [LAYOUT, LAYOUT]


def test_a_mapped_board_gets_its_saved_starts(tmp_path):
    starts = [LAYOUT, sorted(LAYOUT + [100, 102])]
    save_map("board", starts, seed=1, directory=tmp_path)
    assert known_starts("board", DRAM, tmp_path) == starts
    assert known_starts("other-board", DRAM, tmp_path) == [LAYOUT, LAYOUT]


def test_blocks_never_contain_a_start_after_their_first_row():
    blocks = blocks_inside_subarrays([100, 102, 416], DRAM.rows, 64)
    assert blocks == [first for first in range(0, DRAM.rows, 64) if first not in (64, 384)]
