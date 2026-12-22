"""温湿度 SHT40

对应文章：第 10 篇 温湿度 SHT40
运行：
    python 10_temp_humidity.py --sim                 # 模拟器，不碰硬件
    python 10_temp_humidity.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="温湿度 SHT40")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        t, h = b.sht40.read()
        print(f"温度：{t:.2f} °C")
        print(f"湿度：{h:.1f} %RH")
        # 顺带上屏
        b.oled.clear().text(f"Temp: {t:.1f} C", 0, 8, 16) \
         .text(f"Humi: {h:.0f} %", 0, 36, 16).show()
        print("已显示到 OLED")

if __name__ == "__main__":
    main()
