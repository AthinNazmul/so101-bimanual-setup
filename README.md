# Two-arm SO-101 setup for LeRobot

A physical two-arm robot station, a dataset recorded on it, a policy trained from that data, and tools to check the station and measure how the two arms work together. It uses two SO-101 follower arms, two leader arms and three Intel RealSense cameras, and runs on [LeRobot](https://github.com/huggingface/lerobot).

![Workspace seen from the front camera](docs/workspace.png)

**Task:** move the box to a fixed position with the left arm, then place the screwdriver in the box with the right arm.

## What this project adds

LeRobot provides the robot drivers and the recording, training and rollout programs, including two-arm support (`bi_so_follower`, `bi_so_leader`). This project adds:

- **The station:** four arms and three cameras (one on each wrist, one in front) set up for a two-arm task.
- **A dataset:** 7 teleoperated demonstrations of that task, [published on Hugging Face](https://huggingface.co/datasets/hydraathiin/so101-box-screwdriver_20260927_074033).
- **A policy:** ACT [trained on those demonstrations](https://huggingface.co/hydraathiin/box-screwdriver-policy).
- **A two-arm analysis tool:** [`analyze_dataset.py`](scripts/analyze_dataset.py) measures how the arms share the work and how closely the followers track the leaders.
- **A setup checker:** [`check_setup.py`](scripts/check_setup.py) streams all cameras at once and reports the frame rate each one really delivers, to find camera problems before a recording session.
- **One-file configuration:** every script reads the same `config.env`.

## Results: how the arms share the work

![Timeline of which arm is moving in each of the 7 episodes](docs/arm_usage.svg)

- **Both arms move together 26% of the time.** The left arm moves alone 27% of the time, the right arm alone 18%, and neither moves for 30%.
- **The followers stay close to the leaders:** the average gap is 0.6 to 2.6 degrees, depending on the joint. It is largest at the right elbow.

An arm counts as moving when any of its joints is faster than 5 units per second (degrees, or 0-100 for the gripper). The result depends on that limit: using 3 or 10 instead gives 29% or 20% for both arms together.

Reproduce this with any dataset recorded with `bi_so_follower`:

```bash
scripts/analyze_dataset.py ~/.cache/huggingface/lerobot/<user>/<dataset> --svg docs/arm_usage.svg
```

## Hardware

| Part | Quantity | Role |
|---|---|---|
| SO-101 follower arm | 2 | Left and right robot arms |
| SO-101 leader arm | 2 | Moved by hand to control the followers |
| Intel RealSense camera | 3 | Left wrist, right wrist, front view |

```mermaid
flowchart LR
  LL[Left leader] -->|USB| PC
  RL[Right leader] -->|USB| PC
  PC -->|USB| LF[Left follower]
  PC -->|USB| RF[Right follower]
  LW[Left wrist camera] -->|USB| PC
  FC[Front camera] -->|USB| PC
  RW[Right wrist camera] -->|USB| PC
```

## Install

The commands were checked against LeRobot 0.6.2 (commit [`b6ec0060`](https://github.com/huggingface/lerobot/tree/b6ec0060)) on Linux. Follow the [LeRobot installation guide](https://huggingface.co/docs/lerobot/installation), then from your LeRobot checkout:

```bash
pip install -e ".[core_scripts,training,feetech,intelrealsense]"
```

Assemble the arms and set the motor IDs with the [SO-101 guide](https://huggingface.co/docs/lerobot/so101). Then, in this repo:

```bash
cp config.env.example config.env
```

## Configure

Fill in `config.env`:

1. **Ports:** run `lerobot-find-port` once per arm. `/dev/ttyACM*` numbers can change after a replug, so use the names under `/dev/serial/by-id/` if you can.
2. **Cameras:** run `lerobot-find-cameras realsense`. It lists serial numbers and saves a picture from each camera, which shows you which one is which.
3. **Dataset:** set your Hugging Face username, the task and the number of episodes.

`config.env` is ignored by git, so your ports, serials and username stay out of commits.

## Use

Run these in order, from the repo folder with your LeRobot environment active:

| Step | Command |
|---|---|
| Check ports and cameras (arms do not move) | `scripts/check_setup.sh` |
| Calibrate all four arms | `scripts/calibrate.sh` |
| Teleoperate | `scripts/teleoperate.sh --display_data=true` |
| Record a dataset | `scripts/record.sh` |
| Train an ACT policy | `scripts/train.sh` |
| Run the policy | `scripts/rollout.sh` |

- **Preview a command:** `DRY_RUN=1 scripts/record.sh` prints it without running it.
- **Change an option once:** extra arguments are passed to LeRobot, for example `scripts/record.sh --dataset.num_episodes=2`.
- **Work without cameras:** set `USE_CAMERAS=false`.
- **Uploading:** recording uploads only if `PUSH_TO_HUB=true`. Training uploads the policy to `POLICY_REPO`. Log in first with `hf auth login`.

> [!WARNING]
> During `rollout.sh` the arms move on their own. Clear the workspace and keep the power switch within reach. For a first test, limit each movement with `--robot.left_arm_config.max_relative_target=5 --robot.right_arm_config.max_relative_target=5`.

### What gets recorded

| Key | Content |
|---|---|
| `observation.state` | 12 joint positions: 6 left, 6 right |
| `action` | 12 joint targets: 6 left, 6 right |
| `observation.images.left_wrist` | Left wrist camera |
| `observation.images.right_wrist` | Right wrist camera |
| `observation.images.front` | Front camera |

Use the same camera names, resolution and frame rate for recording and rollout.

## Dataset and policy

- Dataset: [so101-box-screwdriver](https://huggingface.co/datasets/hydraathiin/so101-box-screwdriver_20260927_074033), 7 episodes, 6,694 frames at 25 FPS, 640x480
- Policy: [box-screwdriver-policy](https://huggingface.co/hydraathiin/box-screwdriver-policy), ACT, trained for 5,000 steps with batch size 8

This is an early result from a very small dataset. **The policy's success rate has not been measured yet.**

## Troubleshooting

| Problem | Try |
|---|---|
| `Incorrect status packet!` | Raise `NUM_READ_RETRIES`, and check the motor cables and power |
| Arms respond on the wrong side | The ports changed or are swapped: run `lerobot-find-port` again |
| Permission denied on `/dev/ttyACM*` | `sudo usermod -aG dialout $USER`, then log out and back in |
| Recording with cameras stops before an episode is saved | Run `scripts/check_setup.sh --seconds=60` to see which camera is slow or stops. Connect the cameras to separate USB 3 ports, and lower the resolution or frame rate |

## Related work

- [LeRobot](https://github.com/huggingface/lerobot) by Hugging Face provides the robot, recording, training and rollout code.
- [lerobot-so101-bimanual](https://github.com/leehe228/lerobot-so101-bimanual) by Hoeun Lee is an earlier two-arm SO-101 project.
- [SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100) by TheRobotStudio is the arm design.

## License

[Apache 2.0](LICENSE)
