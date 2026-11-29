import random

from rowbit.characterize.timing_sweep import pick_subarray


def test_a_subarray_is_the_span_between_starts_never_a_repaired_row_piece():
    spans = {tuple(pick_subarray([416, 418, 832], 1000, random.Random(seed))) for seed in range(40)}
    assert spans == {tuple(range(0, 416)), tuple(range(418, 832)), tuple(range(832, 1000))}
