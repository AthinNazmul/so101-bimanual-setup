#!/usr/bin/env bash
# Calibrate both follower arms, both leader arms, or all four.
# Usage: scripts/calibrate.sh [followers|leaders|all]
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

target="${1:-all}"
[[ "$target" =~ ^(followers|leaders|all)$ ]] || die "Usage: $0 [followers|leaders|all]"

if [[ "$target" != leaders ]]; then
  build_robot_args
  run lerobot-calibrate "${ROBOT_ARGS[@]}"
fi
if [[ "$target" != followers ]]; then
  build_teleop_args
  run lerobot-calibrate "${TELEOP_ARGS[@]}"
fi
