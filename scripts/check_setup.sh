#!/usr/bin/env bash
# Check the ports and stream all cameras together, without moving the arms.
# Extra arguments go to check_setup.py, for example: --seconds=60
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

require LEFT_FOLLOWER_PORT RIGHT_FOLLOWER_PORT LEFT_LEADER_PORT RIGHT_LEADER_PORT DATASET_FPS
args=(
  --port="left follower=$LEFT_FOLLOWER_PORT"
  --port="right follower=$RIGHT_FOLLOWER_PORT"
  --port="left leader=$LEFT_LEADER_PORT"
  --port="right leader=$RIGHT_LEADER_PORT"
  --dataset-fps="$DATASET_FPS"
)
if [[ "${USE_CAMERAS:-true}" == true ]]; then
  require LEFT_WRIST_SERIAL RIGHT_WRIST_SERIAL FRONT_SERIAL CAMERA_WIDTH CAMERA_HEIGHT CAMERA_FPS
  args+=(
    --camera="left_wrist=$LEFT_WRIST_SERIAL"
    --camera="right_wrist=$RIGHT_WRIST_SERIAL"
    --camera="front=$FRONT_SERIAL"
    --width="$CAMERA_WIDTH" --height="$CAMERA_HEIGHT" --fps="$CAMERA_FPS"
  )
fi
run python "$REPO_DIR/scripts/check_setup.py" "${args[@]}" "$@"
