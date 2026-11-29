import os

import pytest

from rowbit import Board
from rowbit.sequencer import Sequencer


@pytest.fixture(scope="session")
def board():
    """Programs the SoC, connects, and waits until the BIOS has initialised DRAM."""
    if not os.environ.get("ROWBIT_UART"):
        pytest.skip(f"{os.environ['ROWBIT_BOARD']} not connected")
    board = Board()
    try:
        board.program()
        board.connect()
        board.boot_log = board.read_console("litex> ")
        yield board
    finally:
        board.close()  # also when setup fails, so no litex_server is left holding the port


@pytest.fixture(scope="session")
def sequencer(board):
    return Sequencer(board.bus)
