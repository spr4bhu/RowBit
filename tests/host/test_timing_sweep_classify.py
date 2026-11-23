from rowbit.characterize.timing_sweep import classify

FIRST, SECOND, OTHER = 10, 11, 12
BEFORE = {FIRST: 0xAAAA, SECOND: 0x5555, OTHER: 0x1234}


def test_untouched_rows_are_none():
    assert classify(BEFORE, dict(BEFORE), FIRST, SECOND) == "none"


def test_second_row_holding_the_first_rows_data_is_a_copy():
    assert classify(BEFORE, {**BEFORE, SECOND: 0xAAAA}, FIRST, SECOND) == "copy"


def test_second_row_changed_to_anything_else_is_partial():
    assert classify(BEFORE, {**BEFORE, SECOND: 0xAAA5}, FIRST, SECOND) == "partial"


def test_first_row_changing_is_first_changed():
    assert classify(BEFORE, {**BEFORE, FIRST: 0xAAAB, SECOND: 0xAAAA}, FIRST, SECOND) == "first changed"


def test_any_third_row_changing_is_other_rows():
    assert classify(BEFORE, {**BEFORE, SECOND: 0xAAAA, OTHER: 0x1235}, FIRST, SECOND) == "other rows"
