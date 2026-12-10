# Digilent Arty A7-35T
ROWBIT_PART="xc7a35tcsg324-1"  # the board's xc7a35ticsg324-1L is the same die
ROWBIT_FAMILY="artix7"
ROWBIT_DIE="xc7a50t"  # prjxray's fabric for the 35T; the nextpnr chipdb is built for it
ROWBIT_SOC="soc.arty.soc"  # Python module that writes the SoC
ROWBIT_BUILD_NAME="digilent_arty"  # LiteX's build name: the platform's name
ROWBIT_PROGRAMMER_ARGS="-b arty_a7_35t"
ROWBIT_SUBARRAY_SIZES="512"  # rows per subarray, repeating; measured with scripts/map-subarrays.sh
ROWBIT_COPY_PRECHARGE_TO_ACTIVATE=2  # 5.7 ns on the Arty chip
# The UART is the second FTDI port.
rowbit_find_uart() {
  ls /dev/cu.usbserial-*1 2>/dev/null | head -1
  ls /dev/serial/by-id/*Digilent*-if01-port0 2>/dev/null | head -1
}
