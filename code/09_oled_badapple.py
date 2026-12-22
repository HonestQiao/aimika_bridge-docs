"""第 9 篇 OLED 显示：在 128×64 OLED 上播放 Bad Apple 风格剪影动画。

对应文章：article/ 第 9 篇（OLED 显示：文字、图形与 Bad Apple 动画）

两种素材来源：
  1. 本地视频（任意格式）：--video /路径/badapple.mp4，用 ffmpeg 抽帧、缩放到 128×64、二值化。
     Bad Apple 原版可从 https://github.com/bad-apple-lab/Bad-Apple/blob/main/badapple.mp4 下载。
  2. 没有视频时：用内置的程序化剪影动画（旋转的苹果），离线可复现。

用法：
    python3 code/09_oled_badapple.py --sim                       # 模拟器，把首帧存成 PNG 预览
    python3 code/09_oled_badapple.py --sim --preview             # 模拟器，导出若干帧为 GIF 预览
    python3 code/09_oled_badapple.py --video badapple.mp4        # 真板，默认 460800 高速播放
    python3 code/09_oled_badapple.py                             # 真板，内置动画
    python3 code/09_oled_badapple.py --baud 115200               # 想用默认波特率时显式指定

说明：
    - 真板播放走 aimika_bridge.playback 的独立高速通道，默认 460800（约 14fps）。
      这条通道与常规连接/协议层隔离，播完自动切回 115200，不会滞留高速率。
    - 115200 约 7fps，460800 约 14fps，剪影动画降到这个帧率仍可辨认。
    - 纯视觉演示，不发声、不震动。
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from aimika_bridge import Aimika_bridge
from aimika_bridge.consts import OLED_HEIGHT, OLED_WIDTH
from aimika_bridge.render import pack, unpack
from aimika_bridge.playback import play_frames
from PIL import Image, ImageDraw

W, H = OLED_WIDTH, OLED_HEIGHT  # 128, 64


def apple_frame(t: float) -> Image.Image:
    """程序化剪影：一个旋转+缩放的苹果轮廓，Bad Apple 风格（黑底白形）。"""
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    phase = t * 2 * math.pi
    cy = H / 2 + 10 * math.sin(phase * 0.5)
    r = 20 + 4 * math.sin(phase)
    cx = W / 2
    d.ellipse((cx - r, cy - r * 0.8, cx + r * 0.1, cy + r), fill=255)
    d.ellipse((cx - r * 0.1, cy - r * 0.8, cx + r, cy + r), fill=255)
    lean = 8 * math.sin(phase)
    d.line((cx, cy - r * 0.7, cx + lean, cy - r * 1.4), fill=255, width=3)
    lx, ly = cx + lean, cy - r * 1.3
    d.ellipse((lx, ly - 5, lx + 14, ly + 3), fill=255)
    return img


def video_frames(video: str, fps: int):
    """用 ffmpeg 把视频抽帧为 128×64 灰度图序列（生成器）。"""
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "f%06d.png")
        cmd = ["ffmpeg", "-v", "error", "-i", video,
               "-vf", f"fps={fps},scale={W}:{H}:flags=area,format=gray", out, "-y"]
        subprocess.run(cmd, check=True)
        for name in sorted(Path(td).glob("f*.png")):
            yield Image.open(name).convert("L")
            name.unlink()


def image_to_frame(img: Image.Image, threshold: int = 100) -> bytes:
    if img.size != (W, H):
        img = img.resize((W, H), Image.LANCZOS)
    return pack(img.point(lambda v: 255 if v >= threshold else 0).tobytes())


def build_frames(args) -> list[bytes]:
    if args.video:
        return [image_to_frame(im, args.threshold) for im in video_frames(args.video, args.fps)]
    n = args.loops * 24
    return [image_to_frame(apple_frame(i / 24)) for i in range(n)]


def save_preview(frames: list[bytes], args) -> None:
    imgs = [Image.frombytes("L", (W, H), unpack(f)) for f in frames[::3]]
    if args.preview:
        imgs[0].save(args.out, save_all=True, append_images=imgs[1:], duration=80, loop=0)
        print(f"预览 GIF：{args.out}（{len(imgs)} 帧）", flush=True)
    else:
        png = args.out.replace(".gif", ".png")
        imgs[0].save(png)
        print(f"首帧：{png}", flush=True)


def main() -> int:
    p = argparse.ArgumentParser(description="OLED 播放 Bad Apple 风格剪影动画")
    p.add_argument("--video", help="本地视频文件；不给则用内置程序化动画")
    p.add_argument("--port", help="串口；不填则自动发现")
    p.add_argument("--sim", action="store_true", help="模拟器模式，只导出预览")
    p.add_argument("--baud", type=int, default=460800, help="播放波特率，默认 460800（可设 115200）")
    p.add_argument("--fps", type=int, default=12, help="抽帧帧率（视频源用）")
    p.add_argument("--loops", type=int, default=2, help="内置动画循环数")
    p.add_argument("--delay", type=float, default=0.0, help="每帧额外延时秒")
    p.add_argument("--threshold", type=int, default=100, help="二值化阈值")
    p.add_argument("--preview", action="store_true", help="--sim 下导出 GIF 预览")
    p.add_argument("--out", default="bad_apple_preview.gif", help="预览路径")
    args = p.parse_args()

    frames = build_frames(args)
    print(f"生成 {len(frames)} 帧（{W}×{H}）", flush=True)

    if args.sim:
        save_preview(frames, args)
        return 0

    def prog(n: int, total: int) -> None:
        if n % 24 == 0:
            print(f"  已播放 {n}/{total} 帧", flush=True)

    elapsed = play_frames(frames, port=args.port, baud=args.baud,
                          on_frame=prog, delay=args.delay)
    print(f"播放完成：{len(frames)} 帧 / {elapsed:.1f}s = {len(frames)/elapsed:.1f} fps", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
