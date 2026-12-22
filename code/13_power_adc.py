"""电源电压与 ADC

对应文章：第 13 篇 电源电压与 ADC
运行：
    python 13_power_adc.py --sim                 # 模拟器，不碰硬件
    python 13_power_adc.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="电源电压与 ADC")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        volts = b.power.volts()
        print("电源电压:", [f"{v:.3f} V" for v in volts])
        print("ADC RA0 原始:", b.adc.read(0), "电压:", round(b.adc.volts(0), 3), "V")

if __name__ == "__main__":
    main()
