"""马达震动

对应文章：第 8 篇 震动
运行：
    python 08_motor.py --sim                 # 模拟器，不碰硬件
    python 08_motor.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="马达震动")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        print("马达：震动 300ms")
        b.motor.run(300)
        time.sleep(0.5)
        print("完成（到点自动停）")

if __name__ == "__main__":
    main()
