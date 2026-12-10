import random

from rowbit import Board
from rowbit.operations.copy import copy_row
from rowbit.operations.logic import and_row, maj3_rows, or_row, triplet_rows
from rowbit.sequencer import Sequencer


def fmt(words):
    return [f"{w:08x}" for w in words[:4]]


def bit_accuracy(actual, expected):
    total = 32 * len(expected)
    errors = sum((a ^ e).bit_count() for a, e in zip(actual, expected))
    return f"{total - errors}/{total} bits"


def main():
    rng = random.Random(random.randrange(2**32))
    board = Board()
    board.program()
    board.connect()
    try:
        board.read_console("litex> ")
        seq = Sequencer(board.bus)
        bus, words = board.bus, seq.lanes * seq.dram.columns // seq.dram.burst_length
        bank = 5

        # 1. RowClone copy
        src, dst = 512, 513
        src_data = [rng.getrandbits(32) for _ in range(words)]
        dst_data = [rng.getrandbits(32) for _ in range(words)]
        bus.write(seq.controller_address(bank, src), src_data)
        bus.write(seq.controller_address(bank, dst), dst_data)
        copy_row(seq, bank, src, dst)
        after_src = bus.read(seq.controller_address(bank, src), length=words)
        after_dst = bus.read(seq.controller_address(bank, dst), length=words)
        print(f"=== IN-DRAM ROW COPY (bank {bank}, row {src} -> row {dst}) ===")
        print(f"BEFORE src: {fmt(src_data)}")
        print(f"BEFORE dst: {fmt(dst_data)}")
        print(f"AFTER  src: {fmt(after_src)}")
        print(f"AFTER  dst: {fmt(after_dst)}")
        print(f"MATCH     : {after_dst == src_data} ({bit_accuracy(after_dst, src_data)})\n")

        # 2. 3-row majority (MAJ3)
        first = 518
        r0, r1, r2 = triplet_rows(first)
        d0, d1, d2 = ([rng.getrandbits(32) for _ in range(words)] for _ in range(3))
        for r, d in ((r0, d0), (r1, d1), (r2, d2)):
            bus.write(seq.controller_address(bank, r), d)
        maj3_rows(seq, bank, first)
        exp_maj = [(a & b) | (b & c) | (c & a) for a, b, c in zip(d0, d1, d2)]
        print(f"=== IN-DRAM 3-ROW MAJORITY (bank {bank}, rows {r0}, {r1}, {r2}) ===")
        for r, d in ((r0, d0), (r1, d1), (r2, d2)):
            print(f"BEFORE R{r}: {fmt(d)}")
        print(f"EXPECTED  : {fmt(exp_maj)}  (bitwise MAJ3)")
        for r in (r0, r1, r2):
            got = bus.read(seq.controller_address(bank, r), length=words)
            print(f"AFTER  R{r}: {fmt(got)}  ({bit_accuracy(got, exp_maj)})")
        print()

        # 3. Bitwise AND & OR
        sa, sb, zero_r, one_r, dst_and, dst_or = r0 ^ 8, r1 ^ 16, r2 ^ 32, r2 ^ 64, r0 ^ 128, r0 ^ 256
        a = [rng.getrandbits(32) for _ in range(words)]
        b = [rng.getrandbits(32) for _ in range(words)]
        bus.write(seq.controller_address(bank, sa), a)
        bus.write(seq.controller_address(bank, sb), b)
        bus.write(seq.controller_address(bank, zero_r), [0x00000000] * words)
        bus.write(seq.controller_address(bank, one_r), [0xFFFFFFFF] * words)
        bus.write(seq.controller_address(bank, dst_and), [0] * words)
        bus.write(seq.controller_address(bank, dst_or), [0] * words)
        and_row(seq, bank, sa, sb, dst_and, first, zero_r)
        or_row(seq, bank, sa, sb, dst_or, first, one_r)
        got_and = bus.read(seq.controller_address(bank, dst_and), length=words)
        got_or = bus.read(seq.controller_address(bank, dst_or), length=words)
        exp_and = [x & y for x, y in zip(a, b)]
        exp_or = [x | y for x, y in zip(a, b)]
        print(f"=== IN-DRAM BITWISE AND / OR (bank {bank}, rows {sa} & {sb}) ===")
        print(f"INPUT  A  : {fmt(a)}")
        print(f"INPUT  B  : {fmt(b)}")
        print(f"EXP  A & B: {fmt(exp_and)}")
        print(f"DRAM A & B: {fmt(got_and)}  ({bit_accuracy(got_and, exp_and)})")
        print(f"EXP  A | B: {fmt(exp_or)}")
        print(f"DRAM A | B: {fmt(got_or)}  ({bit_accuracy(got_or, exp_or)})")
    finally:
        board.close()


if __name__ == "__main__":
    main()
