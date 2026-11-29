#!/usr/bin/env bash
# Installs the pinned toolchain. Safe to re-run: finished steps are skipped.
set -euo pipefail
repo_dir="$(cd "$(dirname "$0")/.." && pwd)"
. "$repo_dir/scripts/toolchain-versions.sh"
. "$repo_dir/scripts/${ROWBIT_BOARD:-arty}/board.sh"
nextpnr_dir="$ROWBIT_TOOLS_DIR/nextpnr"
prjxray_db_dir="$ROWBIT_TOOLS_DIR/prjxray-db-$PRJXRAY_DB_COMMIT"  # new db, new path: ninja rebuilds the chipdb

fail() { echo "error: $1" >&2; exit 1; }

# Fetches only the pinned commit (prjxray-db's history is large).
checkout() {
  local repo="$1" dir="$2" commit="$3"
  [ -d "$dir/.git" ] || { git init -q "$dir" && git -C "$dir" remote add origin "$repo"; }
  git -C "$dir" fetch -q --depth 1 origin "$commit"
  git -C "$dir" checkout -q "$commit"
}

install_macos_tools() {
  command -v brew >/dev/null || fail "Homebrew not found. Install it from https://brew.sh and re-run."
  command -v nix >/dev/null || fail "Nix not found. Install it from https://determinate.systems/nix-installer and re-run."
  # Only install what's missing: brew install would upgrade installed tools past the pins.
  for package in $BREW_PACKAGES; do
    brew list --versions "$package" >/dev/null || HOMEBREW_NO_INSTALL_UPGRADE=1 brew install "$package"
  done
  nix profile list | grep -q "$PRJXRAY_FLAKE" || nix profile add "$PRJXRAY_FLAKE"
}

# Downloads a .tar.gz, checks its sha256 and unpacks it (top folder dropped) into dir.
unpack() {
  local url="$1" sha256="$2" dir="$3"
  [ -d "$dir" ] && return 0
  rm -rf "$dir.partial" && mkdir -p "$dir.partial"
  curl -fsSL -o "$dir.download" "$url"
  echo "$sha256  $dir.download" | sha256sum -c --quiet - || fail "checksum mismatch for $url"
  tar -xzf "$dir.download" -C "$dir.partial" --strip-components=1
  mv "$dir.partial" "$dir" && rm "$dir.download"
}

build_prjxray() {
  [ -d "$PRJXRAY_DIR/install/usr/share/python3/prjxray" ] && return 0  # the last thing installed
  checkout "$PRJXRAY_REPO" "$PRJXRAY_DIR" "$PRJXRAY_COMMIT"
  git -C "$PRJXRAY_DIR" submodule update -q --init --depth 1 third_party/abseil-cpp third_party/googletest \
    third_party/gflags third_party/yaml-cpp third_party/sanitizers-cmake
  cmake -S "$PRJXRAY_DIR" -B "$PRJXRAY_DIR/build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_CXX_FLAGS="-include stdint.h -Wno-deprecated -Wno-free-nonheap-object"
  ninja -C "$PRJXRAY_DIR/build" xc7frames2bit bitread xc7patch
  # Same layout as the Nix package: tools in bin/, the Python package in usr/share/python3/.
  mkdir -p "$PRJXRAY_DIR/install/bin" "$PRJXRAY_DIR/install/usr/share/python3"
  cp "$PRJXRAY_DIR"/build/tools/{xc7frames2bit,bitread,xc7patch} "$PRJXRAY_DIR/install/bin"
  install -m 755 "$PRJXRAY_DIR/utils/fasm2frames.py" "$PRJXRAY_DIR/install/bin/fasm2frames"
  install -m 755 "$PRJXRAY_DIR/utils/bit2fasm.py" "$PRJXRAY_DIR/install/bin/bit2fasm"
  cp -R "$PRJXRAY_DIR/prjxray" "$PRJXRAY_DIR/install/usr/share/python3/"
}

install_linux_tools() {
  for tool in git curl tar sha256sum make ninja gcc g++ pkg-config; do
    command -v "$tool" >/dev/null || fail "$tool not found. Ask an admin to install: git curl ninja-build build-essential pkg-config libboost-all-dev libeigen3-dev"
  done
  [ -d /usr/include/boost ] || fail "Boost headers not found. Ask an admin to install libboost-all-dev"
  [ -d /usr/include/eigen3 ] || fail "Eigen headers not found. Ask an admin to install libeigen3-dev"
  mkdir -p "$ROWBIT_TOOLS_DIR"
  unpack "$OSS_CAD_SUITE_URL" "$OSS_CAD_SUITE_SHA256" "$OSS_CAD_SUITE_DIR"
  unpack "$RISCV_GCC_URL" "$RISCV_GCC_SHA256" "$RISCV_GCC_DIR"
  unpack "$UV_URL" "$UV_SHA256" "$UV_DIR"
  unpack "$CMAKE_URL" "$CMAKE_SHA256" "$CMAKE_DIR"
  export PATH="$CMAKE_DIR/bin:$PATH"
  build_prjxray
}

create_venv() {
  [ -d "$repo_dir/.venv" ] && return 0
  if [ "$(uname -s)" = Darwin ]; then
    "python$PYTHON_VERSION" -m venv "$repo_dir/.venv"
  else
    export UV_PYTHON_INSTALL_DIR="$ROWBIT_TOOLS_DIR/python" UV_CACHE_DIR="$ROWBIT_TOOLS_DIR/uv-cache"
    "$UV_DIR/uv" venv --seed --managed-python --python "$PYTHON_VERSION" "$repo_dir/.venv"
  fi
}

case "$(uname -s)-$(uname -m)" in
  Darwin-arm64) install_macos_tools ;;
  Linux-x86_64) install_linux_tools ;;
  *) fail "only Apple Silicon macOS and x86_64 Linux are supported" ;;
esac

mkdir -p "$ROWBIT_TOOLS_DIR"
checkout "$PRJXRAY_DB_REPO" "$prjxray_db_dir" "$PRJXRAY_DB_COMMIT"
checkout "$NEXTPNR_REPO" "$nextpnr_dir" "$NEXTPNR_COMMIT"
git -C "$nextpnr_dir" submodule update --init himbaechel/uarch/xilinx/meta

# OpenMP off, as on every platform. Always run: a no-op when up to date; also builds the chipdb.
cmake -S "$nextpnr_dir" -B "$nextpnr_dir/build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DARCH=himbaechel -DHIMBAECHEL_UARCH=xilinx -DHIMBAECHEL_XILINX_DEVICES="$ROWBIT_DIE" \
  -DHIMBAECHEL_PRJXRAY_DB="$prjxray_db_dir" -DBUILD_GUI=OFF -DBUILD_PYTHON=OFF -DBUILD_TESTS=OFF -DUSE_OPENMP=OFF
ninja -C "$nextpnr_dir/build"

create_venv
"$repo_dir/.venv/bin/pip" install -q -r "$repo_dir/requirements.txt"
"$repo_dir/.venv/bin/pip" install -q -e "$repo_dir"
