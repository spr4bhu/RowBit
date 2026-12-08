import random

import pytest

from rowbit.bursts import read_bursts, write_bursts
from rowbit.program import Command, encode_instruction

pytestmark = pytest.mark.hardware


def random_locations(sequencer, count=16):
    """Seed, locations and data inside the CPU's DRAM window; new each run, since DRAM keeps old runs' data."""
    seed = random.randrange(2**32)
    rng = random.Random(seed)
    dram = sequencer.dram
    locations = [(rng.randrange(dram.banks), rng.randrange(sequencer.controller_rows), dram.burst_length * rng.randrange(dram.columns // dram.burst_length))
                 for _ in range(count)]
    return seed, locations, [rng.getrandbits(32 * sequencer.lanes) for _ in range(count)]


def words_of(entry, lanes):
    return [entry >> (32 * lane) & 0xFFFFFFFF for lane in range(lanes)]


def read_at_spec(sequencer, locations):
    return read_bursts(sequencer, locations, sequencer.dram.activate_to_read)


def burst_train(sequencer, bank, row, command, write_entries=(), count=16):
    """`count` bursts to consecutive columns of one row, tCCD (BL/2 tCK) apart."""
    dram = sequencer.dram
    program = sequencer.program()
    program.command(Command.ACT, bank, row)
    program.wait(dram.activate_to_read - 1)
    for burst in range(count):
        program.command(command, bank, dram.burst_length * burst)
        program.wait(dram.burst_length // 2 - 1)
    to_precharge = dram.write_to_precharge if command == Command.WR else dram.read_to_precharge
    program.wait(max(0, to_precharge - dram.burst_length // 2))  # the cursor is already BL/2 past the last burst
    program.command(Command.PRE, bank)
    return sequencer.run(program.instructions(), write_entries)


def test_sequencer_writes_are_seen_by_controller(board, sequencer):
    seed, locations, data = random_locations(sequencer)
    write_bursts(sequencer, locations, data)
    for location, expected in zip(locations, data):
        words = board.bus.read(sequencer.controller_address(*location), length=sequencer.lanes)
        assert words == words_of(expected, sequencer.lanes), f"seed {seed}, location {location}"


def test_sequencer_reads_what_controller_wrote(board, sequencer):
    seed, locations, data = random_locations(sequencer)
    for location, entry in zip(locations, data):
        board.bus.write(sequencer.controller_address(*location), words_of(entry, sequencer.lanes))
    assert read_at_spec(sequencer, locations) == data, f"seed {seed}"


def outcome(call):
    """'ran' or the name of the exception the call raised."""
    try:
        call()
        return "ran"
    except Exception as error:
        return type(error).__name__


def test_write_entries_must_match_the_writes(sequencer):
    program = sequencer.program()
    program.command(Command.ACT)
    program.wait(sequencer.dram.activate_to_read - 1)
    program.command(Command.WR)
    assert outcome(lambda: sequencer.run(program.instructions(), [])) == "ValueError"


def test_run_refuses_to_start_while_a_program_is_running(sequencer):
    long_program = [encode_instruction([], wait=2**28)]  # seconds at any sys clock this board can run
    assert outcome(lambda: sequencer.run(long_program, timeout=0.5)) == "TimeoutError"
    assert outcome(lambda: sequencer.run(sequencer.program().instructions())) == "RuntimeError"
    sequencer.wait_until_idle(timeout=10)


def test_back_to_back_bursts_keep_their_own_data(board, sequencer):
    seed, locations, data = random_locations(sequencer)
    bank, row, _ = locations[0]
    burst_train(sequencer, bank, row, Command.WR, data)
    columns = [sequencer.dram.burst_length * burst for burst in range(len(data))]
    written = [board.bus.read(sequencer.controller_address(bank, row, column), length=sequencer.lanes)
               for column in columns]
    assert written == [words_of(entry, sequencer.lanes) for entry in data], f"seed {seed}"
    assert burst_train(sequencer, bank, row, Command.RD) == data, f"seed {seed}"
