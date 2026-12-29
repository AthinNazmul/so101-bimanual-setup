#!/usr/bin/env bash
# Record a two-arm dataset. Extra arguments go to lerobot-record.
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

build_robot_args
add_camera_args
build_teleop_args
require HF_USER DATASET_NAME TASK DATASET_FPS NUM_EPISODES EPISODE_TIME_S RESET_TIME_S PUSH_TO_HUB
run lerobot-record "${ROBOT_ARGS[@]}" "${TELEOP_ARGS[@]}" \
  --dataset.repo_id="$HF_USER/$DATASET_NAME" \
  --dataset.single_task="$TASK" \
  --dataset.fps="$DATASET_FPS" \
  --dataset.num_episodes="$NUM_EPISODES" \
  --dataset.episode_time_s="$EPISODE_TIME_S" \
  --dataset.reset_time_s="$RESET_TIME_S" \
  --dataset.push_to_hub="$PUSH_TO_HUB" \
  "$@"
