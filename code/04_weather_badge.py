"""带边框的温湿度牌（第 04 篇实例）

对应文章：第 04 篇 Python SDK 快速上手的「实例：带边框的温湿度牌」
运行（在文章根目录执行）：
    python code/04_weather_badge.py --sim --once       # 没板子：模拟读数，存一张预览图后退出
    python code/04_weather_badge.py                   # 真板：默认串口自动发现，每 2 秒刷新
    python code/04_weather_badge.py --port <串口>      # 真板：显式指定串口
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def draw_badge(b, t: float, h: float) -> None:
    """先清屏，再画边框与两行读数，最后整帧送屏。"""
    d = b.oled.clear().draw
    d.rectangle((0, 0, 127, 63), outline=255)
    d.text((10, 10), f"TEMP {t:.1f}C", fill=255)
    d.text((10, 30), f"HUMI {h:.0f}%", fill=255)
    b.oled.show()


def main() -> None:
    p = argparse.ArgumentParser(description="带边框的温湿度牌")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    p.add_argument("--once", action="store_true", help="只刷新一次就退出（模拟模式下同时存预览 PNG）")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        while True:
            t, h = b.sht40.read()
            draw_badge(b, t, h)
            print(f"温度 {t:.1f} °C，湿度 {h:.0f} %RH，已刷新 OLED")
            if args.once:
                if args.sim:
                    path = b.oled.save("04_weather_badge.png")
                    print("已保存预览图:", path)
                break
            time.sleep(2)


if __name__ == "__main__":
    main()
