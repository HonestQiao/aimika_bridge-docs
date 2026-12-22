"""板载时钟 RTC

对应文章：第 14 篇 RTC
运行：
    python 14_rtc.py --sim                 # 模拟器，不碰硬件
    python 14_rtc.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="板载时钟 RTC")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        now = b.rtc.now()
        print("当前时间:", now)
        # 顺带上屏
        b.oled.clear().text(now.strftime("%H:%M:%S"), 20, 24, 24).show()
        print("已显示到 OLED")
        # 按电脑时间对时（首次使用建议执行一次）
        # print("对时结果:", b.rtc.set())

if __name__ == "__main__":
    main()
