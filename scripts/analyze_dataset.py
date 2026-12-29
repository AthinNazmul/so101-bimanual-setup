#!/usr/bin/env python
"""Measure how two arms share the work in a LeRobot dataset recorded with bi_so_follower.

For every moment of every episode, each arm is classed as moving or still, which shows how
much of the task is truly two-handed. Also reports how closely the followers track the leaders.

Usage:
    scripts/analyze_dataset.py ~/.cache/huggingface/lerobot/<user>/<dataset> [--svg docs/arm_usage.svg]
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

LABELS = ("Both arms", "Left arm only", "Right arm only", "Neither")
BOTH, LEFT, RIGHT, NEITHER = range(4)
COLORS = ("#00b894", "#257de0", "#f47230", "#e4e4e4")


def is_moving(positions: np.ndarray, fps: float, threshold: float, window_s: float = 0.2) -> np.ndarray:
    """True where any joint's speed, averaged over `window_s`, exceeds `threshold` (units/s)."""
    half = max(1, round(window_s * fps / 2))
    index = np.arange(len(positions))
    before = np.maximum(index - half, 0)
    after = np.minimum(index + half, len(positions) - 1)
    seconds = np.maximum(after - before, 1) / fps
    speed = np.abs(positions[after] - positions[before]) / seconds[:, None]
    return speed.max(axis=1) > threshold


def classify(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    """Combine two moving/still arrays into one BOTH/LEFT/RIGHT/NEITHER code per frame."""
    return np.select([left & right, left, right], [BOTH, LEFT, RIGHT], NEITHER)


def analyze(root: Path, threshold: float) -> tuple[list[dict], np.ndarray, list[str], float]:
    info = json.loads((root / "meta/info.json").read_text())
    names = info["features"]["action"]["names"]
    if names != info["features"]["observation.state"]["names"]:
        raise SystemExit("Error: action and observation.state have different joints.")
    left = [i for i, name in enumerate(names) if name.startswith("left_")]
    right = [i for i, name in enumerate(names) if name.startswith("right_")]
    if not left or not right:
        raise SystemExit("Error: not a two-arm dataset (no left_/right_ joints).")

    files = sorted((root / "data").glob("**/*.parquet"))
    if not files:
        raise SystemExit(f"Error: no recorded episodes in {root}")
    columns = ["episode_index", "frame_index", "observation.state", "action"]
    frames = pd.concat([pd.read_parquet(f, columns=columns) for f in files])
    fps = info["fps"]

    episodes, errors = [], []
    for episode, group in frames.groupby("episode_index"):
        group = group.sort_values("frame_index")
        state = np.stack(group["observation.state"])
        action = np.stack(group["action"])
        codes = classify(
            is_moving(state[:, left], fps, threshold), is_moving(state[:, right], fps, threshold)
        )
        episodes.append({"episode": int(episode), "seconds": len(codes) / fps, "codes": codes})
        errors.append(np.abs(action - state))
    return episodes, np.concatenate(errors), names, fps


def shares(codes: np.ndarray) -> np.ndarray:
    return np.bincount(codes, minlength=4) / len(codes)


def print_report(episodes: list[dict], errors: np.ndarray, names: list[str]) -> None:
    print("| Episode | Length | " + " | ".join(LABELS) + " |")
    print("|---|" + "---:|" * 5)
    for e in episodes:
        cells = " | ".join(f"{s:.0%}" for s in shares(e["codes"]))
        print(f"| {e['episode'] + 1} | {e['seconds']:.0f} s | {cells} |")
    everything = np.concatenate([e["codes"] for e in episodes])
    total = " | ".join(f"{s:.0%}" for s in shares(everything))
    print(f"| All | {sum(e['seconds'] for e in episodes):.0f} s | {total} |")

    print("\nMean gap between leader command and follower position (degrees; gripper 0-100):\n")
    print("| Joint | Left | Right |\n|---|---:|---:|")
    mean = dict(zip(names, errors.mean(axis=0), strict=True))
    for name in names:
        if name.startswith("left_"):
            joint = name.removeprefix("left_")
            label = joint.removesuffix(".pos").replace("_", " ")
            print(f"| {label} | {mean[name]:.1f} | {mean['right_' + joint]:.1f} |")


def write_svg(episodes: list[dict], fps: float, path: Path) -> None:
    left, top, width, row, bar = 90, 92, 760, 32, 18
    longest = max(e["seconds"] for e in episodes)
    scale = width / longest
    bottom = top + row * len(episodes)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 {bottom + 48}" '
        'font-family="system-ui, sans-serif" font-size="13" fill="#666666">',
        "<title>Which arm is moving during each episode</title>",
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="16" y="30" font-size="17" font-weight="600" fill="#191919">'
        "Which arm is moving during each episode</text>",
    ]
    for i, (label, color) in enumerate(zip(LABELS, COLORS, strict=True)):
        x = left + i * 150
        out.append(f'<rect x="{x}" y="50" width="12" height="12" rx="2" fill="{color}"/>')
        out.append(f'<text x="{x + 18}" y="61">{label}</text>')
    step = 10 if longest > 20 else 5
    for tick in range(0, int(longest) + 1, step):
        x = left + tick * scale
        out.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top - 6}" y2="{bottom}" stroke="#efefef"/>')
        out.append(f'<text x="{x:.1f}" y="{bottom + 18}" text-anchor="middle">{tick}</text>')
    out.append(f'<text x="{left + width / 2}" y="{bottom + 38}" text-anchor="middle">Seconds</text>')
    for i, e in enumerate(episodes):
        y = top + i * row
        codes = e["codes"]
        out.append(f'<text x="{left - 10}" y="{y + 14}" text-anchor="end">Episode {e["episode"] + 1}</text>')
        edges = [0, *(np.flatnonzero(np.diff(codes)) + 1), len(codes)]
        for start, end in zip(edges[:-1], edges[1:], strict=True):
            x, w = left + start / fps * scale, (end - start) / fps * scale
            out.append(
                f'<rect x="{x:.2f}" y="{y}" width="{w:.2f}" height="{bar}" fill="{COLORS[codes[start]]}"/>'
            )
    out.append("</svg>\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dataset", type=Path, help="local dataset folder")
    parser.add_argument("--threshold", type=float, default=5.0, help="moving above this speed, degrees/s")
    parser.add_argument("--svg", type=Path, help="also write the timeline chart here")
    args = parser.parse_args()
    if not (args.dataset / "meta/info.json").is_file():
        raise SystemExit(f"Error: {args.dataset} is not a LeRobot dataset folder")
    episodes, errors, names, fps = analyze(args.dataset, args.threshold)
    print_report(episodes, errors, names)
    if args.svg:
        write_svg(episodes, fps, args.svg)


if __name__ == "__main__":
    main()
