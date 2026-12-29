#!/usr/bin/env bash
# Drive both followers with both leaders. Extra arguments go to lerobot-teleoperate.
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

build_robot_args
add_camera_args
build_teleop_args
run lerobot-teleoperate "${ROBOT_ARGS[@]}" "${TELEOP_ARGS[@]}" "$@"
