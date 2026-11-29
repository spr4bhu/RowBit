# Usage: source env.sh  (works from bash and zsh)
export ROWBIT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-${(%):-%x}}")" && pwd)"
. "$ROWBIT_ROOT/scripts/toolchain-versions.sh"
export ROWBIT_PART

export ROWBIT_FAMILY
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
# The Arty's UART is the second FTDI port.
export ARTY_UART="${ARTY_UART:-$(ls /dev/cu.usbserial-*1 2>/dev/null | head -1)}"

. "$ROWBIT_ROOT/.venv/bin/activate"
