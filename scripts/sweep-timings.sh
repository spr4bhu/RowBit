#!/usr/bin/env bash
# Sweeps ACT -T1- PRE -T2- ACT on one random subarray, into results/timing-sweep-<board serial>.json.
set -euo pipefail
. "$(cd "$(dirname "$0")/.." && pwd)/env.sh"
python3 -m rowbit.characterize.timing_sweep
