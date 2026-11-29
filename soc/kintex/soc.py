#!/usr/bin/env python3
# KC705 SoC: LiteDRAM DDR3, VexRiscv BIOS (calibrates DRAM at boot), UARTBone for the host, DRAM sequencer.
# Writes the netlist sources and constraints; scripts/build-soc.sh runs synthesis, place and route (python3 -m soc.kintex.soc).
import argparse
import os

from migen import ClockDomain, Signal
from litex.build.generic_platform import IOStandard, Subsignal
from litex.gen import LiteXModule
from litex.soc.cores.clock import S7IDELAYCTRL, S7MMCM
from litex.soc.integration.builder import Builder
from litex.soc.integration.soc_core import SoCCore
from litedram.modules import MT8JTF12864
from litedram.phy import s7ddrphy
from litex_boards.platforms import xilinx_kc705

from soc.sequencer import add_sequencer

SYS_CLK_FREQ = 200e6  # DDR3-1600, 1.25 ns command step; needs a CPU that closes timing there
UART_BAUDRATE = 921_600  # the board's CP2103 echoes 256/256 bytes at this rate, only half at 1 Mbaud


class _CRG(LiteXModule):
    def __init__(self, platform, sys_clk_freq):
        self.rst = Signal()
        self.cd_sys = ClockDomain()
        self.cd_sys4x = ClockDomain()
        self.cd_idelay = ClockDomain()
        clk200 = platform.request("clk200")
        self.pll = pll = S7MMCM(speedgrade=-2)
        self.comb += pll.reset.eq(platform.request("cpu_reset") | self.rst)
        pll.register_clkin(clk200, 200e6)
        pll.create_clkout(self.cd_sys, sys_clk_freq)
        pll.create_clkout(self.cd_sys4x, 4 * sys_clk_freq)
        pll.create_clkout(self.cd_idelay, 200e6)
        platform.add_false_path_constraints(self.cd_sys.clk, pll.clkin)
        self.idelayctrl = S7IDELAYCTRL(self.cd_idelay)


class Platform(xilinx_kc705.Platform):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "xilinx_kc705"  # LiteX names the build files after the platform's module
        # nextpnr can't write a 1.5 V CMOS output on a high-performance pin; SSTL15, as on other DDR3 boards, can.
        for resource in self.constraint_manager.available:
            if resource[0] == "ddram":
                for subsignal in resource[2:]:
                    if isinstance(subsignal, Subsignal) and subsignal.name == "reset_n":
                        subsignal.constraints[:] = [IOStandard("SSTL15") if isinstance(c, IOStandard) else c
                                                    for c in subsignal.constraints]

    def do_finalize(self, fragment):
        super().do_finalize(fragment)
        # nextpnr has no DCI (it drops it from the pins), so it can't parse the cascade setting either.
        commands = self.constraint_manager.platform_commands
        commands[:] = [command for command in commands if "DCI_CASCADE" not in command[0]]


class KintexSoC(SoCCore):
    def __init__(self, sys_clk_freq=SYS_CLK_FREQ, **kwargs):
        platform = Platform(toolchain="openxc7")
        platform.device = os.environ["ROWBIT_PART"]
        self.crg = _CRG(platform, sys_clk_freq)
        SoCCore.__init__(self, platform, sys_clk_freq, ident="RowBit on KC705", **kwargs)
        self.ddrphy = s7ddrphy.K7DDRPHY(platform.request("ddram"), memtype="DDR3", nphases=4, sys_clk_freq=sys_clk_freq)
        self.dram_module = MT8JTF12864(sys_clk_freq, "1:4")  # kept so its timings can be exported
        self.add_sdram("sdram", phy=self.ddrphy, module=self.dram_module,
                       l2_cache_size=0)  # no write-back cache in front of DRAM, so the bus sees what the sequencer wrote


def build_soc():
    soc = KintexSoC(
        cpu_type=None if os.environ.get("EXPLORE_NO_CPU") else "serv",  # bit-serial and tiny; only runs the BIOS DRAM calibration
        uart_name="crossover+uartbone",
        uart_baudrate=UART_BAUDRATE,
        integrated_rom_size=0x20000,  # LiteX's default size, holds the BIOS
    )
    soc.add_constant("UART_BAUDRATE", UART_BAUDRATE)  # the host reads it from csr.csv
    if not os.environ.get("EXPLORE_NO_SEQUENCER"):
        add_sequencer(soc)
    return soc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=os.environ["ROWBIT_BUILD_DIR"])
    args = parser.parse_args()
    Builder(build_soc(), output_dir=args.output_dir, csr_csv=os.path.join(args.output_dir, "csr.csv")).build(run=False)


if __name__ == "__main__":
    main()
