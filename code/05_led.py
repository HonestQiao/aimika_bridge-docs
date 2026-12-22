"""LED 控制

对应文章：第 5 篇 LED 控制
运行：
    python 05_led.py --sim                 # 模拟器，不碰硬件
    python 05_led.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="LED 控制")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        print("LED：亮 → 半亮 → 灭 → 闪烁")
        b.led.on();        time.sleep(0.4)
        b.led.level(0.5);  time.sleep(0.4)
        b.led.off();       time.sleep(0.4)
        b.led.blink(500);  time.sleep(2.0)
        b.led.off()
        print("完成")

if __name__ == "__main__":
    main()
