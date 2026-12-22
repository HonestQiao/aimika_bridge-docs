"""板温与光照

对应文章：第 11 篇 板温 TCN75 与光照
运行：
    python 11_board_temp_light.py --sim                 # 模拟器，不碰硬件
    python 11_board_temp_light.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="板温与光照")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        print(f"板温：{b.tcn75.read():.1f} °C")
        light = b.light.read()
        print("光照/接近（原始计数）:", light)
        print("比亮暗看 data0 即可")
        # 顺带上屏
        b.oled.clear().text(f"TCN75 {b.tcn75.read():.1f}C", 0, 8, 16) \
         .text(f"LIGHT {light['data0']}", 0, 36, 16).show()
        print("已显示到 OLED")
        b.light.close()  # 关掉接近检测的红外脉冲

if __name__ == "__main__":
    main()
