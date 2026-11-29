# Pinned toolchain

ROWBIT_TOOLS_DIR="${ROWBIT_TOOLS_DIR:-$HOME/opt/openxc7}"

if [ "$(uname -s)" = Darwin ]; then
  BREW_PACKAGES="yosys openfpgaloader riscv64-elf-gcc icarus-verilog verilator python@3.14"
  YOSYS_VERSION="0.71+post"
  OPENFPGALOADER_VERSION="1.2.0"
  RISCV_GCC="riscv64-elf-gcc"
  RISCV_GCC_VERSION="16.2.0"
  ICARUS_VERSION="13.0"
  VERILATOR_VERSION="5.054"
  PRJXRAY_FLAKE="github:openxc7/toolchain-nix/68a64b2137d6229599ae149f43c8dfa43235cd26#prjxray"
else
  # Linux x86_64 without root: release archives, unpacked under ROWBIT_TOOLS_DIR and checked against their sha256.
  OSS_CAD_SUITE_DATE="20261129"  # yosys, Icarus, Verilator, openFPGALoader
  OSS_CAD_SUITE_URL="https://github.com/YosysHQ/oss-cad-suite-build/releases/download/2026-11-29/oss-cad-suite-linux-x64-$OSS_CAD_SUITE_DATE.tgz"
  OSS_CAD_SUITE_SHA256="249d7688989f86a7bf19d16da637318c1014ff085381fd32720e7e278550b999"
  OSS_CAD_SUITE_DIR="$ROWBIT_TOOLS_DIR/oss-cad-suite-$OSS_CAD_SUITE_DATE"
  YOSYS_VERSION="0.71+140"
  OPENFPGALOADER_VERSION="1.2.0"
  ICARUS_VERSION="14.0"
  VERILATOR_VERSION="5.055"

  RISCV_GCC="riscv-none-elf-gcc"
  RISCV_GCC_VERSION="15.2.0"
  RISCV_GCC_URL="https://github.com/xpack-dev-tools/riscv-none-elf-gcc-xpack/releases/download/v15.2.0-1/xpack-riscv-none-elf-gcc-15.2.0-1-linux-x64.tar.gz"
  RISCV_GCC_SHA256="aaaa8060c914851a3e5ee1ba82cc3d6f80972f90638a05c6e823a37557a33758"
  RISCV_GCC_DIR="$ROWBIT_TOOLS_DIR/riscv-gcc-$RISCV_GCC_VERSION"

  UV_VERSION="0.13.10"  # installs the Python below
  UV_URL="https://github.com/astral-sh/uv/releases/download/$UV_VERSION/uv-x86_64-unknown-linux-gnu.tar.gz"
  UV_SHA256="bf65ac1a0af10f92c522d91ac096c7c0a39657647b155577e7836c2cbbb4526c"
  UV_DIR="$ROWBIT_TOOLS_DIR/uv-$UV_VERSION"

  CMAKE_VERSION="3.31.12"  # nextpnr needs 3.25 or newer
  CMAKE_URL="https://github.com/Kitware/CMake/releases/download/v$CMAKE_VERSION/cmake-$CMAKE_VERSION-linux-x86_64.tar.gz"
  CMAKE_SHA256="0dc2e9a6860f06bf10bd8fadc03e35d9eeb4df46e33763a7e480e987758f385c"
  CMAKE_DIR="$ROWBIT_TOOLS_DIR/cmake-$CMAKE_VERSION"

  # Built from source: the commit the Nix flake above builds on macOS.
  PRJXRAY_REPO="https://github.com/openXC7/prjxray.git"
  PRJXRAY_COMMIT="1cd6ae3e6afff798201259e17aa605afe97b86d6"
  PRJXRAY_DIR="$ROWBIT_TOOLS_DIR/prjxray-$PRJXRAY_COMMIT"
fi
PYTHON_VERSION="3.14"

PRJXRAY_VERSION="0.9.2"
PRJXRAY_DB_REPO="https://github.com/openXC7/prjxray-db.git"
PRJXRAY_DB_COMMIT="a90f27c1caefee5276f47440f4c730b50519a86f"

# nextpnr-himbaechel with the xilinx uarch (successor of the archived nextpnr-xilinx)
NEXTPNR_REPO="https://github.com/openXC7/nextpnr.git"
NEXTPNR_COMMIT="42d06c5ff00aa04fd06f414b8e0e1ef3673c3a33"

# Arty's xc7a35ticsg324-1L is the same die
ROWBIT_PART="xc7a35tcsg324-1"
ROWBIT_FAMILY="artix7"
ROWBIT_DIE="xc7a50t"  # prjxray's fabric for the 35T; the nextpnr chipdb is built for it
