# Xilinx KC705
ROWBIT_PART="xc7k325tffg900-2"
ROWBIT_FAMILY="kintex7"
ROWBIT_DIE="xc7k325t"
ROWBIT_SOC="soc.kintex.soc"  # Python module that writes the SoC
ROWBIT_BUILD_NAME="xilinx_kc705"  # LiteX's build name: the platform's name
ROWBIT_PROGRAMMER_ARGS="-b kc705"
if [ "${ROWBIT_MODULE:-}" = "4gb" ]; then
  ROWBIT_SUBARRAY_SIZES="512"  # rows per subarray, repeating; measured on the 4 GB module
else
  ROWBIT_SUBARRAY_SIZES="416 416 416 416 384"  # rows per subarray, repeating every 2048 rows; measured with scripts/map-subarrays.sh
fi
ROWBIT_COPY_PRECHARGE_TO_ACTIVATE=2  # 5.0 ns; 3 tCK (7.5 ns) has ~3.5% bit errors on the 4 GB module
# The UART is the board's CP2103 USB bridge.
rowbit_find_uart() {
  ls /dev/serial/by-id/*CP2103* 2>/dev/null | head -1
}
