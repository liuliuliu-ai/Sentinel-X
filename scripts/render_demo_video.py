from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np


def read_image(path: Path) -> np.ndarray | None:
    encoded = np.fromfile(path, dtype=np.uint8)
    if encoded.size == 0:
        return None
    return cv2.imdecode(encoded, cv2.IMREAD_COLOR)


def build_video(page: Path, output: Path, seconds_per_scene: float) -> None:
    browser_dir = Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"))
    browser = browser_dir / "Microsoft/Edge/Application/msedge.exe"
    if not browser.is_file():
        browser_dir = Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
        browser = browser_dir / "Microsoft/Edge/Application/msedge.exe"
    if not browser.is_file():
        raise RuntimeError("Microsoft Edge is required to capture the interactive HTML interface")
    output.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    fade_frames = 12
    hold_frames = max(fps, int(seconds_per_scene * fps))
    codec = cv2.VideoWriter_fourcc(*"mp4v")

    frames_dir = output.parent / ".sentinel-x-video-frames"
    frames_dir.mkdir(exist_ok=True)
    user_data = frames_dir / "edge-profile"

    def capture(name: str, query: str) -> np.ndarray | None:
        image_path = frames_dir / f"{name}.png"
        url = f"file:///{page.resolve().as_posix()}?{query}"
        completed = subprocess.run(
            [
                str(browser),
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-extensions",
                "--allow-file-access-from-files",
                "--force-device-scale-factor=1",
                "--window-size=1280,720",
                f"--user-data-dir={user_data}",
                f"--screenshot={image_path}",
                url,
            ],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        if completed.returncode != 0:
            raise RuntimeError(f"Edge could not capture {name}. {completed.stderr}")
        return read_image(image_path)

    intro: list[np.ndarray | None] = []
    for index in range(13):
        progress = index / 12
        intro.append(capture(f"intro-{index:02d}", f"intro={progress:.4f}"))
    scenes = [capture(f"scene-{scene:02d}", f"scene={scene}") for scene in range(7)]
    if any(image is None for image in intro):
        raise RuntimeError("Edge did not produce all intro animation frames")
    if any(image is None for image in scenes):
        raise RuntimeError("PowerShell did not produce all seven scene images")
    writer = cv2.VideoWriter(str(output), codec, fps, (1280, 720))
    if not writer.isOpened():
        raise RuntimeError("OpenCV could not initialize an MP4 video writer")
    try:
        for index, image in enumerate(intro):
            for _ in range(max(1, fps // 8)):
                writer.write(image)
            if index + 1 < len(intro):
                next_image = intro[index + 1]
                for frame in range(1):
                    alpha = (frame + 1) / 2
                    writer.write(cv2.addWeighted(image, 1.0 - alpha, next_image, alpha, 0))
        for frame in range(fade_frames):
            alpha = (frame + 1) / (fade_frames + 1)
            writer.write(cv2.addWeighted(intro[-1], 1.0 - alpha, scenes[0], alpha, 0))
        for index, image in enumerate(scenes):
            for _ in range(hold_frames):
                writer.write(image)
            if index + 1 < len(scenes):
                next_image = scenes[index + 1]
                for frame in range(fade_frames):
                    alpha = (frame + 1) / (fade_frames + 1)
                    transition = cv2.addWeighted(image, 1.0 - alpha, next_image, alpha, 0)
                    writer.write(transition)
    finally:
        writer.release()

    capture = cv2.VideoCapture(str(output))
    if not capture.isOpened():
        raise RuntimeError("Generated MP4 cannot be reopened for validation")
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    capture.release()
    if width != 1280 or height != 720 or frame_count < fps * 30:
        raise RuntimeError(
            f"Generated video did not pass validation: {width}x{height}, {frame_count} frames"
        )
    shutil.rmtree(frames_dir)
    print(f"Rendered {output} at {width}x{height}, {frame_count / fps:.1f} seconds, {fps} fps")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render the Sentinel-X simulated interface walkthrough"
    )
    parser.add_argument(
        "--page",
        type=Path,
        default=Path("交付/模拟操作界面.html"),
        help="Interactive HTML interface used to render the video",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("交付/模拟操作界面.mp4"),
        help="Output MP4 path",
    )
    parser.add_argument("--seconds-per-scene", type=float, default=6.0)
    args = parser.parse_args()
    build_video(args.page.resolve(), args.output.resolve(), args.seconds_per_scene)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
