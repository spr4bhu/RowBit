#!/usr/bin/env bash
# Loads the SoC bitstream into the board's FPGA (lost at power off).
set -euo pipefail
. "$(cd "$(dirname "$0")/.." && pwd)/env.sh"
openFPGALoader $ROWBIT_PROGRAMMER_ARGS "${1:-$ROWBIT_BUILD_DIR/gateware/$ROWBIT_BUILD_NAME.bit}"
