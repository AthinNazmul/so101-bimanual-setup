#!/usr/bin/env python
"""Check ports and stream all cameras at once. Started by check_setup.sh, which passes the settings.

Three cameras can each work alone and still fail together, for example when they share USB
bandwidth. This opens them all, as recording does, and counts the frames that really arrive.
The arms are not moved.
"""

import argparse
import stat
import threading
import time
from pathlib import Path


def check_ports(ports: dict[str, str]) -> list[str]:
    problems, seen = [], {}
    for name, port in ports.items():
        path = Path(port)
        if not path.exists():
            problems.append(f"{name}: {port} does not exist")
        elif not stat.S_ISCHR(path.stat().st_mode):
            problems.append(f"{name}: {port} is not a serial device")
        else:
            device = path.resolve()
            if device in seen:
                problems.append(f"{name}: same device as {seen[device]} ({device})")
            seen.setdefault(device, name)
    return problems


def stream(camera, seconds: float, result: dict) -> None:
    """Count new frames and the longest wait between them until `seconds` have passed."""
    count, longest = 0, 0.0
    start = last = time.perf_counter()
    try:
        while time.perf_counter() - start < seconds:
            camera.async_read(timeout_ms=1000)
            now = time.perf_counter()
            longest, last, count = max(longest, now - last), now, count + 1
    except Exception as e:  # report any camera failure and let the other cameras finish
        result["error"] = f"{type(e).__name__}: {e}"
    result.update(fps=count / (time.perf_counter() - start), longest_ms=longest * 1000)


def check_cameras(cameras: dict, seconds: float, needed_fps: float) -> list[str]:
    problems, opened = [], {}
    try:
        for name, camera in cameras.items():
            try:
                camera.connect()
                opened[name] = camera
            except Exception as e:
                problems.append(f"{name}: could not open ({type(e).__name__}: {e})")
        results = {name: {} for name in opened}
        threads = [
            threading.Thread(target=stream, args=(camera, seconds, results[name]))
            for name, camera in opened.items()
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    finally:
        for camera in opened.values():
            camera.disconnect()

    for name, r in results.items():
        print(f"  {name:12} {r['fps']:5.1f} FPS, longest gap {r['longest_ms']:.0f} ms")
        if "error" in r:
            problems.append(f"{name}: stopped while streaming ({r['error']})")
        elif r["fps"] < 0.95 * needed_fps:
            problems.append(f"{name}: {r['fps']:.1f} FPS is too slow for a {needed_fps:g} FPS dataset")
    return problems


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", action="append", default=[], metavar="NAME=PATH")
    parser.add_argument("--camera", action="append", default=[], metavar="NAME=SERIAL")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--dataset-fps", type=float, default=25)
    parser.add_argument("--seconds", type=float, default=30)
    args = parser.parse_args()

    problems = check_ports(dict(p.split("=", 1) for p in args.port))
    print(f"Ports: {len(args.port)} checked")
    if args.camera:
        from lerobot.cameras.realsense import RealSenseCamera, RealSenseCameraConfig

        cameras = {}
        for item in args.camera:
            name, serial = item.split("=", 1)
            cameras[name] = RealSenseCamera(
                RealSenseCameraConfig(serial, fps=args.fps, width=args.width, height=args.height)
            )
        print(f"Cameras: streaming {len(cameras)} together for {args.seconds:g} s")
        problems += check_cameras(cameras, args.seconds, args.dataset_fps)

    if problems:
        print("\nProblems:\n" + "\n".join(f"  - {p}" for p in problems))
        raise SystemExit(1)
    print("\nAll checks passed.")


if __name__ == "__main__":
    main()
