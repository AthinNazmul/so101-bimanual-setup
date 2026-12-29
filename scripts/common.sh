# Shared by the other scripts: loads config.env and builds the LeRobot arguments.
# shellcheck shell=bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG_FILE="${CONFIG_FILE:-$REPO_DIR/config.env}"

die() { echo "Error: $*" >&2; exit 1; }

[[ -f "$CONFIG_FILE" ]] || die "$CONFIG_FILE not found. Run: cp config.env.example config.env"
# shellcheck disable=SC1090
source "$CONFIG_FILE"

# require VAR...: stop if a setting is empty or still a placeholder
require() {
  local name
  for name in "$@"; do
    [[ -n "${!name:-}" ]] || die "$name is not set in $CONFIG_FILE"
    [[ "${!name}" != *CHANGE_ME* && "${!name}" != *YYYYMMDD* ]] || die "$name still has its placeholder value in $CONFIG_FILE"
  done
}

camera_json() { # name serial
  printf '{"%s": {"type": "intelrealsense", "serial_number_or_name": "%s", "width": %s, "height": %s, "fps": %s}}' \
    "$1" "$2" "$CAMERA_WIDTH" "$CAMERA_HEIGHT" "$CAMERA_FPS"
}

build_robot_args() {
  require LEFT_FOLLOWER_PORT RIGHT_FOLLOWER_PORT ROBOT_ID NUM_READ_RETRIES
  ROBOT_ARGS=(
    --robot.type=bi_so_follower
    --robot.id="$ROBOT_ID"
    --robot.left_arm_config.port="$LEFT_FOLLOWER_PORT"
    --robot.right_arm_config.port="$RIGHT_FOLLOWER_PORT"
    --robot.left_arm_config.num_read_retries="$NUM_READ_RETRIES"
    --robot.right_arm_config.num_read_retries="$NUM_READ_RETRIES"
  )
}

# Dataset keys become left_wrist, right_wrist and front
add_camera_args() {
  [[ "${USE_CAMERAS:-true}" == true ]] || return 0
  require LEFT_WRIST_SERIAL RIGHT_WRIST_SERIAL FRONT_SERIAL CAMERA_WIDTH CAMERA_HEIGHT CAMERA_FPS
  ROBOT_ARGS+=(
    --robot.left_arm_config.cameras="$(camera_json wrist "$LEFT_WRIST_SERIAL")"
    --robot.right_arm_config.cameras="$(camera_json wrist "$RIGHT_WRIST_SERIAL")"
    --robot.cameras="$(camera_json front "$FRONT_SERIAL")"
  )
}

build_teleop_args() {
  require LEFT_LEADER_PORT RIGHT_LEADER_PORT TELEOP_ID NUM_READ_RETRIES
  TELEOP_ARGS=(
    --teleop.type=bi_so_leader
    --teleop.id="$TELEOP_ID"
    --teleop.left_arm_config.port="$LEFT_LEADER_PORT"
    --teleop.right_arm_config.port="$RIGHT_LEADER_PORT"
    --teleop.left_arm_config.num_read_retries="$NUM_READ_RETRIES"
    --teleop.right_arm_config.num_read_retries="$NUM_READ_RETRIES"
  )
}

# DRY_RUN=1 prints the command instead of running it
run() {
  if [[ "${DRY_RUN:-0}" == 1 ]]; then
    printf '%q ' "$@"; echo
  else
    "$@"
  fi
}
