"""Render a subtitled UI walkthrough and an original Sentinel-X campaign film."""
from __future__ import annotations

import math
import json
import shutil
import subprocess
import sys
from bisect import bisect_left
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "交付"
CACHE = ROOT / "logs/night-shift"
TOOLS = ROOT / "logs/film-tools"
sys.path.insert(0, str(TOOLS))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import imageio_ffmpeg  # noqa: E402

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FONT_CN = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def ffmpeg_encode(pattern: Path, output: Path, fps: int, size: tuple[int, int]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(pattern),
           "-vf", f"scale={size[0]}:{size[1]}:flags=lanczos,format=yuv420p", "-c:v", "libx264",
           "-preset", "medium", "-crf", "18", "-movflags", "+faststart", str(output)]
    subprocess.run(cmd, check=True)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> str:
    lines: list[str] = []
    current = ""
    for ch in text:
        trial = current + ch
        if draw.textbbox((0, 0), trial, font=fnt)[2] <= max_width:
            current = trial
        else:
            lines.append(current)
            current = ch
    if current:
        lines.append(current)
    return "\n".join(lines)


def render_demo() -> Path:
    source_frames = sorted(CACHE.glob("ui*.jpg"))
    timeline = json.loads((CACHE / "timeline.json").read_text(encoding="utf-8"))
    if len(source_frames) < 400 or len(source_frames) != len(timeline):
        raise RuntimeError("The captured UI frame sequence is incomplete")
    dest = ROOT / "logs/night-shift-subtitled"
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    promo_frames = sorted((ROOT / "logs/promo-new").glob("frame*.jpg"))
    if len(promo_frames) != 38 * 24:
        raise RuntimeError("The matching cinematic intro and outro frames are missing")
    subtitles = [
        (0, 3, "先看系统总览，确认 STM32 控制板、AI 端和 CAN-FD 通信在线。"),
        (3, 7, "屏幕火焰只有视觉线索。热和环境证据偏弱，系统先进入 SUSPECT。"),
        (7, 11, "MCU 校验状态、心跳、命令有效期和互锁，通过后才允许主动复核。"),
        (11, 15, "视觉、热异常和烟雾趋势持续一致，状态升级为 ALARM。"),
        (15, 19, "高风险条件持续满足，进入 EMERGENCY。这里展示的是仿真输出请求。"),
        (19, 23, "AI 心跳超时后进入 DEGRADED。旧建议失效，MCU 保留本地安全监督。"),
        (23, 27, "安全链路说明：AI 提交建议，MCU 校验时效与互锁，急停硬件优先。"),
        (27, 32, "连续心跳恢复并重新同步后回到 NORMAL。断连前的旧动作不会重放。"),
    ]
    small = font(FONT_CN, 20)
    title = font(FONT_BOLD, 16)
    # Two seconds of cinematic opening, followed by the complete 32-second
    # recorded UI tour and a three-second branded close.
    out_idx = 0
    for src in promo_frames[:48]:
        Image.open(src).convert("RGB").save(dest / f"frame{out_idx:04}.jpg", quality=92)
        out_idx += 1
    for idx in range(32 * 24):
        t = idx / 24
        j = bisect_left(timeline, t)
        if j >= len(timeline):
            j = len(timeline) - 1
        elif j and abs(timeline[j-1]-t) < abs(timeline[j]-t):
            j -= 1
        image = Image.open(source_frames[j]).convert("RGB")
        if image.size != (1914, 1079):
            image = image.resize((1914, 1079), Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(image, "RGBA")
        # Lower-third caption with enough contrast for every dashboard state.
        draw.rectangle((0, 925, 1914, 1079), fill=(3, 9, 16, 205))
        active = next((x for x in subtitles if x[0] <= t < x[1]), subtitles[-1])
        caption = wrap(draw, active[2], small, 1670)
        draw.rectangle((92, 958, 99, 1031), fill=(99, 217, 232, 255))
        draw.text((124, 946), "网页实操 · SENTINEL-X", font=title, fill=(119, 226, 236, 255))
        draw.multiline_text((124, 977), caption, font=small, fill=(240, 246, 250, 255), spacing=7)
        draw.text((1660, 1010), "仿真数据 · 非实物测量", font=font(FONT_CN, 15), fill=(244, 196, 106, 255))
        image.save(dest / f"frame{out_idx:04}.jpg", quality=94, subsampling=0)
        out_idx += 1
    for src in promo_frames[-72:]:
        Image.open(src).convert("RGB").save(dest / f"frame{out_idx:04}.jpg", quality=92)
        out_idx += 1
    output = OUT / "网页实操演示_新版含字幕.mp4"
    ffmpeg_encode(dest / "frame%04d.jpg", output, 24, (1280, 720))
    return output


def gradient(size: tuple[int, int], top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    w, h = size
    y = np.linspace(0, 1, h)[:, None, None]
    arr = np.empty((h, w, 3), dtype=np.uint8)
    vals = np.array(top) * (1-y) + np.array(bottom) * y
    arr[:] = vals
    return Image.fromarray(arr, "RGB")


def render_promo() -> Path:
    dest = ROOT / "logs/promo-new"
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    W, H, FPS, seconds = 960, 540, 24, 38
    bold = font(FONT_BOLD, 38)
    body = font(FONT_CN, 23)
    mono = font(FONT_MONO, 13)
    scenes = [
        (0, 4, "凌晨。灯还亮着。", "但值班的人，已经很累了。", "NIGHT SHIFT"),
        (4, 8, "“系统显示正常。”", "这两个字，能管到几点？", "STATUS: NORMAL"),
        (8, 12, "危险，很少敲门。", "它可能只是比昨天热了一点。", "EARLY SIGNAL"),
        (12, 16, "看见红光？", "热异常呢？", "CHECK THE EVIDENCE"),
        (16, 20, "一条线索，不是结论。", "先复核，再决定。", "SUSPECT → VERIFY"),
        (20, 24, "视觉 · 热 · 环境", "证据持续一致，才升级告警。", "MULTI-MODAL FUSION"),
        (24, 29, "AI 提议。MCU 把关。", "状态 / 心跳 / 时效 / 互锁。", "EDGE AI × MCU"),
        (29, 33, "AI 断连。", "建议过期，本地安全仍在。", "DEGRADED · SAFE"),
        (33, 38, "Sentinel-X 智哨", "先看清，再行动。", "SENSE · VERIFY · PROTECT"),
    ]
    rng = np.random.default_rng(314159)
    particles = [(float(rng.uniform(0,W)), float(rng.uniform(60,H)),
                  float(rng.uniform(3,15)), float(rng.uniform(12,65)),
                  int(rng.uniform(55,190))) for _ in range(125)]
    skyline = []
    for _ in range(66):
        skyline.append((int(rng.integers(-30,W+30)), int(rng.integers(70,260)),
                        int(rng.integers(18,65)), int(rng.integers(40,145))))
    streak_seeds = [(float(rng.uniform(0,W)), float(rng.uniform(0,2*math.pi)),
                     float(rng.uniform(.5,2.1))) for _ in range(25)]
    for idx in range(seconds * FPS):
        t = idx / FPS
        scene = next((s for s in scenes if s[0] <= t < s[1]), scenes[-1])
        st, en, line1, line2, keyword = scene
        p = (t-st)/(en-st)
        p = max(0, min(1, p))
        fade = min(1, p/.12, (1-p)/.12 if en < seconds else 1)
        alpha = int(255*max(0,fade))
        image = gradient((W,H), (2,7,17), (5,21,41)).convert("RGBA")
        draw = ImageDraw.Draw(image, "RGBA")
        # Layered skyline made from original shapes, with a slow lateral camera drift.
        horizon = 316
        drift = int(t*13) % W
        draw.rectangle((0,horizon,W,H), fill=(4,12,25,255))
        for layer, opacity in [(0,75),(1,130)]:
            xshift = (drift*(layer+1))%W
            for bx, bh, bw, _ in skyline:
                x = (bx-xshift) % (W+bw)-bw//2
                top = horizon-bh*(.56 if layer==0 else 1)
                color=(6+layer*2,18+layer*5,35+layer*8,opacity)
                draw.rectangle((x,top,x+bw, horizon+10), fill=color)
                if layer:
                    for wy in range(int(top+8),horizon-3,13):
                        for wx in range(int(x+5),int(x+bw-3),12):
                            if (wx*3+wy*5+int(t*4))%7<2:
                                c=(44,165,215,int(35+90*(.5+.5*math.sin(t*2+wx))))
                                draw.rectangle((wx,wy,wx+2,wy+3),fill=c)
        # Perspective circuit lanes pull the eye into the lit center.
        vx,vy=W//2,horizon-30
        for edge in range(-5,6):
            xb=vx+edge*180
            c=(40,139,190,42 if edge else 90)
            draw.line((vx+edge*9,vy,xb,H), fill=c, width=2 if edge==0 else 1)
        shift=int((t*38)%42)
        for gy in range(1,9):
            yy=vy+int((H-vy)*(gy/9)**1.55)
            draw.line((0,yy+shift,W,yy+shift),fill=(28,102,157,30),width=1)
        # Dense drifting particles and luminous streaks create a cinematic rush.
        glow=Image.new("RGBA",(W,H),(0,0,0,0)); gd=ImageDraw.Draw(glow)
        for px,py,speed,phase,brightness in particles:
            x=(px+math.sin(t*.4+phase)*28)%W
            y=(py-t*speed*11)%H
            radius=1 if brightness<125 else 2
            gd.ellipse((x-radius,y-radius,x+radius,y+radius),
                       fill=(52,176,255,int(brightness*(.55+.45*math.sin(t*2+phase)))))
        for sx,phase,speed in streak_seeds:
            u=(t*speed*.38+phase/(2*math.pi))%1
            x=vx+(sx-vx)*u
            y=vy+(H-vy)*u
            length=24+100*u
            dx=(sx-vx)*.12
            gd.line((x-dx,y-length,x,y),fill=(76,196,255,int(50+130*u)),width=1+int(u*2))
        # A cyan focal flare breathes in the middle of the city.
        pulse=.42+.24*math.sin(t*2.2)
        radius=int(30+18*pulse)
        gd.ellipse((vx-radius,vy-radius,vx+radius,vy+radius),
                   fill=(30,166,242,int(22+22*pulse)))
        glow=glow.filter(ImageFilter.GaussianBlur(11))
        image=Image.alpha_composite(image,glow)
        draw=ImageDraw.Draw(image,"RGBA")
        draw.line((0,72,W,72),fill=(77,169,211,58),width=1)
        draw.text((48,38),"SENTINEL-X  /  FIELD SAFETY NETWORK",font=mono,fill=(139,200,222,205))
        draw.text((W-154,38),"LIVE · SIM",font=mono,fill=(240,194,112,215))
        # The point light follows the investigation, becoming a sensor mark at the end.
        q=math.sin(t*.45)
        cx=int(vx+180*q); cy=int(vy+22*math.cos(t*.65))
        draw.ellipse((cx-8,cy-8,cx+8,cy+8),fill=(105,226,255,210))
        draw.ellipse((cx-25,cy-25,cx+25,cy+25),outline=(70,198,245,100),width=1)
        if st == 12:
            draw.arc((cx-54,cy-54,cx+54,cy+54),int(t*74)%360,int(t*74)%360+115,
                     fill=(110,221,255,220),width=2)
        # No opaque title card. Short, letter-spaced English intertitles echo the reference rhythm.
        text_alpha=alpha
        title_bbox=draw.textbbox((0,0),line1,font=bold)
        tw=title_bbox[2]-title_bbox[0]
        draw.text(((W-tw)//2,252),line1,font=bold,fill=(245,249,255,text_alpha),
                  stroke_width=1,stroke_fill=(10,47,80,int(text_alpha*.65)))
        sub_bbox=draw.textbbox((0,0),line2,font=body); sw=sub_bbox[2]-sub_bbox[0]
        draw.text(((W-sw)//2,310),line2,font=body,fill=(178,219,240,text_alpha))
        kfont=font(FONT_MONO,15)
        kw=sum(draw.textlength(ch,font=kfont)+4 for ch in keyword)-4
        cursor=(W-kw)/2
        for ch in keyword:
            draw.text((cursor,385),ch,font=kfont,fill=(108,204,240,int(text_alpha*.82)))
            cursor+=draw.textlength(ch,font=kfont)+4
        if st == 33:
            logo_alpha=int(255*min(1,(t-st)/1.3))
            draw.ellipse((vx-31,vy-31,vx+31,vy+31),outline=(108,226,250,logo_alpha),width=2)
            draw.ellipse((vx-14,vy-14,vx+14,vy+14),outline=(108,226,250,logo_alpha),width=1)
            draw.line((vx-40,vy,vx-21,vy),fill=(108,226,250,logo_alpha),width=2)
            draw.line((vx+21,vy,vx+40,vy),fill=(108,226,250,logo_alpha),width=2)
        draw.line((48,H-45,W-48,H-45),fill=(76,139,169,65),width=1)
        draw.text((48,H-33),"视觉 · 热 · 环境  /  LOCAL-FIRST",font=font(FONT_CN,13),
                  fill=(142,177,196,185))
        draw.text((W-120,H-33),"仿真演示",font=font(FONT_CN,13),fill=(240,194,112,205))
        image.convert("RGB").save(dest / f"frame{idx:04}.jpg",quality=91,subsampling=0)
    output = OUT / "宣传片_签字以后.mp4"
    ffmpeg_encode(dest / "frame%04d.jpg", output, FPS, (1280,720))
    return output


if __name__ == "__main__":
    print(render_promo())
    print(render_demo())
