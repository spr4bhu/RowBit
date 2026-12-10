# Xilinx KC705
ROWBIT_PART="xc7k325tffg900-2"
ROWBIT_FAMILY="kintex7"
ROWBIT_DIE="xc7k325t"
ROWBIT_SOC="soc.kintex.soc"  # Python module that writes the SoC
ROWBIT_BUILD_NAME="xilinx_kc705"  # LiteX's build name: the platform's name
ROWBIT_PROGRAMMER_ARGS="-b kc705"
ROWBIT_SUBARRAY_SIZES="416 416 416 416 384"  # rows per subarray, repeating every 2048 rows; measured with scripts/map-subarrays.sh
if [ "${ROWBIT_MODULE:-}" = "4gb" ]; then
  ROWBIT_COPY_PRECHARGE_TO_ACTIVATE=3  # 7.5 ns; 2 tCK (5.0 ns) triggers multi-row activation on multi-bit flips
else
  ROWBIT_COPY_PRECHARGE_TO_ACTIVATE=2  # 5.0 ns on the kit module (2.5 / 7.5 / 10 ns don't copy)
fi
# The UART is the board's CP2103 USB bridge.
rowbit_find_uart() {
  ls /dev/serial/by-id/*CP2103* 2>/dev/null | head -1
}
