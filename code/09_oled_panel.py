"""OLED 迷你仪表盘（第 9 篇·玩点花样）

对应文章：第 9 篇 OLED 的"画一个迷你仪表盘"
运行（在文章根目录执行）：
    python code/09_oled_panel.py --sim        # 模拟器，不碰硬件，末帧存 PNG
    python code/09_oled_panel.py --port <串口> # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="OLED 迷你仪表盘：温湿度 + 进度条")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        t, h = b.sht40.read()
        d = b.oled.draw                          # Pillow ImageDraw 对象
        d.rectangle((0, 0, 127, 63), outline=255)          # 外框
        d.text((8, 8), f"TEMP {t:.1f}C", fill=255)         # 温度
        d.text((8, 24), f"HUMI {h:.0f}%", fill=255)        # 湿度
        bar = int(h / 100 * 100)                          # 湿度进度条 0-100px
        d.rectangle((8, 44, 8 + bar, 52), fill=255)       # 填充
        d.rectangle((8, 44, 108, 52), outline=255)        # 槽边框
        b.oled.show()

        if args.sim:
            path = b.oled.save("oled_panel.png")
            print("预览已存:", path)
        print(f"完成：TEMP {t:.1f}C  HUMI {h:.0f}%")


if __name__ == "__main__":
    main()
