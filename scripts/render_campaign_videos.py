from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np


def read_image(path: Path) -> np.ndarray | None:
    raw = np.fromfile(path, dtype=np.uint8)
    return cv2.imdecode(raw, cv2.IMREAD_COLOR) if raw.size else None


def find_edge() -> Path:
    roots = [
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")),
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")),
    ]
    for root in roots:
        candidate = root / "Microsoft/Edge/Application/msedge.exe"
        if candidate.is_file():
            return candidate
    raise RuntimeError("Microsoft Edge is required to render the video frames")


def capture(
    browser: Path,
    page: Path,
    params: str,
    target: Path,
    profile: Path,
    size: tuple[int, int],
) -> np.ndarray:
    width, height = size
    url = f"file:///{page.resolve().as_posix()}?{params}"
    result = subprocess.run(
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
            f"--window-size={width},{height}",
            f"--user-data-dir={profile}",
            f"--screenshot={target}",
            url,
        ],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=35,
    )
    image = read_image(target)
    if result.returncode != 0 or image is None:
        raise RuntimeError(f"Edge could not render {params}: {result.stderr}")
    if image.shape[1] != width or image.shape[0] != height:
        raise RuntimeError(
            f"Unexpected screenshot size for {params}: {image.shape[1]}x{image.shape[0]}"
        )
    return image


def write_video(
    images: list[np.ndarray],
    output: Path,
    size: tuple[int, int],
    seconds_per_scene: float,
    fps: int = 24,
    fade_frames: int = 10,
) -> None:
    width, height = size
    output.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(
        str(output), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height)
    )
    if not writer.isOpened():
        raise RuntimeError(f"Could not open video output {output}")
    hold_frames = int(seconds_per_scene * fps)
    try:
        for index, image in enumerate(images):
            for _ in range(hold_frames):
                writer.write(image)
            if index < len(images) - 1:
                following = images[index + 1]
                for frame in range(fade_frames):
                    alpha = (frame + 1) / (fade_frames + 1)
                    writer.write(
                        cv2.addWeighted(image, 1.0 - alpha, following, alpha, 0)
                    )
    finally:
        writer.release()
    capture_check = cv2.VideoCapture(str(output))
    if not capture_check.isOpened():
        raise RuntimeError(f"Generated video cannot be reopened: {output}")
    frame_count = int(capture_check.get(cv2.CAP_PROP_FRAME_COUNT))
    actual_width = int(capture_check.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(capture_check.get(cv2.CAP_PROP_FRAME_HEIGHT))
    capture_check.release()
    if (actual_width, actual_height) != size or frame_count < fps * 20:
        raise RuntimeError(
            f"Video validation failed for {output}: "
            f"{actual_width}x{actual_height}, {frame_count} frames"
        )
    print(
        f"Rendered {output.name}: {width}x{height}, "
        f"{frame_count / fps:.1f}s, {fps}fps"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render the original Sentinel-X campaign and subtitled UI walkthrough"
    )
    parser.add_argument("--output-dir", type=Path, default=Path("交付"))
    parser.add_argument(
        "--frame-dir", type=Path, default=Path("交付/.campaign-video-frames")
    )
    args = parser.parse_args()
    output_dir = args.output_dir.resolve()
    frame_dir = args.frame_dir.resolve()
    workspace = Path.cwd().resolve()
    if workspace not in frame_dir.parents:
        raise RuntimeError("Temporary frame directory must stay within the workspace")
    frame_dir.mkdir(parents=True, exist_ok=True)
    browser = find_edge()

    promo_page = (output_dir / "宣传片画面.html").resolve()
    ui_page = (output_dir / "模拟操作界面.html").resolve()
    promo_profile = frame_dir / "promo-edge-profile"
    operation_profile = frame_dir / "operation-edge-profile"

    promo_images = [
        capture(
            browser,
            promo_page,
            f"shot={index}",
            frame_dir / f"promo-{index:02d}.png",
            promo_profile,
            (720, 1280),
        )
        for index in range(13)
    ]
    operation_images = [
        capture(
            browser,
            ui_page,
            f"tour={index}",
            frame_dir / f"operation-{index:02d}.png",
            operation_profile,
            (1280, 720),
        )
        for index in range(7)
    ]

    write_video(
        promo_images,
        output_dir / "宣传片_先看清再行动.mp4",
        (720, 1280),
        seconds_per_scene=3.0,
    )
    write_video(
        operation_images,
        output_dir / "网页实操演示_含字幕.mp4",
        (1280, 720),
        seconds_per_scene=4.0,
        fade_frames=0,
    )
    shutil.rmtree(frame_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
