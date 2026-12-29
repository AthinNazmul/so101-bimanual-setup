#!/usr/bin/env bash
# Train an ACT policy and upload it to POLICY_REPO. Extra arguments go to lerobot-train.
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

require TRAIN_DATASET POLICY_REPO TRAIN_STEPS BATCH_SIZE
run lerobot-train \
  --dataset.repo_id="$TRAIN_DATASET" \
  --policy.type=act \
  --policy.device=cuda \
  --policy.repo_id="$POLICY_REPO" \
  --output_dir="outputs/train/${POLICY_REPO##*/}" \
  --steps="$TRAIN_STEPS" \
  --batch_size="$BATCH_SIZE" \
  "$@"
