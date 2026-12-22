"""OLED 显示：文字与屏幕控制（第 9 篇·动手）

对应文章：第 9 篇 OLED 的"动手"段，与命令行等价写法一一对应
运行（在文章根目录执行）：
    python code/09_oled.py --sim                 # 模拟器，不碰硬件，末帧存 PNG
    python code/09_oled.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="OLED 显示：文字与屏幕控制")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        # text：显示文字
        print("text：显示文字")
        b.oled.clear().text("你好 米卡", 0, 24, 20).show()
        time.sleep(1.0)

        # contrast：对比度 0–255
        print("contrast：对比度 127")
        b.oled.contrast(127)
        time.sleep(0.5)

        # invert：反显
        print("invert：反显")
        b.oled.invert(True)
        time.sleep(1.0)
        b.oled.invert(False)

        # clear：清屏
        print("clear：清屏")
        b.oled.clear().show()

        if args.sim:
            path = b.oled.save("oled_preview.png")
            print("预览已存:", path)
        print("完成")


if __name__ == "__main__":
    main()
