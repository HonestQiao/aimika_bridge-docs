"""OLED 逐帧播放演示（第 9 篇·play_frames）

对应文章：第 9 篇 OLED 的 Bad Apple 小节里"直接调用 play_frames"段
运行（在文章根目录执行）：
    python code/09_oled_frames.py                 # 造 4 帧移动白点，高速推帧
    python code/09_oled_frames.py --baud 115200   # 想用默认波特率时显式指定
"""
from __future__ import annotations

import argparse
from aimika_bridge import play_frames
from aimika_bridge.render import pack
from PIL import Image, ImageDraw


def main() -> None:
    p = argparse.ArgumentParser(description="OLED 逐帧播放：移动白点演示")
    p.add_argument("--baud", type=int, default=460800, help="播放波特率，默认 460800")
    args = p.parse_args()

    # 造帧：一个从左到右移动的白点，每帧转成 128×64 单色、再 pack 成 1024 字节
    frames = []
    for x in range(0, 128, 40):
        img = Image.new("L", (128, 64), 0)
        ImageDraw.Draw(img).ellipse((x, 24, x + 16, 40), fill=255)
        frames.append(pack(img.point(lambda v: 255 if v >= 100 else 0).tobytes()))

    print(f"推送 {len(frames)} 帧，波特率 {args.baud}")
    seconds = play_frames(frames, baud=args.baud)
    print(f"完成：用时 {seconds:.2f} 秒，已切回 115200")


if __name__ == "__main__":
    main()
