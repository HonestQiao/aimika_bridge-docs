"""发声：蜂鸣器与扬声器

对应文章：第 7 篇 发声
运行：
    python 07_sound.py --sim                 # 模拟器，不碰硬件
    python 07_sound.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="发声：蜂鸣器与扬声器")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        print("蜂鸣器：三个音")
        for hz in (523, 659, 784):
            b.buzzer.tone(hz, 200)
            time.sleep(0.25)
        print("扬声器：音阶")
        for hz in (523, 587, 659, 698, 784):
            b.speaker.tone(hz, 150)
            time.sleep(0.18)
        print("播放《小星星》")
        b.speaker.play("小星星", wait=True)
        print("完成")

if __name__ == "__main__":
    main()
