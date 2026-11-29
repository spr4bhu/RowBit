#!/usr/bin/env bash
# Fails if any installed tool or Python package differs from its pin.
set -uo pipefail
repo_dir="$(cd "$(dirname "$0")/.." && pwd)"
. "$repo_dir/scripts/toolchain-versions.sh"
. "$repo_dir/scripts/${ROWBIT_BOARD:-arty}/board.sh"
nextpnr_dir="$ROWBIT_TOOLS_DIR/nextpnr"
prjxray_db_dir="$ROWBIT_TOOLS_DIR/prjxray-db-$PRJXRAY_DB_COMMIT"
failed=0

check() {
  local name="$1" wanted="$2" installed="$3"
  if [ "$wanted" = "$installed" ]; then
    echo "ok   $name $installed"
  else
    echo "BAD  $name: want $wanted, have ${installed:-none}"
    failed=1
  fi
}

commit_of() { git -C "$1" rev-parse HEAD 2>/dev/null; }

prjxray_flake_installed() {
  nix profile list 2>/dev/null | sed 's/\x1b\[[0-9;]*m//g' \
    | awk '/Locked flake URL/ && /toolchain-nix/ {print $4 "#prjxray"; exit}'
}

check yosys "$YOSYS_VERSION" "$(yosys -V 2>/dev/null | awk '{print $2}')"
check openfpgaloader "$OPENFPGALOADER_VERSION" "$(openFPGALoader --version 2>&1 | sed -n 's/^openFPGALoader v//p')"
check "$RISCV_GCC" "$RISCV_GCC_VERSION" "$("$RISCV_GCC" -dumpversion 2>/dev/null)"
check iverilog "$ICARUS_VERSION" "$(iverilog -V 2>/dev/null | sed -n '1s/.*version \([0-9.]*\).*/\1/p')"
check verilator "$VERILATOR_VERSION" "$(verilator --version 2>/dev/null | awk '{print $2}')"
check python "$PYTHON_VERSION" "$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
if [ "$(uname -s)" = Darwin ]; then
  check prjxray "$PRJXRAY_FLAKE" "$(prjxray_flake_installed)"
else
  check cmake "$CMAKE_VERSION" "$(cmake --version 2>/dev/null | sed -n '1s/cmake version //p')"
  check uv "$UV_VERSION" "$("$UV_DIR/uv" --version 2>/dev/null | awk '{print $2}')"
  check prjxray "$PRJXRAY_COMMIT" "$(commit_of "$PRJXRAY_DIR")"
fi
check nextpnr "$NEXTPNR_COMMIT" "$(commit_of "$nextpnr_dir")"
# The binary reports git's abbreviated hash, whose length varies; it must be a prefix of the pinned commit.
binary_commit="$("$nextpnr_dir/build/nextpnr-himbaechel" --version 2>&1 | sed -n 's/.*(Version \([0-9a-f]*\)).*/\1/p')"
[ -n "$binary_commit" ] && [[ "$NEXTPNR_COMMIT" == "$binary_commit"* ]] && binary_commit="$NEXTPNR_COMMIT"
check nextpnr-binary "$NEXTPNR_COMMIT" "$binary_commit"
check prjxray-db "$PRJXRAY_DB_COMMIT" "$(commit_of "$prjxray_db_dir")"

# The part's fabric (die) and family, as prjxray-db maps them.
mapping="$prjxray_db_dir/$ROWBIT_FAMILY/mapping"
device="$(awk -v part="$ROWBIT_PART:" '$1 == part {getline; print $2}' "$mapping/parts.yaml" 2>/dev/null)"
check die "$ROWBIT_DIE" "$(awk -v device="\"$device\":" '$1 == device {getline; gsub(/"/, "", $2); print $2}' \
  "$mapping/devices.yaml" 2>/dev/null)"

chipdb="$nextpnr_dir/build/share/himbaechel/xilinx/chipdb-$ROWBIT_DIE.bin"
if [ -f "$chipdb" ]; then echo "ok   chipdb $ROWBIT_DIE"; else echo "BAD  chipdb missing: $chipdb"; failed=1; fi

installed_packages="$(pip freeze 2>/dev/null)"
while read -r pinned_package; do
  if grep -qxF "$pinned_package" <<<"$installed_packages"; then
    echo "ok   $pinned_package"
  else
    echo "BAD  not installed: $pinned_package"
    failed=1
  fi
done <"$repo_dir/requirements.txt"

exit $failed
