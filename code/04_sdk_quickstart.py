"""Python SDK 快速上手

对应文章：第 4 篇 Python SDK 快速上手
运行：
    python 04_sdk_quickstart.py --sim                 # 模拟器，不碰硬件
    python 04_sdk_quickstart.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="Python SDK 快速上手")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        # 门面一览：所有功能都从 b 出发
        print("板子信息:", b.info)
        print("温度: %.2f °C, 湿度: %.1f %%RH" % (b.temperature(), b.humidity()))
        b.oled.clear().text("Hello AI米卡", 0, 24, 16).show()
        print("已显示到 OLED")

if __name__ == "__main__":
    main()
