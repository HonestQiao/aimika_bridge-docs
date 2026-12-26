"""编码器

对应文章：第 17 篇 编码器
运行：
    python 17_encoder.py --sim                 # 模拟器，不碰硬件
    python 17_encoder.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="编码器")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        # 编码器仅在 J6 模式可用：
        #   SW2 拨下位 → 按住 RA7 开机记住 ENC（按住 AN2 开机可切回 UART） → 显式 --port /dev/cu.SLAB_USBtoUART
        # SDK 未封装编码器读数，用 raw 命令：ENC 读累计步数，ENC R 读并清零
        line = b.board.command("ENC")
        print("ENC:", line)
        print("先 ENC R 清零，再转一格看符号即可标定方向")
        # 顺带上屏（J6 模式真板）：显示累计步数
        steps = int(line.split()[-1])
        b.oled.clear().text(f"ENC {steps}", 0, 24, 16).show()
        print("已显示到 OLED")

if __name__ == "__main__":
    main()
