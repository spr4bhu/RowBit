#!/usr/bin/env python3
# KC705 SoC: LiteDRAM DDR3, VexRiscv BIOS (calibrates DRAM at boot), UARTBone for the host, DRAM sequencer.
# Writes the netlist sources and constraints; scripts/build-soc.sh runs synthesis, place and route (python3 -m soc.kintex.soc).
import argparse
import os

from migen import ClockDomain, Signal
from litex.build.generic_platform import IOStandard, Pins, Subsignal
from litex.gen import LiteXModule
from litex.soc.cores.bitbang import I2CMaster
from litex.soc.cores.clock import S7IDELAYCTRL, S7MMCM
from litex.soc.integration.builder import Builder
from litex.soc.integration.soc_core import SoCCore
from litedram.modules import DDR3Module, MT8JTF12864, _SpeedgradeTimings, _TechnologyTimings
from litedram.phy import s7ddrphy
from litex_boards.platforms import xilinx_kc705

from soc.sequencer import add_sequencer

SYS_CLK_FREQ = 100e6  # DDR3-800, 2.5 ns command step; LiteX's 125 MHz default misses timing by a few % at times
UART_BAUDRATE = 921_600  # the board's CP2103 echoes 256/256 bytes at this rate, only half at 1 Mbaud
DRAM_CPU_WINDOW = 0x40000000  # 1 GiB max so main_ram (0x40000000) never overlaps I/O (0x80000000)


class DDR3_4GB(DDR3Module):
    # 4 GB DDR3-1333/1600 SO-DIMM, dual rank: 15 row bits per rank (row bit 15 aliased when set to 16); tRFC 260 ns covers 2 Gb and 4 Gb chips.
    nbanks = 8
    nrows  = 32768
    ncols  = 1024
    technology_timings = _TechnologyTimings(tREFI=64e6/8192, tWTR=(4, 7.5), tCCD=(4, None), tRRD=(4, 7.5), tZQCS=(64, 80))
    speedgrade_timings = {
        "1333": _SpeedgradeTimings(tRP=15, tRCD=15, tWR=15, tRFC=(None, 260), tFAW=(None, 40), tRAS=36),
    }
    speedgrade_timings["default"] = speedgrade_timings["1333"]


MODULES = {
    "": MT8JTF12864,
    "MT8JTF12864": MT8JTF12864,
    "4gb": DDR3_4GB,
}

# Rank 1 pins on KC705 (UG810): held inactive when using a dual-rank SO-DIMM on rank 0.
RANK1_IO = [
    ("ddram_rank1", 0,
        Subsignal("cs_n", Pins("AE8")),
        Subsignal("cke",  Pins("AE10")),
        Subsignal("odt",  Pins("AC10")),
        IOStandard("SSTL15"),
    ),
]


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
        platform.add_extension(RANK1_IO)
        rank1 = platform.request("ddram_rank1")
        self.comb += [rank1.cs_n.eq(1), rank1.cke.eq(0), rank1.odt.eq(0)]
        self.i2c = I2CMaster(platform.request("i2c"))
        self.comb += platform.request("i2c_mux_reset").eq(1)
        module_name = os.environ.get("ROWBIT_MODULE", "")
        self.ddrphy = s7ddrphy.K7DDRPHY(platform.request("ddram"), memtype="DDR3", nphases=4, sys_clk_freq=sys_clk_freq)
        self.dram_module = MODULES[module_name](sys_clk_freq, "1:4")  # kept so its timings can be exported
        self.add_sdram("sdram", phy=self.ddrphy, module=self.dram_module, size=DRAM_CPU_WINDOW,
                       l2_cache_size=0)  # no write-back cache in front of DRAM, so the bus sees what the sequencer wrote


def build_soc():
    soc = KintexSoC(
        cpu_type="vexriscv",
        cpu_variant="lite",  # only runs the BIOS DRAM calibration
        uart_name="crossover+uartbone",
        uart_baudrate=UART_BAUDRATE,
        integrated_rom_size=0x20000,  # LiteX's default size, holds the BIOS
    )
    soc.add_constant("UART_BAUDRATE", UART_BAUDRATE)  # the host reads it from csr.csv
    add_sequencer(soc)
    return soc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=os.environ["ROWBIT_BUILD_DIR"])
    args = parser.parse_args()
    Builder(build_soc(), output_dir=args.output_dir, csr_csv=os.path.join(args.output_dir, "csr.csv")).build(run=False)


if __name__ == "__main__":
    main()
