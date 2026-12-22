"""按键读取

对应文章：第 6 篇 按键读取
运行：
    python 06_buttons.py --sim                 # 模拟器，不碰硬件
    python 06_buttons.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="按键读取")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        print("当前按键:", b.buttons.state())
        print("按下任意键（5 秒内）...")
        key = b.buttons.wait(timeout=5.0)
        print("按下的键:", key)
        print("最近事件:", b.buttons.events())

if __name__ == "__main__":
    main()
