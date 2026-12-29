#!/usr/bin/env bash
# Run a trained policy on the two follower arms. THE ARMS MOVE ON THEIR OWN.
# Extra arguments go to lerobot-rollout.
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

build_robot_args
add_camera_args
require POLICY_REPO TASK DATASET_FPS ROLLOUT_DURATION_S
run lerobot-rollout "${ROBOT_ARGS[@]}" \
  --strategy.type=base \
  --policy.path="$POLICY_REPO" \
  --task="$TASK" \
  --fps="$DATASET_FPS" \
  --duration="$ROLLOUT_DURATION_S" \
  "$@"
