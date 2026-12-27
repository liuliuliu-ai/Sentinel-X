"""Build a restrained original score and join the two Sentinel-X showcase clips."""
from __future__ import annotations

import math
import shutil
import subprocess
import sys
import wave
import zipfile
from pathlib import Path

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "logs" / "film-tools"))
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "比赛提交包_Sentinel-X"
OUT = ROOT / "交付"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
DURATION = 74.4
RATE = 48_000


def write_original_ambience(path: Path) -> None:
    """Create a slow, non-melodic cinematic pad from synthesized partials."""
    frames = int(DURATION * RATE)
    time = np.arange(frames, dtype=np.float64) / RATE
    result = np.zeros(frames, dtype=np.float64)
    # Slowly shifting, widely spaced chord tones and quiet upper harmonics.
    chords = ((36.71, 55.00, 73.42, 110.00), (46.25, 58.27, 69.30, 92.50),
              (43.65, 55.00, 65.41, 87.31), (32.70, 49.00, 65.41, 98.00))
    segment = DURATION / len(chords)
    for index, chord in enumerate(chords):
        start = max(0, int((index * segment - 1.2) * RATE))
        end = min(frames, int(((index + 1) * segment + 1.2) * RATE))
        local = time[start:end]
        fade_in = np.clip((local - index * segment + 1.2) / 2.4, 0, 1)
        fade_out = np.clip(((index + 1) * segment + 1.2 - local) / 2.4, 0, 1)
        env = np.minimum(fade_in, fade_out)
        pad = np.zeros(len(local), dtype=np.float64)
        for tone_index, hz in enumerate(chord):
            slow = 0.78 + 0.22 * np.sin(2 * np.pi * (0.018 + tone_index * 0.004) * local
                                          + index * 0.83)
            pad += np.sin(2 * np.pi * hz * local + tone_index * 0.31) * slow
            pad += 0.21 * np.sin(2 * np.pi * hz * 2.003 * local + tone_index) * slow
        result[start:end] += pad * env * 0.017
    # A slow breath of filtered-feeling deterministic sine texture, with no beat or hook.
    result += 0.004 * np.sin(2 * np.pi * 0.13 * time) * np.sin(2 * np.pi * 164.81 * time)
    fade = np.minimum(np.clip(time / 2.0, 0, 1), np.clip((DURATION - time) / 2.2, 0, 1))
    result *= fade
    result = np.clip(result, -0.92, 0.92)
    stereo = (result * 32767).astype("<i2")
    interleaved = np.column_stack((stereo, stereo)).ravel()
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(interleaved.tobytes())


def run() -> None:
    first = PACKAGE / "作品视频" / "宣传片_签字以后.mp4"
    second = PACKAGE / "作品视频" / "网页实操演示_新版含字幕.mp4"
    if not first.is_file() or not second.is_file():
        raise FileNotFoundError("The two requested showcase clips are missing from the package")
    OUT.mkdir(exist_ok=True)
    score = OUT / "sentinel_x_original_ambient.wav"
    final = OUT / "Sentinel-X_宣传片与网页实操演示_配乐合辑.mp4"
    write_original_ambience(score)
    # 0.6 s dissolves soften the transition from concept film to the live UI walkthrough.
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(first), "-i", str(second),
           "-i", str(score), "-filter_complex",
           "[0:v]fps=24,scale=1280:720:flags=lanczos,setsar=1,format=yuv420p,settb=AVTB[v0];"
           "[1:v]fps=24,scale=1280:720:flags=lanczos,setsar=1,format=yuv420p,settb=AVTB[v1];"
           "[v0][v1]xfade=transition=fade:duration=0.6:offset=37.4,format=yuv420p[v];"
           "[2:a]atrim=0:74.4,afade=t=in:st=0:d=1.8,afade=t=out:st=72.2:d=2.2,"
           "volume=2.8,alimiter=limit=0.88[a]",
           "-map", "[v]", "-map", "[a]", "-t", "74.4", "-c:v", "libx264", "-preset", "medium",
           "-crf", "19", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
           str(final)]
    subprocess.run(cmd, check=True)
    shutil.copy2(final, PACKAGE / "作品视频" / final.name)
    build_source_bundle()
    print(final)
    # Keep the editable music master with the project handoff, outside the judging ZIP.
    print(f"Original music master: {score}")


def build_source_bundle() -> None:
    """Include the reproducible source and design artifacts while omitting caches."""
    source = PACKAGE / "源码与设计资料"
    source.mkdir(exist_ok=True)
    file_map = {
        "README.md": "README.md",
        "pyproject.toml": "pyproject.toml",
        ".env.example": ".env.example",
        "protocol/messages.yaml": "protocol/messages.yaml",
        "tests/acceptance_matrix.csv": "tests/acceptance_matrix.csv",
        "software/edge/README.md": "software/edge/README.md",
    }
    for relative in ("docs/00_开发环境.md", "docs/01_智哨_Sentinel-X_完整设计方案.md",
                     "docs/02_创新点与答辩策略.md", "docs/03_接口与通信协议.md",
                     "docs/06_软硬件协同详细设计.md", "hardware/BOM.csv"):
        file_map[relative] = relative
    for directory in ("firmware/include", "firmware/src", "hardware/design", "software/edge/src",
                      "software/edge/tests"):
        for path in (ROOT / directory).rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts and ".pytest_cache" not in path.parts:
                file_map[str(path.relative_to(ROOT)).replace("\\", "/")] = str(
                    path.relative_to(ROOT)).replace("\\", "/")
    file_map["firmware/platformio.ini"] = "firmware/platformio.ini"
    for package_path, project_path in file_map.items():
        destination = source / package_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / project_path, destination)
    archive = OUT / "Sentinel-X_比赛提交包.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=7) as zipped:
        for path in sorted(PACKAGE.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                zipped.write(path, path.relative_to(PACKAGE.parent))
    print(f"Submission archive: {archive} ({archive.stat().st_size / 1_000_000:.1f} MB)")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--archive-only":
        build_source_bundle()
    else:
        run()
