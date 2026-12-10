# Usage: source env.sh  (works from bash and zsh)
export ROWBIT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-${(%):-%x}}")" && pwd)"
. "$ROWBIT_ROOT/scripts/toolchain-versions.sh"
export ROWBIT_BOARD="${ROWBIT_BOARD:-arty}"  # arty or kintex
export ROWBIT_MODULE="${ROWBIT_MODULE:-}"
. "$ROWBIT_ROOT/scripts/$ROWBIT_BOARD/board.sh"
export ROWBIT_PART ROWBIT_FAMILY ROWBIT_DIE ROWBIT_SOC ROWBIT_BUILD_NAME ROWBIT_PROGRAMMER_ARGS ROWBIT_SUBARRAY_SIZES ROWBIT_COPY_PRECHARGE_TO_ACTIVATE
export ROWBIT_BUILD_DIR="$ROWBIT_ROOT/build/$ROWBIT_BOARD${ROWBIT_MODULE:+-$ROWBIT_MODULE}"
export PRJXRAY_DB_DIR="$ROWBIT_TOOLS_DIR/prjxray-db-$PRJXRAY_DB_COMMIT"
if [ "$(uname -s)" = Darwin ]; then
  export PRJXRAY_BIN="$HOME/.nix-profile/bin"
  tool_dirs="$PRJXRAY_BIN"
else
  export PRJXRAY_BIN="$PRJXRAY_DIR/install/bin"
  tool_dirs="$PRJXRAY_BIN:$OSS_CAD_SUITE_DIR/bin:$RISCV_GCC_DIR/bin:$UV_DIR:$CMAKE_DIR/bin"
fi
export PATH="$ROWBIT_ROOT/scripts:$ROWBIT_TOOLS_DIR/nextpnr/build:$tool_dirs:$PATH"
unset tool_dirs

# LiteX builds firmware with the RISC-V compiler named <triple>-gcc.
export LITEX_ENV_CC_TRIPLE="${RISCV_GCC%-gcc}"
# Hide fasm's harmless "slow parser" warning.
export PYTHONWARNINGS="ignore::RuntimeWarning"
export ROWBIT_UART="${ROWBIT_UART:-$(rowbit_find_uart | head -1)}"

. "$ROWBIT_ROOT/.venv/bin/activate"
